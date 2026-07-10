# Meridian — Execution Plan (Part 2/3)
## Ticket Breakdown by Phase

---

## PHASE 1a — Pipeline Foundation (Days 1–3)

### T-101: Postgres Schema + pgvector Setup
- **Description:** Create all tables from Part 7 (users, projects, contracts, clauses, purchase_orders, invoices, vendors, vendor_history, risk_signals, ghost_po_scores, vendor_scores, counterfactuals, collusion_signals, voice_sessions, audit_logs). Enable pgvector extension. Set up all foreign keys and indexes.
- **AC:** All tables exist, pgvector enabled, a test embedding insert+query works, migrations runnable from scratch.
- **Hours:** 4
- **Priority:** P0
- **Labels:** `backend`, `data`

### T-102: FastAPI Project Scaffolding
- **Description:** Set up the FastAPI monolith per Part 6 folder structure (api/, engines/, voice/, models/, workers/, prompts/). Include SQLAlchemy model definitions, CORS config, health endpoint, structured logging.
- **AC:** `uvicorn` starts, `/health` returns 200, SQLAlchemy connects to Postgres, folder structure matches Part 6.
- **Hours:** 3
- **Priority:** P0
- **Labels:** `backend`

### T-103: Document Upload Endpoint
- **Description:** Implement `POST /contracts/upload`. Accept file upload, validate file type (PDF), store raw file, create `contracts` row with `status: processing`.
- **AC:** Upload a PDF → contract row created with status `processing`, file stored, contract_id returned. Invalid file type returns 400.
- **Hours:** 3
- **Priority:** P0
- **Labels:** `backend`

### T-104: Text Extraction Pipeline
- **Description:** Build extraction worker: PyMuPDF for native text, Tesseract OCR fallback for scanned PDFs. Triggered after upload. Stores raw text.
- **AC:** Native-text PDF → text extracted in <2s. Scanned PDF → OCR fallback fires, text extracted. Empty/corrupt PDF → error status set on contract row.
- **Hours:** 5
- **Priority:** P0
- **Labels:** `backend`, `ai`

### T-105: Clause Segmentation
- **Description:** Rule-based clause boundary detection (numbered sections, headers, legal formatting patterns). Split extracted text into individual clause rows in `clauses` table.
- **AC:** Planted-risk sample contract segmented into correct clause boundaries. Each clause has correct `section_number`, `page`, `text`. No mid-clause splits or merged clauses on test contracts.
- **Hours:** 5
- **Priority:** P0
- **Labels:** `backend`, `ai`

### T-106: Sample Contract Creation
- **Description:** Create 3–4 sample contracts with planted risks (vague delivery terms, uncapped liability, missing termination clauses, aggressive payment terms). Document which clauses contain which planted risks.
- **AC:** 3+ contracts exist as PDFs. At least one has risks in each of the 6 categories. A manifest file documents planted risks per contract.
- **Hours:** 4
- **Priority:** P0
- **Labels:** `data`

### T-107: Synthetic Ghost PO Dataset Generator
- **Description:** Build a script that generates realistic PO + vendor history data. Include vendors with late-delivery patterns, price volatility, dispute history. Output populates `purchase_orders`, `vendors`, `vendor_history`.
- **AC:** Script generates 20+ POs across 5+ vendors. At least 3 vendors have anomalous histories. Data insertable via script.
- **Hours:** 4
- **Priority:** P1
- **Labels:** `data`

### T-108: Frontend — Upload Screen
- **Description:** Drag-and-drop upload UI with file type validation, progress indicator. Staged progress display ("Extracting → Segmenting → Scoring"). Error state with retry. Empty state with CTA.
- **AC:** File upload works against real API. Staged progress shows correct stages. Error on invalid file. Styled per enterprise design language (Linear/Stripe).
- **Hours:** 5
- **Priority:** P0
- **Labels:** `frontend`

