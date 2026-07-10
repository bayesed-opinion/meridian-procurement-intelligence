# Meridian — Testing Strategy
## Engineering Handbook · Part 13

---

## 1. UNIT TESTS

### Risk Engine
```python
# tests/test_risk_engine.py

class TestRollupScoring:
    """Deterministic rollup — no LLM needed."""

    def test_all_high_risk_clauses(self):
        clauses = [make_clause(risk_tier="high", category="liability"),
                   make_clause(risk_tier="high", category="payment_terms")]
        score = compute_rollup(clauses)
        assert 70 <= score <= 100

    def test_all_low_risk_clauses(self):
        clauses = [make_clause(risk_tier="low") for _ in range(5)]
        score = compute_rollup(clauses)
        assert score <= 20

    def test_deterministic_across_runs(self):
        clauses = [make_clause(risk_tier="high"), make_clause(risk_tier="medium")]
        scores = [compute_rollup(clauses) for _ in range(10)]
        assert len(set(scores)) == 1  # Same input → same output

    def test_top_drivers_identifies_highest(self):
        clauses = [make_clause(risk_tier="high", category="liability"),
                   make_clause(risk_tier="low", category="termination")]
        drivers = get_top_drivers(clauses, n=3)
        assert drivers[0].category == "liability"

    def test_unscored_clauses_excluded_from_rollup(self):
        clauses = [make_clause(risk_tier="unscored"), make_clause(risk_tier="low")]
        score = compute_rollup(clauses)
        # Unscored clauses don't affect the score
        assert score == compute_rollup([make_clause(risk_tier="low")])
```

### Ghost PO Engine
```python
# tests/test_ghostpo_engine.py

class TestGhostPOScoring:
    def test_contract_risk_boost(self):
        """PO with vendor that has flagged contract clause scores higher."""
        po = make_po(vendor_id="buildcorp")
        vendor_history = make_vendor_history(late_delivery_rate=0.34)
        risk_signals = [make_risk_signal(source_type="clause", vendor_id="buildcorp")]

        score_with = compute_ghost_po(po, vendor_history, risk_signals)
        score_without = compute_ghost_po(po, vendor_history, [])
        assert score_with > score_without

    def test_deterministic(self):
        po, vh, rs = make_test_data()
        scores = [compute_ghost_po(po, vh, rs) for _ in range(5)]
        assert len(set(scores)) == 1

    def test_driving_signals_cite_clause(self):
        """Driving signals must include clause_id when contract_risk is a factor."""
        po = make_po(vendor_id="buildcorp")
        risk_signals = [make_risk_signal(clause_id="clause-uuid")]
        result = compute_ghost_po(po, make_vendor_history(), risk_signals)
        clause_signals = [s for s in result.driving_signals if s["type"] == "contract_risk"]
        assert all(s.get("clause_id") for s in clause_signals)
```

### Counterfactual Engine
```python
# tests/test_counterfactual.py

class TestCounterfactual:
    def test_correct_flipping_criterion(self):
        scores = {
            "vendor_a": {"delivery": 1.8, "pricing": 1.6, "terms": 0.6},
            "vendor_b": {"delivery": 1.4, "pricing": 1.8, "terms": 1.4}
        }
        result = compute_counterfactual(scores)
        assert result.flipping_criterion is not None
        assert result.required_delta > 0

    def test_pure_arithmetic_no_llm(self):
        """Verify no external calls are made."""
        with patch("app.utils.llm_client") as mock_llm:
            compute_counterfactual(make_scores())
            mock_llm.assert_not_called()

    def test_slider_recompute_deterministic(self):
        original = compute_counterfactual(make_scores())
        adjusted = compute_counterfactual(make_scores(), adjustments={"vendor_a": {"terms": 1.0}})
        # Adjusting terms should change the result
        assert adjusted != original
```

### Clause Segmenter
```python
# tests/test_clause_segmenter.py

class TestClauseSegmenter:
    def test_numbered_sections(self):
        text = "4.1 Liability\nThe contractor...\n4.2 Payment\nPayment shall..."
        clauses = segment_clauses(text)
        assert len(clauses) == 2
        assert clauses[0].section_number == "4.1"
        assert clauses[1].section_number == "4.2"

    def test_no_mid_clause_split(self):
        text = "4.1 This is a long clause\nthat spans multiple lines\nand continues here."
        clauses = segment_clauses(text)
        assert len(clauses) == 1  # Should not split mid-clause
```

---

## 2. INTEGRATION TESTS

