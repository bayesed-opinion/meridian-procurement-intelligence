# Meridian — Execution Plan (Part 1/3)
## Dependency Graph · Phase Breakdown · Checkpoint Questions

---

## 1. CRITICAL-PATH DEPENDENCY GRAPH

```mermaid
graph TD
    A["W1a: Postgres Schema + Extraction Pipeline"] --> B["W1b: Clause Segmentation + Risk Scoring"]
    B --> C["W1b: risk_signals Population"]
    C --> D["W2a: Ghost PO Engine"]
    C --> E["W2a: Vendor Scoring Engine"]
    D --> F["W2b: Counterfactual Engine"]
    E --> F
    C --> G["W2b: Voice Pipeline Core"]
    G --> H["W3a: Negotiation Simulator"]
    F --> I["W3a: Dashboard Briefing Cache"]
    D --> I
    B --> J["W2a: Embedding Storage (pgvector)"]
    J --> H
    J --> G
    F --> K["W3a: Demo Script + demo_reset.py"]
    I --> K
    H --> K
    K --> L["W3b: Hardening + Rehearsal"]

    style A fill:#e74c3c,stroke:#c0392b,color:#fff
    style B fill:#e74c3c,stroke:#c0392b,color:#fff
    style C fill:#e74c3c,stroke:#c0392b,color:#fff
    style D fill:#e67e22,stroke:#d35400,color:#fff
    style E fill:#e67e22,stroke:#d35400,color:#fff
    style F fill:#e67e22,stroke:#d35400,color:#fff
    style K fill:#e74c3c,stroke:#c0392b,color:#fff
    style L fill:#e74c3c,stroke:#c0392b,color:#fff
```

**Red = critical path.** The chain `Schema → Extraction → Clause Scoring → risk_signals → Ghost PO/Vendor Engines → Counterfactual → Demo Cache → Hardening` is the longest dependency chain and the one that blows the timeline if it slips.

### Riskiest Dependency Chain

**Extraction → Clause Segmentation → LLM Risk Classification → risk_signals population.**

- **Why riskiest:** Every downstream feature (Ghost PO, Vendor Scoring, Counterfactuals, Voice Q&A, Negotiation Sim) reads from `clauses` and `risk_signals`. If risk classification prompts are unreliable or segmentation produces garbage clause boundaries, nothing downstream works correctly — and you won't discover the join-chain problems until Week 2.
- **Contingency:** By **end of Day 3**, have a **hardcoded fallback path**: 3–4 pre-segmented, pre-scored sample contracts loaded directly into `clauses` and `risk_signals` via a seed script, bypassing the extraction pipeline. This lets Week 2 engines develop against real data even if the live pipeline is still being debugged. The seed script becomes part of `demo_reset.py` regardless.

### Parallel Tracks (non-blocking)

| Track | Can start Day 1 | Blocked until |
|---|---|---|
| Frontend UI shells (all screens) | ✅ Day 1 (mock data) | Real API integration: end of respective phase |
| Synthetic data generation (Ghost PO dataset, collusion bids, sample contracts) | ✅ Day 1 | Nothing — fully independent |
| Collusion Engine | ✅ Day 8 (independent dataset) | Only graph UI needs vendor data |

---

## 2. PHASE-BY-PHASE PLAN

---

### PHASE 1a — Pipeline Foundation (Days 1–3)

**What gets built:**
- Postgres schema (all tables from Part 7) with pgvector extension
- FastAPI project scaffolding (folder structure per Part 6)
- Document upload endpoint (`POST /contracts/upload`)
- Text extraction pipeline (PyMuPDF + Tesseract OCR fallback)
- Clause segmentation (rule-based: numbered sections, headers)
- Frontend: upload screen with drag-and-drop + staged progress UI
- Synthetic data: sample contracts (3–4 with planted risks), Ghost PO dataset generator started

**Done looks like:**
- [ ] Upload a PDF → raw text extracted and stored in `contracts.raw_text_ref`
- [ ] Clauses segmented into individual rows in `clauses` table with correct `section_number` and `page`
- [ ] At least 2 sample contracts (one clean, one with planted risks) produce correct segmentation
- [ ] OCR fallback works on a scanned-PDF test case
- [ ] Frontend upload screen renders, shows staged progress, handles errors

**Depends on:** Nothing (first phase).

**Unblocks:** Phase 1b (risk scoring needs segmented clauses).

**Checkpoint questions:**
1. Does clause segmentation correctly handle the planted-risk contracts, or are clause boundaries wrong (splitting mid-clause, merging two clauses)?
2. Is the schema actually deployed with pgvector enabled, and can you insert/query a test embedding?
3. Can the frontend upload screen hit the real upload endpoint, or is it still on mocks?

---