### T-109: Frontend — React Project Scaffolding
- **Description:** Initialize React + Tailwind CSS project. Set up routing (Dashboard, Upload, Contract Report, Watchlist, Vendor Comparison, Negotiation Sim, Collusion Graph, Audit Trail). API client library. Auth placeholder (simple JWT).
- **AC:** All routes render placeholder pages. API client can hit the backend. Tailwind configured. Design tokens (color system, typography) established.
- **Hours:** 4
- **Priority:** P0
- **Labels:** `frontend`

**Phase 1a Total: ~37 hours**

---

## PHASE 1b — Risk Scoring + Knowledge Store (Days 4–5)

### T-110: Risk Classification Prompts + Few-Shot Examples
- **Description:** Write prompt templates for all 6 risk categories (liability, termination, payment, force majeure, delivery, IP/confidentiality). 3–4 worked examples per category showing clause → risk tier → explanation. Include confidence self-reporting.
- **AC:** Prompts produce consistent classifications across 3 runs on the same clause. All 6 categories covered. Low-confidence outputs are flagged. Prompt files stored in `prompts/` directory.
- **Hours:** 6
- **Priority:** P0
- **Labels:** `ai`

### T-111: Per-Clause LLM Risk Scoring Engine
- **Description:** Implement `risk_engine.py`. For each clause: call Gemini 2.5 Flash with few-shot prompt → parse structured output → write `risk_tier`, `explanation`, `confidence`, `category` to `clauses`. 8s timeout + 1 retry. Unscored fallback on failure.
- **AC:** Scored clauses have all fields populated. Failed/timed-out clauses marked `unscored`. No silent drops. Output: `{clause_id, risk_tier, explanation, category, source_page, confidence}`.
- **Hours:** 6
- **Priority:** P0
- **Labels:** `backend`, `ai`

### T-112: Deterministic Rollup Scoring
- **Description:** Implement weighted-sum rollup: High=3, Med=1, Low=0, weighted by category importance. Compute `overall_risk_score` (0–100) and `top_3_drivers` for each contract.
- **AC:** Same contract always produces same overall score. Score written to `contracts.overall_risk_score`. Top 3 drivers correctly identify the highest-impact clauses.
- **Hours:** 2
- **Priority:** P0
- **Labels:** `backend`

### T-113: risk_signals Population
- **Description:** After clause scoring, write `risk_signals` rows for high/medium-risk clauses. Set `source_type=clause`, link `clause_id`, `contract_id`, `vendor_id`. This is the cross-cutting join table.
- **AC:** Every high/medium clause generates a `risk_signals` row. `vendor_id` correctly set from `contracts.vendor_id`. Queryable by vendor_id for downstream engines.
- **Hours:** 3
- **Priority:** P0
- **Labels:** `backend`

### T-114: Clause Embedding Generation + pgvector Storage
- **Description:** Embed each clause using `text-embedding-004` at ingestion time. Store in `clauses.embedding_vector` via pgvector. Build similarity search utility function.
- **AC:** All clauses have embeddings stored. Similarity search for "delivery within 30 days" returns the correct delivery clause. No live re-embedding needed downstream.
- **Hours:** 4
- **Priority:** P0
- **Labels:** `backend`, `ai`

### T-115: Contract Analysis Async Pipeline
- **Description:** Wire up `POST /contracts/analyze`: triggers extraction → segmentation → risk scoring → embedding in sequence as a background job. Contract status progresses through stages. `GET /contracts/{id}` returns full report.
- **AC:** Upload → analyze → poll status → see completed report with `overall_score`, `clauses[]`, `top_drivers[]`. Status updates visible during processing.
- **Hours:** 4
- **Priority:** P0
- **Labels:** `backend`