### Cross-Engine Join Chain (THE critical test)
```python
# tests/test_join_chain.py

class TestJoinChain:
    """
    Tests Part 4: clause → risk_signals → ghost_po_scores → vendor_scores.
    This is the most important integration test in the system.
    """

    async def test_full_chain(self, db_session):
        # 1. Insert a contract with a high-risk clause
        contract = await create_contract(db_session, vendor_id="buildcorp")
        clause = await create_clause(db_session, contract_id=contract.id,
                                     risk_tier="high", category="liability")

        # 2. Verify risk_signal was created
        signals = await get_risk_signals(db_session, vendor_id="buildcorp")
        assert len(signals) > 0
        assert signals[0].clause_id == clause.id

        # 3. Run Ghost PO engine for a PO linked to this vendor
        po = await create_po(db_session, vendor_id="buildcorp")
        ghost_score = await ghostpo_engine.score(db_session, po.id)
        contract_signals = [s for s in ghost_score.driving_signals if s["type"] == "contract_risk"]
        assert len(contract_signals) > 0
        assert contract_signals[0]["clause_id"] == str(clause.id)

        # 4. Run Vendor scoring
        vendor_score = await vendor_engine.score(db_session, vendor_id="buildcorp",
                                                 criterion="contract_terms")
        assert vendor_score.cited_clause_id == clause.id

    async def test_chain_with_no_risk_signals(self, db_session):
        """Vendor with clean contract should not get contract_risk boost."""
        contract = await create_contract(db_session, vendor_id="reliacorp")
        clause = await create_clause(db_session, contract_id=contract.id, risk_tier="low")

        po = await create_po(db_session, vendor_id="reliacorp")
        ghost_score = await ghostpo_engine.score(db_session, po.id)
        contract_signals = [s for s in ghost_score.driving_signals if s["type"] == "contract_risk"]
        assert len(contract_signals) == 0  # No contract risk boost
```

### API Endpoint Tests
```python
# tests/test_api/test_contracts.py

class TestContractAPI:
    async def test_upload_valid_pdf(self, client, sample_pdf):
        response = await client.post("/api/v1/contracts/upload",
                                     files={"file": sample_pdf},
                                     data={"project_id": "uuid", "vendor_id": "uuid"})
        assert response.status_code == 201
        assert response.json()["status"] == "processing"

    async def test_upload_invalid_file(self, client):
        response = await client.post("/api/v1/contracts/upload",
                                     files={"file": ("test.txt", b"not a pdf")},
                                     data={"project_id": "uuid", "vendor_id": "uuid"})
        assert response.status_code == 400
        assert "INVALID_FILE_TYPE" in response.json()["error"]["code"]

    async def test_get_report_while_processing(self, client, processing_contract_id):
        response = await client.get(f"/api/v1/contracts/{processing_contract_id}")
        assert response.status_code == 202
```

---

## 3. LLM TESTS (Prompt Stability)

```python
# tests/test_prompts.py

class TestClauseRiskPrompts:
    """
    Record LLM responses once, replay for CI. Re-record manually when prompts change.
    Uses pytest-recording or manual fixtures.
    """

    @pytest.mark.llm
    async def test_high_risk_clause_classified_correctly(self, recorded_llm):
        clause = "The Contractor shall be liable for all damages without limitation."
        result = await risk_engine.classify_clause(clause, section="4.2", page=3)
        assert result.risk_tier == "high"
        assert result.category == "liability"
        assert result.confidence in ("medium", "high")

    @pytest.mark.llm
    async def test_consistency_across_runs(self, live_llm):
        """Run same clause 3 times, verify tier is consistent. Manual test only."""
        clause = "Payment within 15 calendar days."
        results = [await risk_engine.classify_clause(clause) for _ in range(3)]
        tiers = [r.risk_tier for r in results]
        assert len(set(tiers)) == 1, f"Inconsistent classifications: {tiers}"

    @pytest.mark.llm
    async def test_output_schema_valid(self, recorded_llm):
        result = await risk_engine.classify_clause("Any clause text")
        assert result.category in VALID_CATEGORIES
        assert result.risk_tier in ("low", "medium", "high", "unscored")
        assert len(result.explanation) > 0
        assert len(result.explanation) < 200
```

---

## 4. VOICE TESTS

```python
# tests/test_voice_pipeline.py

class TestIntentRouter:
    async def test_find_risk_intent(self, recorded_llm):
        result = await classify_intent("Any risky clauses?", context_type="contract")
        assert result.intent == "find-risk"

    async def test_what_needs_attention(self, recorded_llm):
        result = await classify_intent("What needs attention today?", context_type="dashboard")
        assert result.intent == "what-needs-attention"

    async def test_unknown_query_defaults_to_summarize(self, recorded_llm):
        result = await classify_intent("Tell me something", context_type="contract")
        assert result.intent == "summarize"

class TestVoiceEndpoint:
    async def test_voice_query_writes_audit(self, client, db_session):
        response = await client.post("/api/v1/voice/query", ...)
        assert response.status_code == 200
        audits = await get_audit_logs(db_session, action="voice_query_processed")
        assert len(audits) > 0
```