### PHASE 1b — Risk Scoring + Knowledge Store (Days 4–5)

**What gets built:**
- Per-clause LLM risk classification (few-shot prompted, Gemini 2.5 Flash)
- Prompt templates + few-shot examples for all 6 categories (liability, termination, payment, force majeure, delivery, IP/confidentiality)
- Deterministic rollup scoring (weighted sum: High=3, Med=1, Low=0)
- `risk_signals` population from scored clauses
- Clause embedding generation + pgvector storage
- `POST /contracts/analyze` endpoint (async pipeline)
- `GET /contracts/{id}` endpoint (full risk report)
- Frontend: basic contract risk report layout (overall score, clause list, color coding)
- **Hardcoded seed script** for 3–4 pre-scored contracts (contingency path)

**Done looks like:**
- [ ] Upload contract → async pipeline runs → `clauses` populated with `risk_tier`, `explanation`, `confidence` per clause
- [ ] `risk_signals` rows created for high/medium-risk clauses with correct `source_type=clause`
- [ ] `GET /contracts/{id}` returns `overall_score`, `top_3_drivers`, full clause array
- [ ] Seed script loads known-good data into `clauses` + `risk_signals` independently of the live pipeline
- [ ] Embeddings stored in pgvector; a test similarity query returns the correct clause
- [ ] End-to-end: upload PDF → see risk report in the frontend with real scores

**Depends on:** Phase 1a (segmented clauses).

**Unblocks:** Phase 2a (Ghost PO engine reads `risk_signals`; Vendor scoring reads `clauses`; Voice pipeline reads embeddings).

> [!IMPORTANT]
> **Gate: Do not start Phase 2a until a contract uploaded through the live pipeline (not just the seed script) produces a correct, citation-backed risk report viewable in the frontend.** This is the blueprint's explicit Week 1 milestone.

**Checkpoint questions:**
1. Are LLM classifications consistent across runs on the same clause? (Run the same contract 3 times — do risk tiers stay stable?)
2. Does the rollup formula produce sensible overall scores, or is one category dominating?
3. Is the `clauses → risk_signals` write path actually populating `risk_signals.contract_id` and `risk_signals.vendor_id` correctly so downstream joins work?

---

### PHASE 2a — Core Engines (Days 6–8)

**What gets built:**
- Ghost PO Engine: rule-weighted scoring (late-delivery rate, dispute count, price volatility, order-size deviation, contract-risk-signal boost from `risk_signals`)
- `POST /ghostpo/analyze` + `GET /ghostpo/watchlist` endpoints
- Vendor scoring engine: per-criterion LLM grading (few-shot, 0–2 scale)
- `POST /vendors/compare` endpoint
- `vendor_scores` + `ghost_po_scores` DB writes
- Synthetic Ghost PO dataset finalized and seeded
- Frontend: Ghost PO watchlist screen (sortable table, risk bars, expandable signals)
- Frontend: Vendor comparison screen (side-by-side cards, radar chart)
- **Explicit test:** `risk_signals → ghost_po_scores` join produces a PO whose risk score cites a specific clause

**Done looks like:**
- [ ] `POST /ghostpo/analyze` returns ranked POs with per-PO signal breakdown
- [ ] At least one PO's signals include a `contract_risk` component citing a specific `clause_id`
- [ ] `POST /vendors/compare` returns ranked vendors with per-criterion scores and reasoning
- [ ] `vendor_scores.cited_clause_id` is populated where applicable
- [ ] Watchlist UI renders with real data; expanding a row shows signals with clause citation links
- [ ] Vendor comparison UI renders with real scores and radar chart

**Depends on:** Phase 1b (`risk_signals` and `clauses` populated).

**Unblocks:** Phase 2b (Counterfactual engine needs `vendor_scores`; Voice pipeline needs engine read paths to route queries to).

**Checkpoint questions:**
1. Has the `clauses → risk_signals → ghost_po_scores` join been tested end-to-end with real data, or only built in isolation?
2. Does the Ghost PO engine actually boost scores when a vendor has a flagged contract clause, or is the contract-risk-signal component silently zero?
3. Can the frontend vendor comparison screen render 3+ vendors without layout breakage?

---

### PHASE 2b — Counterfactuals + Voice Foundation (Days 9–10)

**What gets built:**
- Counterfactual engine: rule-based "minimum delta to flip ranking" computation
- `GET /vendors/counterfactual` endpoint
- Interactive slider: client-side or <300ms server-side ranking recompute
- Voice pipeline core: `/voice/query` endpoint, STT integration (Google Cloud Speech-to-Text), TTS integration (Google Cloud TTS), intent classification (summarize, find-risk, compare-vendors, explain-clause, what-needs-attention)
- Voice routes to existing engine read paths (not new reasoning paths)
- Frontend: counterfactual panel with sliders, re-order animation
- Frontend: persistent voice mic button component (idle/listening/processing/speaking states)
- `voice_sessions` + `audit_logs` write path