### T-116: Hardcoded Seed Script (Contingency)
- **Description:** Create a seed script that inserts 3–4 pre-segmented, pre-scored contracts directly into `clauses`, `risk_signals`, `contracts` tables. Bypasses the live pipeline. Becomes the foundation of `demo_reset.py`.
- **AC:** Running the script populates a known-good dataset. All downstream engines can query against this data. Idempotent (re-runnable).
- **Hours:** 3
- **Priority:** P0
- **Labels:** `data`, `backend`

### T-117: Frontend — Contract Risk Report
- **Description:** Left panel: document viewer with clause highlights color-coded by risk tier. Right panel: overall score (large), top 3 drivers, full clause list (expandable). Skeleton loading per clause.
- **AC:** Report renders with real API data. Clauses color-coded correctly. Expanding a clause shows source text + explanation. Skeleton rows during loading.
- **Hours:** 6
- **Priority:** P0
- **Labels:** `frontend`

**Phase 1b Total: ~34 hours**

---

## PHASE 2a — Core Engines (Days 6–8)

### T-201: Ghost PO Engine
- **Description:** Implement `ghostpo_engine.py`. Rule-weighted scoring: combine late_delivery_rate, dispute_count, price_volatility, order_size_deviation, and contract_risk_signal boost from `risk_signals` join. Write to `ghost_po_scores`.
- **AC:** Engine produces ranked PO list. At least 1 PO's signals include a `contract_risk` component citing a specific `clause_id`. Scores are deterministic.
- **Hours:** 6
- **Priority:** P0
- **Labels:** `backend`

### T-202: Ghost PO API Endpoints
- **Description:** `POST /ghostpo/analyze` (recompute watchlist), `GET /ghostpo/watchlist` (fetch cached). Response includes per-PO `{po_id, risk_score, signals[]}` where signals cite source.
- **AC:** Endpoints return correct data. Watchlist ordered by risk. Each signal has `description` and `source` (including clause citation where applicable).
- **Hours:** 3
- **Priority:** P0
- **Labels:** `backend`

### T-203: Vendor Scoring Engine
- **Description:** Implement vendor rubric grading in `engines/`. Per-criterion LLM grading (0–2 scale, few-shot prompted). Write to `vendor_scores` with `cited_clause_id` where applicable.
- **AC:** `POST /vendors/compare` with `{tender_id, vendor_ids[]}` returns ranked vendors with per-criterion scores. `cited_clause_id` populated for contract-terms criterion. Reasoning field filled.
- **Hours:** 6
- **Priority:** P0
- **Labels:** `backend`, `ai`

### T-204: Cross-Engine Join Verification
- **Description:** Explicitly test the Part 4 join chain: a flagged clause → `risk_signals` → boosts a PO's `ghost_po_scores` → affects a vendor's `vendor_scores`. Write integration test.
- **AC:** Integration test passes: one contract's flagged clause is traceable through PO score to vendor score. All citation chain foreign keys are non-null and correct.
- **Hours:** 4
- **Priority:** P0
- **Labels:** `backend`, `ai`

### T-205: Frontend — Ghost PO Watchlist
- **Description:** Sortable/filterable table. Risk score as horizontal bar. Expandable rows showing driving signals with citation links back to contract clauses.
- **AC:** Table renders with real data. Sorting by risk works. Expanding a row shows signals. Citation link navigates to the contract report's relevant clause.
- **Hours:** 5
- **Priority:** P0
- **Labels:** `frontend`

### T-206: Frontend — Vendor Comparison Screen
- **Description:** Side-by-side vendor cards, radar chart (Recharts), overall ranking. Build the layout; slider/counterfactual panel is Phase 2b.
- **AC:** 2–3 vendors render side-by-side with scores. Radar chart displays per-criterion scores. Ranking is visually clear. Responsive layout.
- **Hours:** 5
- **Priority:** P0
- **Labels:** `frontend`