---

## 5. DATABASE TESTS

```python
# tests/test_database.py

class TestEmbeddingSearch:
    async def test_similarity_search_returns_correct_clause(self, db_session):
        # Insert clause about "payment within 15 days" with embedding
        clause = await create_embedded_clause(db_session, text="Payment within 15 calendar days")
        # Search for "payment terms"
        results = await search_similar_clauses(db_session, query="payment terms", contract_id=clause.contract_id)
        assert clause.id in [r.id for r in results]

class TestConstraints:
    async def test_vendor_scores_unique_constraint(self, db_session):
        await create_vendor_score(db_session, vendor_id="v1", tender_id="t1", criterion="delivery")
        with pytest.raises(IntegrityError):
            await create_vendor_score(db_session, vendor_id="v1", tender_id="t1", criterion="delivery")
```

---

## 6. PERFORMANCE TESTS

```python
# tests/test_performance.py

class TestLatencyTargets:
    async def test_dashboard_under_300ms(self, client, seeded_db):
        start = time.monotonic()
        response = await client.get("/api/v1/dashboard")
        elapsed = time.monotonic() - start
        assert response.status_code == 200
        assert elapsed < 0.3

    async def test_watchlist_under_200ms(self, client, seeded_db):
        start = time.monotonic()
        response = await client.get("/api/v1/ghostpo/watchlist")
        elapsed = time.monotonic() - start
        assert elapsed < 0.2

    async def test_counterfactual_recompute_under_300ms(self, client, seeded_db):
        start = time.monotonic()
        response = await client.post("/api/v1/vendors/counterfactual/recompute", json={...})
        elapsed = time.monotonic() - start
        assert elapsed < 0.3
```

---

## 7. DEMO TESTS

```python
# tests/test_demo.py

class TestDemoReset:
    async def test_demo_reset_populates_all_tables(self, db_session):
        await run_demo_reset(db_session)

        assert await count(db_session, Contract) >= 3
        assert await count(db_session, Clause) >= 10
        assert await count(db_session, RiskSignal) >= 3
        assert await count(db_session, PurchaseOrder) >= 20
        assert await count(db_session, Vendor) >= 5
        assert await count(db_session, GhostPOScore) >= 5
        assert await count(db_session, DemoCache) >= 2  # briefing + negotiation

    async def test_demo_reset_idempotent(self, db_session):
        await run_demo_reset(db_session)
        count_1 = await count(db_session, Contract)
        await run_demo_reset(db_session)
        count_2 = await count(db_session, Contract)
        assert count_1 == count_2

class TestDemoFlow:
    async def test_full_storyboard_no_errors(self, client, seeded_db):
        """Walk through every demo-scripted API call."""
        # Dashboard
        r = await client.get("/api/v1/dashboard")
        assert r.status_code == 200
        assert r.json()["briefing"]["audio_url"]

        # Contract report
        r = await client.get(f"/api/v1/contracts/{DEMO_CONTRACT_ID}")
        assert r.status_code == 200
        assert r.json()["overall_risk_score"] > 0

        # Watchlist
        r = await client.get("/api/v1/ghostpo/watchlist")
        assert r.status_code == 200
        assert len(r.json()["watchlist"]) > 0

        # Vendor comparison
        r = await client.post("/api/v1/vendors/compare", json=DEMO_VENDOR_PAYLOAD)
        assert r.status_code == 200

        # Negotiation sim
        r = await client.post("/api/v1/negotiation-sim/run", json=DEMO_NEGSIM_PAYLOAD)
        assert r.status_code == 200
        assert len(r.json()["contradictions"]) > 0
```

---

## 8. FAILURE INJECTION TESTS

| Scenario | How to inject | Expected behavior |
|----------|--------------|-------------------|
| LLM timeout | Set `GEMINI_TIMEOUT=0.001` | Clauses marked `unscored`, UI shows "Needs review" |
| LLM returns garbage | Mock response with invalid JSON | Clause marked `unscored`, logged as error |
| STT failure | Mock Google STT to raise | Voice returns "I couldn't process that" + retry CTA |
| TTS failure | Mock Google TTS to raise | Text-only response shown (no audio) |
| DB slow query | Add `pg_sleep(5)` to test fixture | Request times out gracefully, no UI hang |
| Network drop mid-demo | Disable internet after dashboard load | Cached paths still work, live paths show error |

### Running Failure Tests
```bash
# LLM failure mode
GEMINI_API_KEY=invalid pytest tests/test_demo.py -k "test_full_storyboard" -v

# Offline mode
STT_PROVIDER=whisper pytest tests/test_voice_pipeline.py -v
```