**Done looks like:**
- [ ] `GET /vendors/counterfactual` returns `{flipping_criterion, required_delta}` correctly
- [ ] Moving a slider in the UI triggers instant ranking recompute with animation
- [ ] `/voice/query` accepts audio, returns transcript + intent + response text + audio URL + citations
- [ ] Voice query "any risky clauses?" on a contract context returns the correct clauses spoken aloud
- [ ] Voice query "what needs attention?" on dashboard context returns Ghost PO data
- [ ] All voice interactions written to `voice_sessions` and `audit_logs`

**Depends on:** Phase 2a (vendor scores for counterfactuals; engine read paths for voice routing).

**Unblocks:** Phase 3a (Negotiation sim needs voice pipeline; Dashboard briefing needs cached TTS; Demo script needs all core features working).

**Checkpoint questions:**
1. Is the counterfactual computation actually deterministic? (Same inputs → same output every time, no LLM in the loop?)
2. Does voice query routing correctly distinguish context types, or does "any risky clauses?" on the dashboard context return an error?
3. Is TTS latency acceptable (<2s to first audio), or does it need pre-caching?

---

### PHASE 3a — Demo Features + Polish (Days 11–14)

**What gets built:**
- Negotiation simulator: full pipeline (scripted vendor audio → STT → statement extraction → embedding search against `clauses` → contradiction detection → TTS alert)
- `POST /negotiation-sim/run` endpoint
- Dashboard briefing: template-constrained LLM text generation from `ghost_po_scores`, TTS synthesis, caching
- `GET /dashboard` endpoint (aggregated cards + cached briefing audio)
- Collusion detection engine (if not cut): rule-weighted signals + Louvain clustering on synthetic bid data
- `POST /collusion/analyze` endpoint
- Frontend: negotiation simulator UI (waveform, live transcript, contradiction alert card)
- Frontend: dashboard with auto-playing briefing, summary cards, voice mic
- Frontend: collusion graph (D3 force-directed) — if not cut
- Frontend: audit trail screen (chronological feed, filterable, expandable)
- `demo_reset.py`: seed script that populates all known-good demo state
- Pre-cache all demo-critical outputs (briefing audio, negotiation sim results)
- Audit trail: `GET /audit/{entity_type}/{entity_id}` endpoint

**Done looks like:**
- [ ] Negotiation sim: play vendor audio clip → contradiction detected → alert card appears citing exact clause → TTS speaks the flag
- [ ] Dashboard loads with auto-playing voice briefing citing real PO data
- [ ] `demo_reset.py` repopulates the entire demo dataset in <30s
- [ ] Audit trail shows every AI action across a session with citations
- [ ] Collusion graph renders clusters with clickable edges (if built)
- [ ] Full demo storyboard can be walked through start-to-finish with real data

**Depends on:** Phase 2b (voice pipeline, counterfactuals, all core engines).

**Unblocks:** Phase 3b (hardening needs all features complete).

**Checkpoint questions:**
1. Does the negotiation simulator's contradiction detection fire reliably on the scripted vendor audio, or is it intermittent?
2. Does `demo_reset.py` actually restore a fully clean, working demo state, or does it miss some tables?
3. Can the full 2-minute demo storyboard be walked through without hitting a loading spinner longer than 3 seconds?

---

### PHASE 3b — Hardening + Rehearsal (Days 15–17)

**What gets built:**
- No new features — hardening only
- Fix all reliability issues found in Phase 3a testing
- Re-cache any flaky demo outputs
- Voice UX polish: waveform animations, streaming captions, interrupt handling
- Cross-cutting: confidence indicators on low-confidence outputs, error states with retry, empty states
- Timed rehearsals of the 2-minute demo storyboard
- Failure injection tests (see Rehearsal Schedule below)
- Final `demo_reset.py` validation

**Done looks like:**
- [ ] 3 consecutive timed run-throughs of the full demo complete without failures
- [ ] LLM timeout during demo → graceful fallback shown (not a crash)
- [ ] Every screen has proper empty/error/loading states
- [ ] Demo runs correctly after a fresh `demo_reset.py` execution
- [ ] Total demo time consistently hits 2 minutes ±10 seconds

**Depends on:** Phase 3a (all features complete).

**Unblocks:** Nothing — this is the final phase.

**Checkpoint questions:**
1. Has the demo been run on the actual deployment target (Railway/Render/Fly.io), not just localhost?
2. Has someone other than the builder walked through the demo to catch assumed-context gaps?
3. Is the offline fallback (faster-whisper) tested and ready in case venue WiFi fails?