### T-207: Synthetic Collusion Bid Dataset
- **Description:** Generate synthetic bid data: 15–20 vendors, 2 clear clusters, shared signals (IP, bank account, registration address, timing patterns, price patterns).
- **AC:** Dataset has 2 visually distinguishable clusters when graphed. Shared signals are documented. Insertable via script.
- **Hours:** 3
- **Priority:** P2
- **Labels:** `data`

**Phase 2a Total: ~32 hours**

---

## PHASE 2b — Counterfactuals + Voice Foundation (Days 9–10)

### T-208: Counterfactual Engine
- **Description:** Implement `counterfactual_engine.py`. Given vendor scores, solve for minimum delta to any criterion that flips ranking. Purely arithmetic — no LLM. Write to `counterfactuals`.
- **AC:** `GET /vendors/counterfactual` returns `{winning_vendor, runner_up, flipping_criterion, required_delta}`. Same inputs always produce same output. Result is mathematically correct.
- **Hours:** 4
- **Priority:** P0
- **Labels:** `backend`

### T-209: Interactive Counterfactual Slider
- **Description:** Frontend slider component for vendor comparison screen. Adjusting a criterion triggers instant recompute (<300ms, client-side preferred). Re-order animation on ranking flip.
- **AC:** Slider drag → ranking recomputes → vendors re-order with animation. Latency <300ms. Counterfactual text updates.
- **Hours:** 5
- **Priority:** P0
- **Labels:** `frontend`

### T-210: Voice Pipeline — STT Integration
- **Description:** Integrate Google Cloud Speech-to-Text. Accept audio from frontend mic, return transcript. Handle partial results for streaming display.
- **AC:** Spoken query transcribed with >90% accuracy on clear audio. Partial results stream to frontend. Timeout handling for silence.
- **Hours:** 5
- **Priority:** P0
- **Labels:** `voice`, `backend`

### T-211: Voice Pipeline — TTS Integration
- **Description:** Integrate Google Cloud TTS. Accept response text, return audio. Support pre-caching of known responses. Stream first sentence before full response ready.
- **AC:** Text → natural-sounding audio in <2s. Pre-cached audio serves instantly. Audio playable in browser.
- **Hours:** 4
- **Priority:** P0
- **Labels:** `voice`, `backend`

### T-212: Voice Pipeline — Intent Router
- **Description:** Implement `/voice/query` endpoint. Lightweight LLM intent classification into fixed set (summarize, find-risk, compare-vendors, explain-clause, what-needs-attention). Route to existing engine read paths. Return `{transcript, intent, response_text, audio_url, citations[]}`.
- **AC:** "Any risky clauses?" with contract context → returns correct clauses. "What needs attention?" with dashboard context → returns Ghost PO data. All intents route correctly. Write to `voice_sessions` + `audit_logs`.
- **Hours:** 6
- **Priority:** P0
- **Labels:** `voice`, `backend`, `ai`

### T-213: Frontend — Voice Mic Component
- **Description:** Persistent mic button: idle (subtle pulse), listening (waveform), processing (thinking dots), speaking (output waveform). Live transcription display. Interrupt on tap.
- **AC:** All 4 states render correctly. Mic captures audio and sends to `/voice/query`. Transcript streams in real-time. Tap during speech stops playback.
- **Hours:** 6
- **Priority:** P0
- **Labels:** `frontend`, `voice`

### T-214: Audit Log Write Path
- **Description:** Ensure every engine (risk, ghost PO, vendor, voice) writes to `audit_logs` with correct `entity_type`, `entity_id`, `action`, `actor`, `reasoning`, `citations`.
- **AC:** After running each engine, `audit_logs` contains entries with full citation chains. No engine silently skips audit logging.
- **Hours:** 3
- **Priority:** P1
- **Labels:** `backend`

**Phase 2b Total: ~33 hours**

---

## PHASE 3a — Demo Features + Polish (Days 11–14)

### T-301: Negotiation Simulator Pipeline
- **Description:** Full pipeline: scripted vendor audio → STT → LLM statement extraction → embedding similarity search against `clauses` → LLM contradiction check → risk score bump + alert. `POST /negotiation-sim/run` endpoint.
- **AC:** Scripted audio "we agreed to 30 days" → contradiction detected against "15 days" clause → alert with clause citation. <4s latency. Pre-cacheable output.
- **Hours:** 8
- **Priority:** P1
- **Labels:** `backend`, `ai`, `voice`

### T-302: Dashboard Briefing Generation + Caching
- **Description:** Template-constrained LLM text from `ghost_po_scores` (top N by risk). TTS synthesis. Cache both text and audio. `GET /dashboard` returns aggregated cards + cached briefing.
- **AC:** Dashboard endpoint returns `{cards, briefing_text, briefing_audio_url}` in <300ms (cached). Briefing cites specific POs and risk scores accurately. Audio auto-plays on dashboard load.
- **Hours:** 5
- **Priority:** P0
- **Labels:** `backend`, `ai`, `voice`

### T-303: Frontend — Dashboard
- **Description:** Summary cards (contracts pending, PO watchlist count, vendor decisions pending). Auto-playing voice briefing with waveform + transcript captions. 3-tier color system. Empty state. Persistent voice mic.
- **AC:** Dashboard loads with real data. Briefing auto-plays (mutable). Cards show correct counts. Voice mic accessible. Enterprise design language.
- **Hours:** 6
- **Priority:** P0
- **Labels:** `frontend`

### T-304: Frontend — Negotiation Simulator UI
- **Description:** Call-style interface: waveform while audio plays, live transcript streaming, contradiction alert card (red accent) with clause citation. TTS explanation plays.
- **AC:** Play scripted call → transcript streams → contradiction alert slides in with correct clause → TTS speaks the flag. Visually polished.
- **Hours:** 6
- **Priority:** P1
- **Labels:** `frontend`, `voice`

### T-305: Collusion Detection Engine
- **Description:** Rule-weighted signal scoring (IP, bank, address, timing, price patterns) on synthetic bid dataset. Louvain community detection. `POST /collusion/analyze` endpoint.
- **AC:** Returns `{clusters[], graph_edges[]}` with 2 distinct clusters. Each edge has signal type and strength. Deterministic. 1–3s latency.
- **Hours:** 5
- **Priority:** P2
- **Labels:** `backend`, `data`

### T-306: Frontend — Collusion Graph (D3)
- **Description:** Force-directed graph. Clusters color-grouped. Clickable edges reveal shared signal + source data in side panel.
- **AC:** Graph renders with correct clusters. Edges clickable. Side panel shows signal details. Visual separation clear.
- **Hours:** 6
- **Priority:** P2
- **Labels:** `frontend`

### T-307: Frontend — Audit Trail Screen
- **Description:** Chronological feed, filterable by entity type. Each entry expandable to full reasoning + citations. `GET /audit/{entity_type}/{entity_id}` integration.
- **AC:** Feed shows all AI actions. Filtering works. Expanding shows full citation chain. Renders with real data.
- **Hours:** 4
- **Priority:** P1
- **Labels:** `frontend`

### T-308: demo_reset.py
- **Description:** Script that repopulates all known-good demo state: contracts, clauses, risk_signals, POs, vendor data, ghost PO scores, vendor scores, counterfactuals, pre-cached briefing audio, negotiation sim cache. Idempotent.
- **AC:** Fresh database + `demo_reset.py` → full demo walkable in <30s reset time. All screens render correctly after reset.
- **Hours:** 4
- **Priority:** P0
- **Labels:** `backend`, `data`, `demo`

### T-309: Pre-Cache Demo Outputs
- **Description:** Generate and cache: dashboard briefing text + audio, negotiation sim transcript + detection result, all demo-path contract reports. Store in DB.
- **AC:** All demo-scripted paths serve from cache (no live LLM calls). Dashboard briefing audio plays instantly. Negotiation sim result appears in <1s.
- **Hours:** 3
- **Priority:** P0
- **Labels:** `backend`, `demo`

### T-310: Voice — Ghost PO Briefing + Vendor Voice Q&A
- **Description:** Voice queries specific to Ghost PO context ("which POs are risky?") and vendor context ("why did vendor B lose?"). Route through existing `/voice/query` with appropriate context_type.
- **AC:** Voice queries in PO and vendor contexts return correct, cited responses. Audio plays + relevant UI highlights.
- **Hours:** 4
- **Priority:** P1
- **Labels:** `voice`, `backend`

**Phase 3a Total: ~51 hours**

---

## PHASE 3b — Hardening + Rehearsal (Days 15–17)

### T-311: Cross-Screen Polish Pass
- **Description:** Ensure every screen has: named progress states (no bare spinners), confidence indicators on low-confidence outputs, error states with retry, empty states with CTAs. Consistent 3-tier color system.
- **AC:** Visual audit checklist passes for all 8 screens. No bare spinners. No silent failures. Confidence indicators visible where applicable.
- **Hours:** 5
- **Priority:** P0
- **Labels:** `frontend`, `demo`

### T-312: Voice UX Polish
- **Description:** Waveform animation quality, streaming captions sync, interrupt handling robustness, citation highlight sync (timestamp markers), confidence tag display.
- **AC:** Voice interactions feel polished. Citations highlight in sync with speech. Interrupt is instant. Captions appear word-by-word.
- **Hours:** 4
- **Priority:** P0
- **Labels:** `frontend`, `voice`, `demo`

### T-313: LLM Failure Graceful Degradation
- **Description:** Test and verify all LLM timeout/failure paths. Unscored clauses visible. Ghost PO degrades to non-contract signals. Voice query returns "I couldn't process that" with retry.
- **AC:** Kill LLM connectivity → every screen still loads without crash. Unscored items visually distinguished. Error messages are helpful.
- **Hours:** 3
- **Priority:** P0
- **Labels:** `backend`, `demo`

### T-314: Deployment + Environment Validation
- **Description:** Deploy to Railway/Render/Fly.io. Single container (Docker). Validate all endpoints, voice pipeline, and demo flow on deployed environment.
- **AC:** Full demo runnable on deployed URL. Latency within targets. No localhost-only dependencies.
- **Hours:** 4
- **Priority:** P0
- **Labels:** `backend`, `demo`

### T-315: Offline Fallback — faster-whisper
- **Description:** Integrate faster-whisper as STT fallback for venue WiFi failure. Toggle-able via config. Test full voice flow on offline path.
- **AC:** Voice queries work with faster-whisper when Google STT is unreachable. Accuracy acceptable for demo queries.
- **Hours:** 3
- **Priority:** P1
- **Labels:** `voice`, `demo`

### T-316: Timed Demo Rehearsals
- **Description:** 3+ timed run-throughs of the full 2-minute demo storyboard. Log timing per segment. Identify and fix any segment exceeding its time budget.
- **AC:** 3 consecutive runs complete without failures. Total time 2 min ±10s. Each segment within budget. Transitions smooth.
- **Hours:** 4
- **Priority:** P0
- **Labels:** `demo`

### T-317: Failure Injection Testing
- **Description:** Test: LLM timeout mid-demo, network drop during voice query, database slow query, audio playback failure. Verify graceful handling for each.
- **AC:** Each failure scenario handled gracefully. No hard crashes. Fallback paths work. Recovery is quick.
- **Hours:** 3
- **Priority:** P0
- **Labels:** `demo`, `backend`

**Phase 3b Total: ~26 hours**

---

## TOTAL ESTIMATED HOURS: ~213 hours

> [!NOTE]
> At 8 hours/day for a 3-person team across 17 working days = 408 available hours. This leaves ~47% buffer, which is appropriate given LLM prompt iteration uncertainty and integration debugging that's hard to estimate precisely.
