# Meridian — Product Blueprint

### AI Procurement Analyst — Build-Ready Specification

### Kaya AI India Hackathon 2026 · Stage 2 Implementation Guide

---

## PART 1 — PRODUCT STORY

### One-line positioning

**Meridian is the AI procurement analyst that reads every contract, watches every PO, and explains every decision — out loud, on demand, with the receipts.**

### Elevator pitch (30 seconds)

Construction procurement teams sign contracts, open POs, and pick vendors using judgment built from memory and spreadsheets. Nobody has time to reread every clause or cross-check every vendor's history before a decision gets made. Meridian is an AI analyst that has already read everything — every contract, every PO, every vendor's track record — and will tell you, in plain language or out loud, what's dangerous, what's about to go wrong, and why. Every answer cites its source. Nothing it says is a black box.

### 2-minute hackathon pitch

Procurement teams don't fail because they lack data. They fail because the data lives in five different places and nobody has time to synthesize it before a decision is due. A contract gets signed because rereading forty pages of boilerplate for the one dangerous clause is a job nobody wants. A PO becomes a dispute because the vendor's history was in a different spreadsheet than the one someone glanced at. A vendor gets picked on gut feel because building a defensible comparison takes an afternoon nobody has.

Meridian collapses that gap. Upload a contract — Meridian reads it clause by clause and tells you what's risky before you sign, not after. It watches your open POs and tells you which ones are heading toward a dispute, before the delivery date arrives. When you're comparing vendors, it doesn't just rank them — it tells you exactly what would need to change for the ranking to flip. And because procurement managers are in meetings, on-site, on calls — not always at a keyboard — you can ask Meridian any of this out loud, and it answers out loud, while the evidence appears on screen so you can check its work.

The thing that makes Meridian one system instead of five features bolted together: a risky clause it finds in your contract is the same signal that puts a PO on the watchlist, which is the same signal that changes a vendor recommendation. One reasoning chain, three views into it, always cited, always explainable.

### 5-minute investor pitch (additional material beyond the 2-minute version)

**Why existing procurement software fails:** ERP and procurement platforms (SAP Ariba, Coupa, Oracle Procurement) are systems of record — they store contracts and POs, they don't read or reason about them. Reconciliation tools (invoice-matching, OCR pipelines) are reactive: they catch a problem after the money has moved. Neither tells a procurement manager _this contract is dangerous before you sign it_ or _this PO is going to become a dispute before it does_. That gap — prevention and prediction, not reconciliation — is underserved because it requires actually reasoning over unstructured contract language and vendor history together, which is a genuinely hard NLP + forecasting problem, not a database problem.

**Why Meridian is different, structurally:** Every other AI procurement tool on the market is a single-mode chatbot layered on top of document search. Meridian maintains one shared knowledge store — clauses, vendor history, risk signals — and every feature is a different lens on that same store. A clause flagged as risky doesn't just sit in a report; it becomes a feature input for Ghost PO scoring and for vendor counterfactuals. This is closer to how a real analyst thinks (holding context across documents) than to how a chatbot answers (one document, one question, no memory of the last one).

**Business impact:** the ROI story is concrete and calculable — dollars saved from clauses renegotiated before signature, disputes avoided by early intervention, hours saved because a vendor decision arrives pre-justified instead of requiring an afternoon of manual comparison.

**Why judges remember Meridian after 40 demos:** most competitors show a dashboard. Meridian's demo has a spoken moment — an AI analyst voice reading a live risk briefing, and a live phone call where it catches a vendor contradicting a signed contract in real time. Judges remember voices and contradictions; they don't remember tables.

### Product philosophy

Explainability is not a feature of Meridian — it is the constraint every feature is designed inside of. An unexplained number is treated as a bug, not an insight. Meridian would rather say "I'm not confident enough to flag this" than produce an unsupported risk score. This is also why the voice layer speaks in the same cited, source-grounded language the UI shows — it is never a friendlier gloss on a black box.

### The transformation

Before Meridian: a procurement manager reads contracts reactively, discovers vendor problems after they've cascaded, and defends vendor decisions from memory when leadership asks "why him and not the other guy."

After Meridian: the manager starts the day with a 30-second spoken briefing telling them what needs attention and why, reviews flagged contracts with an assistant that already found the dangerous clause, and walks into a vendor decision with a citation trail already built. The manager's judgment is still the final word — Meridian's job is to make sure that judgment is fully informed and instantly defensible.

---

## PART 2 — USER JOURNEY

### Journey map

```
Login / Dashboard (voice briefing plays automatically)
        ↓
Upload Contract  →  AI Processing (extraction → clause segmentation → risk scoring)
        ↓
Contract Risk Report (clause-by-clause, voice Q&A available)
        ↓
Ghost PO Watchlist (risk signals inherited from contract store)
        ↓
Vendor Comparison  →  Counterfactual ("what would flip this?")
        ↓
[Optional] Negotiation Simulator — live call cross-referenced against contract
        ↓
[Optional] Collusion Graph — bid cluster analysis
        ↓
Audit Trail (every action across the session, fully cited)
```

### Screen-by-screen

**1. Dashboard**

- _User sees:_ a spoken morning briefing auto-plays (mutable), summary cards (contracts pending review, PO watchlist count, vendor decisions pending), a persistent voice mic button.
- _AI is doing:_ Ghost PO Engine has already run overnight/on-schedule against all open POs; briefing text is generated once and cached, not regenerated per page load.
- _Backend:_ `GET /dashboard` aggregates cached risk summaries; TTS audio for the briefing is pre-synthesized and cached, not generated live, for demo reliability.
- _DB:_ reads from `ghost_po_scores`, `risk_signals`, `audit_logs` (recent activity feed).

**2. Upload Contract**

- _User sees:_ drag-and-drop upload, file type validation, progress indicator.
- _AI is doing:_ nothing yet — this triggers the pipeline.
- _Backend:_ `POST /contracts/upload` stores raw file, kicks off async extraction job (background worker).
- _DB:_ new row in `contracts` (status: `processing`).

**3. AI Processing (transitional state)**

- _User sees:_ a staged progress indicator — "Extracting text → Segmenting clauses → Scoring risk" — not a spinner. This is a deliberate UX choice: showing reasoning stages builds trust and covers latency.
- _AI is doing:_ OCR (if scanned) → clause segmentation → per-clause LLM risk classification → rollup scoring.
- _Backend:_ `POST /contracts/analyze` (triggered automatically post-upload); writes to `clauses` and `risk_signals` as each stage completes, so the frontend can poll/stream partial progress.
- _LLM reasoning:_ few-shot prompted classification per clause against a fixed risk rubric (see Part 5).

**4. Contract Risk Report**

- _User sees:_ overall score (0–100), top 3 risk drivers surfaced first, full clause list color-coded by tier, each clause expandable to show source text and plain-language explanation. A voice mic lets the user ask "any risky clauses?" or "summarize the payment terms" — answered aloud with the relevant clause highlighted on screen simultaneously.
- _Backend:_ `GET /contracts/{id}`; voice queries route through `POST /voice/query` with contract context attached.
- _DB:_ reads `clauses`, `risk_signals`; voice interaction writes to `voice_sessions` and `audit_logs`.

**5. Ghost PO Watchlist**

- _User sees:_ ranked list of open POs by dispute/delay risk, each with driving signals ("vendor's historical late-delivery rate," "price volatility for this category"), and — critically — a visible link where a PO's risk score cites back to a clause flagged in Part 3/4 if that clause is a contributing factor. This is the feature-connection moment made visible in the UI, not just the backend.
- _Backend:_ `GET /ghostpo/analyze` or `POST /voice/query` → "what needs attention today" → same endpoint, spoken response.
- _DB:_ `ghost_po_scores` joined against `risk_signals` and `vendor_history`.

**6. Vendor Comparison**

- _User sees:_ side-by-side rubric scores per vendor, overall ranking, and a counterfactual panel: "Vendor B would outrank Vendor A if delivery reliability scored 1 point higher." Sliders let the user (or a judge) interactively adjust a criterion and watch the ranking recompute live.
- _Backend:_ `POST /vendors/compare`; counterfactual recomputation is rule-based (deterministic), not re-prompted to the LLM, so slider interaction is instant and demo-safe.
- _DB:_ `vendor_scores`, `counterfactuals`.

**7. Negotiation Simulator (demo mode)**

- _User sees:_ a call interface — waveform animation while "vendor" audio plays, live transcription streaming, and a real-time alert card when a contradiction is detected, citing the exact clause.
- _Backend:_ STT → term extraction → semantic match against `clauses` (already embedded from step 3) → contradiction flag. See Part 5 and the dedicated Voice Architecture section.
- _DB:_ writes to `voice_sessions`, `audit_logs`.

**8. Collusion Graph**

- _User sees:_ force-directed relationship graph, vendor clusters visually grouped, edges clickable to reveal the shared signal (IP, bank account, timing).
- _Backend:_ `POST /collusion/analyze` (batch, not real-time — this runs on the synthetic bid dataset).
- _DB:_ `collusion_signals`.

**9. Audit Trail**

- _User sees:_ a chronological, filterable log of every AI output across the session — text and voice — each entry expandable to its full reasoning and citation.
- _Backend:_ `GET /audit/{entity_id}`.
- _DB:_ `audit_logs` is the single cross-cutting table every other engine writes to.

---

## PART 3 — APPLICATION FLOW

```
User Upload (contract / PO / invoice)
        ↓
Document Extraction (PyMuPDF; OCR fallback via Tesseract/Google Vision)
        ↓
Clause / Line-Item Segmentation
        ↓
Embedding (text-embedding-004 or SentenceTransformers → pgvector/ChromaDB)
        ↓
Risk Engine (few-shot LLM classification per clause + rule-weighted rollup)
        ↓
Knowledge Store (Postgres: clauses, risk_signals — the shared "brain")
        ↓
   ┌────────────────────┬─────────────────────┬───────────────────────┐
   ↓                    ↓                     ↓                       ↓
Ghost PO Engine    Vendor Intelligence   Negotiation Simulator   Collusion Engine
(reads risk_signals (reads risk_signals   (reads clauses via       (independent —
+ vendor_history)   + vendor_scores)      embedding retrieval)     reads bid dataset)
   ↓                    ↓                     ↓                       ↓
   └────────────────────┴─────────────────────┴───────────────────────┘
                              ↓
                    Counterfactual Engine
                    (rule-based recompute over vendor_scores)
                              ↓
                        Audit Trail
                    (every stage writes here)
                              ↓
                         Dashboard
                  (aggregates + voice briefing)
```

**Stage explanations:**

- **Extraction:** native text extraction where possible; OCR only as fallback (OCR is slower and noisier — always prefer native PDF text layer).
- **Segmentation:** rule-based clause boundary detection (numbered sections, headers) rather than LLM-based segmentation — faster, deterministic, and avoids the LLM hallucinating clause boundaries.
- **Embedding:** every clause is embedded once at ingestion time and stored, so retrieval (for voice Q&A and negotiation-simulator matching) never re-embeds the contract live.
- **Risk Engine:** the only stage that calls an LLM per-unit-of-work (per clause). Everything downstream of this consumes its structured output, not raw text — this is what keeps Ghost PO and Vendor Intelligence fast and deterministic.
- **Knowledge Store:** this is the architectural decision that makes Meridian "one brain." It is a normal Postgres schema, not a separate knowledge graph service — see Part 6 for why.

---

## PART 4 — FEATURE CONNECTIONS

```
Risky clause identified (e.g. vague delivery terms, uncapped liability)
        ↓
Written to risk_signals, tagged with source_type=clause, contract_id, clause_id
        ↓
Ghost PO Engine queries risk_signals WHERE vendor_id = X
        ↓
   If a PO's vendor has an open contract with a flagged clause relevant to
   that PO's category → PO's risk score includes a "contract_risk" component,
   citing the specific clause
        ↓
Vendor Intelligence reads the same risk_signals when scoring that vendor
   on a comparison rubric criterion (e.g. "contract terms favorability")
        ↓
Counterfactual Engine, when explaining a ranking, can now say:
   "Vendor A's contract-risk signal (clause 4.2, uncapped liability)
    is suppressing their terms score by 0.4 points"
        ↓
Negotiation Simulator retrieves the SAME clause_id via embedding search
   when checking a vendor's verbal claim against the contract
        ↓
Audit Trail links all four events (clause flag → PO risk → vendor score →
   simulator check) under one contract_id / clause_id thread
```

**This is the concrete, buildable version of "one AI brain":** it is not a metaphor — it is `risk_signals.clause_id` being a foreign key that four different engines read. This is the single most important thing to get right in Week 1, because every subsequent feature's "wow" depends on this join existing before you build the UI that visualizes it.

---

## PART 5 — AI REASONING PIPELINE

### 5.1 Contract Risk Scoring

- **Input:** extracted clause text + clause metadata (section number, page).
- **Reasoning:** few-shot prompted LLM call per clause, fixed rubric (categories: liability, termination, payment terms, force majeure, delivery obligations, IP/confidentiality). Prompt includes 3–4 worked examples per category showing input clause → risk tier → explanation, to keep classification consistent across clauses.
- **Rule engine layer:** rollup score is NOT LLM-computed — it's a deterministic weighted sum (High=3, Medium=1, Low=0, weighted by category importance) so the headline number never varies between runs on the same input.
- **Embeddings:** each clause embedded and stored for later retrieval (voice Q&A, negotiation simulator).
- **Output:** `{clause_id, risk_tier, explanation, category, source_page}` per clause; aggregate `{overall_score, top_3_drivers}`.
- **Confidence scoring:** LLM asked to self-report confidence (low/med/high) per classification; low-confidence flags are shown but visually distinguished, never silently hidden.
- **Fallback:** if the LLM call fails or times out on a clause, that clause is marked `unscored` and surfaced as such in the UI — never silently dropped or defaulted to "Low risk."

### 5.2 Ghost PO Detection

- **Input:** open PO record + joined vendor_history + relevant risk_signals for that vendor/contract.
- **Reasoning:** rule-weighted score (not LLM) — combines: vendor late-delivery rate, dispute frequency, price volatility for category, order-size deviation from vendor's typical, and contract-risk-signal boost (Part 4). Rule-weighted, not ML-classifier, is the correct choice for 3 weeks: deterministic, explainable, no training data risk.
- **Output:** ranked watchlist with per-PO signal breakdown.
- **Stretch:** simple logistic regression over the synthetic dataset if time allows, but rule-weighted is the reliable baseline and should ship first.

### 5.3 Vendor Counterfactual Engine

- **Input:** rubric criteria + per-vendor scores (LLM-graded 0–2 per criterion, same few-shot pattern as Risk Scoring).
- **Reasoning:** counterfactual generation is rule-based recomputation — given the scoring formula, solve for "minimum delta to criterion X that flips the ranking." This is arithmetic, not generation, and must stay that way for live-demo determinism.
- **Output:** `{winning_vendor, runner_up, flipping_criterion, required_delta}`.

### 5.4 Negotiation Simulator

- **Pipeline:** vendor audio → STT transcript → statement extraction (LLM: pull out factual claims like "30 days," "no penalty clause") → embedding of the claim → similarity search against `clauses` embeddings for that contract → LLM contradiction check on the top-matched clause (structured yes/no + explanation) → if contradiction: risk score bump + UI alert + TTS spoken flag.
- **Determinism note:** only the final contradiction judgment is LLM-based; retrieval is embedding similarity (deterministic given fixed embeddings), and the audio input is scripted — so the only live-variable step is one bounded LLM call on a pre-known clause, which is a safe latency/reliability profile for live judging.

### 5.5 Vendor Collusion Detection

- **Input:** synthetic bid dataset (IP, bank account, registration address, timestamp, price per vendor per tender).
- **Reasoning:** entirely rule-weighted signal scoring (no LLM) — this is intentional; collusion detection should look like real fraud-analytics engineering, not an LLM guessing. Louvain community detection on the resulting similarity graph.
- **Output:** vendor clusters + per-edge signal citations.

### Error handling & fallbacks (cross-cutting)

- Every LLM call wrapped with a timeout (recommend 8s) and a single retry; on second failure, the item is marked `unscored`/`needs review`, never silently defaulted.
- All demo-critical paths (dashboard briefing, negotiation simulator) use **pre-computed/cached outputs**, generated ahead of time and served instantly — live LLM calls during judging are reserved only for genuinely interactive moments (the counterfactual slider, live voice Q&A), where a brief loading state is acceptable and expected.

---

## PART 6 — TECHNICAL ARCHITECTURE

### High-level decision: monolith, not microservices

A single FastAPI monolith with background workers (not separate microservices per engine) is the correct call for a 3-week, 2–4 person build. Microservices add deployment/networking surface area that has zero payoff at this scale and materially increases the odds of a live-demo failure from a service being down. Split into services only if the team is large enough that engineers are blocking each other on the same codebase — unlikely at 2–4 people.

### Why Postgres + pgvector over a separate knowledge graph service

Part 4's "one brain" behavior is achievable with foreign keys in a relational schema — `risk_signals.clause_id`, `ghost_po_scores.risk_signal_id`, etc. A dedicated graph database (Neo4j) adds real value at a scale/complexity Meridian doesn't have in 3 weeks and doubles your infrastructure surface for no demo-visible benefit — the "graph" that judges see (collusion relationship graph) is a _rendering_ concern (NetworkX + D3), not a _storage_ concern. Use Postgres with pgvector for embeddings; skip a standalone vector DB and standalone graph DB both.

### Stack

| Layer            | Technology                                                                                                                                | Why                                                                             |
| ---------------- | ----------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| Backend          | FastAPI (Python), monolith + background workers (Celery or FastAPI `BackgroundTasks` for hackathon scale)                                 | Fast to build, async-friendly for LLM I/O                                       |
| Database         | PostgreSQL + pgvector extension                                                                                                           | One database for relational + vector data — fewer moving parts                  |
| LLM              | Gemini 2.5 Flash                                                                                                                          | Fast, cheap, good enough for rubric-based classification                        |
| Embeddings       | text-embedding-004                                                                                                                        | Native pairing with Gemini, avoids extra API surface                            |
| Document parsing | PyMuPDF (fitz); Tesseract/Google Vision OCR fallback                                                                                      | Native text extraction preferred; OCR only as fallback                          |
| STT              | Google Cloud Speech-to-Text (primary) + Gemini native audio (secondary path for conversational voice) + faster-whisper (offline fallback) | See Voice Architecture section for full rationale                               |
| TTS              | Google Cloud TTS                                                                                                                          | Reliability + low latency over ElevenLabs' higher quality — see rationale below |
| Frontend         | React + Tailwind CSS                                                                                                                      | Fast to build enterprise-clean UI                                               |
| Visualization    | Recharts (scores, timelines), D3 (collusion graph)                                                                                        | Recharts for standard charts, D3 only where force-directed graph is needed      |
| Auth             | Simple JWT, single-tenant for hackathon (multi-tenant schema, single-tenant enforcement)                                                  | Don't build real multi-tenancy; design schema so it _could_ extend              |
| Deployment       | Single container (Docker), deployed to Railway/Render/Fly.io                                                                              | One-command deploy, minimal ops surface for a hackathon                         |
| Monitoring       | Structured logging to stdout + a `/health` endpoint                                                                                       | No need for a full observability stack at this scale                            |

### Offline demo mode (critical)

Every demo-path output (dashboard briefing text + audio, negotiation simulator transcript/detection, the specific contract and vendor set used in the live walkthrough) is **pre-computed and cached in the database ahead of time**, with a documented "demo reset" script that repopulates known-good state. Live LLM calls happen only where the demo _needs_ to show liveness (the interactive counterfactual slider, an ad-hoc voice question a judge asks). This is the single highest-leverage reliability decision in the whole architecture — rehearsed, cached paths for the scripted beats; live calls only where liveness is the point.

### Folder structure

```
meridian/
  backend/
    app/
      api/            # route handlers per Part 8
      engines/         # risk_engine.py, ghostpo_engine.py, counterfactual_engine.py,
                        # collusion_engine.py, negotiation_engine.py
      voice/           # stt.py, tts.py, intent_router.py
      models/          # SQLAlchemy models per Part 7
      workers/          # background jobs (document processing pipeline)
      prompts/          # versioned prompt templates, few-shot examples per rubric
    tests/
  frontend/
    src/
      pages/            # one per Part 9 screen
      components/       # RiskCard, VoiceMic, CounterfactualSlider, CollusionGraph, etc.
      lib/               # API client, audio handling
  data/
    synthetic/           # generator scripts for Ghost PO + collusion datasets
    sample_contracts/    # planted-risk demo contracts
  scripts/
    demo_reset.py        # repopulates known-good demo state
```

---

## PART 7 — DATABASE DESIGN

```
users
  id, name, email, role, created_at

projects
  id, name, org_id, created_at

contracts
  id, project_id, vendor_id, filename, status (processing|scored|error),
  overall_risk_score, uploaded_at, raw_text_ref

clauses
  id, contract_id, section_number, page, text, category,
  risk_tier (low|med|high), explanation, confidence, embedding_vector,
  llm_model_version

purchase_orders
  id, project_id, vendor_id, category, value, order_date,
  expected_delivery_date, status

invoices
  id, po_id, amount, submitted_at, matched (bool)

vendors
  id, name, registration_address, bank_account_ref, contact_info

vendor_history
  id, vendor_id, category, late_delivery_rate, dispute_count,
  avg_order_value, price_volatility_index

risk_signals
  id, source_type (clause|vendor_history|po), source_id, vendor_id,
  contract_id NULLABLE, signal_type, severity, description, created_at
  -- this is the cross-cutting join table described in Part 4

ghost_po_scores
  id, po_id, risk_score, driving_signals (JSON array of risk_signal ids),
  computed_at

vendor_scores
  id, vendor_id, tender_id, criterion, score (0-2), reasoning, cited_clause_id NULLABLE

counterfactuals
  id, tender_id, winning_vendor_id, losing_vendor_id, flipping_criterion,
  required_delta, generated_at

collusion_signals
  id, vendor_a_id, vendor_b_id, signal_type (ip|bank|address|timing|price_pattern),
  strength, tender_id

voice_sessions
  id, user_id, context_type (dashboard|contract|vendor|negotiation_sim),
  context_id NULLABLE, transcript, intent, response_text, audio_ref,
  cited_entities (JSON), started_at, ended_at

audit_logs
  id, entity_type, entity_id, action, actor (user|ai), reasoning,
  citations (JSON), timestamp
  -- every engine writes here; this is the single source for Part 9's audit screen
```

Relationships: `clauses.contract_id → contracts.id`; `risk_signals.source_id` polymorphic to `clauses`/`vendor_history`/`purchase_orders`; `ghost_po_scores.po_id → purchase_orders.id`; `vendor_scores.cited_clause_id → clauses.id` (this FK is what makes the counterfactual able to cite a contract clause); `voice_sessions.context_id` polymorphic to whatever screen the query originated from.

---

## PART 8 — API DESIGN

| Endpoint                               | Purpose                             | Key request/response                                                                                        | DB                                                                                | LLM                                               | Latency target      |
| -------------------------------------- | ----------------------------------- | ----------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------- | ------------------------------------------------- | ------------------- |
| `POST /contracts/upload`               | Upload raw file, create record      | `file` → `{contract_id, status}`                                                                            | insert `contracts`                                                                | none                                              | <500ms              |
| `POST /contracts/analyze`              | Trigger extraction+scoring pipeline | `{contract_id}` → `{job_id}`                                                                                | writes `clauses`, `risk_signals`                                                  | per-clause classification                         | async, 10–30s total |
| `GET /contracts/{id}`                  | Fetch full risk report              | → `{overall_score, clauses[], top_drivers[]}`                                                               | read `contracts`, `clauses`                                                       | none                                              | <200ms              |
| `POST /ghostpo/analyze`                | Recompute watchlist                 | `{project_id}` → `{watchlist[]}`                                                                            | read `purchase_orders`, `risk_signals`, `vendor_history`; write `ghost_po_scores` | none (rule-weighted)                              | <1s                 |
| `GET /ghostpo/watchlist`               | Fetch cached watchlist              | → `{pos: [{po_id, risk_score, signals[]}]}`                                                                 | read `ghost_po_scores`                                                            | none                                              | <200ms              |
| `POST /vendors/compare`                | Score + rank vendors for a tender   | `{tender_id, vendor_ids[]}` → `{ranking[], scores[]}`                                                       | write `vendor_scores`                                                             | per-criterion grading                             | 3–8s                |
| `GET /vendors/counterfactual`          | Fetch flip-condition explanation    | `{tender_id}` → `{flipping_criterion, delta}`                                                               | read/write `counterfactuals`                                                      | none (rule-based)                                 | <300ms              |
| `POST /collusion/analyze`              | Run collusion detection on bid set  | `{tender_id}` → `{clusters[], graph_edges[]}`                                                               | write `collusion_signals`                                                         | none                                              | 1–3s                |
| `POST /voice/query`                    | Universal voice intent router       | `{audio or text, context_type, context_id}` → `{transcript, intent, response_text, audio_url, citations[]}` | write `voice_sessions`, `audit_logs`; reads relevant context tables               | STT + intent classification + response generation | 2–5s (streamed)     |
| `POST /negotiation-sim/run`            | Execute scripted call pipeline      | `{audio_clip_id, contract_id}` → `{transcript, contradictions[]}`                                           | read `clauses` embeddings; write `voice_sessions`                                 | statement extraction + contradiction check        | <4s (pre-cacheable) |
| `GET /dashboard`                       | Aggregate summary + briefing        | → `{cards, briefing_text, briefing_audio_url}`                                                              | read across `ghost_po_scores`, `risk_signals`                                     | none if cached                                    | <300ms (cached)     |
| `GET /audit/{entity_type}/{entity_id}` | Full cited history for an entity    | → `{events[]}`                                                                                              | read `audit_logs`                                                                 | none                                              | <300ms              |

**Design note:** `/voice/query` is deliberately one endpoint for the entire voice surface (dashboard briefing questions, contract Q&A, vendor comparison questions), differentiated only by `context_type`/`context_id`. This is what makes voice feel like one assistant instead of five bolted-on mic buttons — see Voice Architecture, section 8.1.

---

## PART 9 — UI/UX

Design language: enterprise-serious, information-dense but not cluttered — closer to **Linear/Stripe Dashboard** than to a consumer chat app. Voice is an ambient layer (a persistent mic affordance + a response panel), never a full-screen chatbot takeover — the underlying data view stays visible while voice responds, since procurement decisions need the evidence on screen, not just in the ear.

**Dashboard**

- Cards: "Contracts pending review," "PO watchlist (N flagged)," "Vendor decisions pending." Risk indicators use a consistent 3-tier color system (used everywhere in the product — muted amber/red, not alarmist neon, to match the enterprise tone).
- Voice: briefing auto-plays on load (mutable), waveform-style animation while speaking, transcript appears as captions beneath it.
- Empty state: "No contracts uploaded yet" with a clear upload CTA, not a blank dashboard.

**Contract Upload / Processing**

- Staged progress ("Extracting → Segmenting → Scoring"), not a generic spinner — reinforces the "analyst thinking" narrative.
- Error state: if OCR/extraction fails, a clear message with a manual-retry option, never a silent failure.

**Contract Risk Report**

- Left panel: document viewer with clause highlights color-coded by risk tier, clickable to jump.
- Right panel: overall score (large, prominent), top 3 drivers, full clause list.
- Voice mic docked bottom-right; asking a question highlights the relevant clause in the left panel _while_ the answer is spoken — this simultaneous highlight-and-speak is the core "wow" micro-interaction for this screen.
- Loading state on per-clause scoring: skeleton rows filling in as each clause completes, not a blocking full-page loader.

**Ghost PO Watchlist**

- Sortable/filterable table, risk score as a horizontal bar (not just a number) for at-a-glance scanning.
- Each row expandable to show driving signals, with a visible citation link back to the contract clause when applicable (Part 4's connective tissue, made visible).

**Vendor Comparison**

- Side-by-side cards per vendor, radar chart for multi-criterion visual comparison, counterfactual panel below with interactive sliders.
- Micro-interaction: moving a slider triggers an immediate (client-side or <300ms server) ranking recompute with a subtle re-order animation — this is the single best "judges lean forward" moment in the static-UI portion of the demo.

**Negotiation Simulator**

- Call-style interface: waveform while audio plays, live transcript streaming below, a contradiction alert card slides in with a red accent and clause citation the moment it's detected, TTS explanation plays alongside.

**Collusion Graph**

- Force-directed graph, clusters visually separated by color, clicking an edge opens a side panel with the specific shared signal and its source data.

**Audit Trail**

- Chronological feed, filterable by entity type, each entry expandable — this is the "show your work" screen a skeptical judge (or real procurement director) would click into first.

**Cross-cutting states:** every async action gets a named progress state (never a bare spinner), every AI output has a visible confidence indicator when confidence is not high, every error state names what failed and offers a retry — this consistency is itself part of the "one system" feel.

---

## PART 10 — DEMO STORYBOARD (2 minutes, voice-first)

**0–15s — Hook**
Dashboard loads. Meridian's voice briefing plays automatically: _"Good morning. Three purchase orders need attention today. PO-214 has an 82% dispute risk, driven by a delayed-delivery pattern and a payment clause we flagged in the signed contract."_ Judges hear an AI say something specific and cited, unprompted, in the first 15 seconds — not a UI tour.

**15–35s — Contract Risk (the connective tissue moment)**
Cut to the contract that PO-214's briefing referenced. Presenter asks aloud: _"Why is this contract risky?"_ Meridian answers verbally while the exact clause highlights on screen — the same clause the morning briefing just cited. This is the single most important beat: it visually proves Part 4's "one brain" claim rather than asserting it.

**35–60s — Ghost PO Watchlist**
Cut to the watchlist. Presenter: _"What should I focus on today?"_ Meridian speaks the same PO-214 explanation, now shown in the ranked table with the driving signals — including the visible citation back to the clause just shown. Judges now see the same fact surface three ways (voice, contract view, watchlist) in under a minute.

**60–90s — Vendor counterfactual, live interaction**
Cut to vendor comparison. Presenter asks: _"Why did Vendor B lose?"_ Spoken answer + on-screen counterfactual. Presenter (or a judge, if invited) drags a criterion slider — ranking flips live on screen. This is the interactive proof-of-determinism moment.

**90–115s — Negotiation Simulator (the surprise beat)**
Cut to a simulated vendor call. Waveform plays, vendor audio says "we agreed to 30 days." Within seconds, a red alert slides in: _"Contradiction detected — Clause 4.2 specifies 15 days."_ Meridian speaks the flag aloud. This is engineered to be the clip judges rewatch.

**115–120s — Close**
Return to dashboard. One line, spoken and on-screen simultaneously: _"Meridian doesn't just flag risk — it traces how one bad clause becomes tomorrow's dispute."_ Cut.

**Reliability note:** every spoken line above is pre-cached audio generated ahead of time from a fixed script (Part 6's offline demo mode) — the only genuinely live computation on stage is the slider recompute and the negotiation simulator's contradiction check, both of which are bounded, fast, and rehearsed.

---

## PART 11 — DEVELOPMENT PLAN (3 weeks, 3–4 person team)

Assumed roles: **Engineer A** (backend/pipeline), **Engineer B** (AI/prompts/engines), **Engineer C** (frontend), **Engineer D** (data/voice, if team is 4; otherwise merged into A/B).

### Week 1 — Foundation (critical path: the shared knowledge store)

- **Backend (A):** Postgres schema (Part 7) live; document upload + extraction pipeline (PyMuPDF + OCR fallback); `/contracts/upload`, `/contracts/analyze`.
- **AI (B):** clause segmentation logic; risk classification prompt + few-shot examples; rollup scoring formula. This is the _single highest-priority deliverable of week 1_ — everything else depends on `clauses`/`risk_signals` existing and being populated.
- **Frontend (C):** upload screen, staged-progress UI, basic contract risk report layout (can build against mocked API responses in parallel).
- **Data (D):** synthetic Ghost PO dataset generator; 3–4 planted-risk sample contracts.
- **Milestone:** upload a contract → see a real, citation-backed risk report. **Do not proceed to Week 2 features until this works end to end.**

### Week 2 — Core features + connective tissue

- **Backend (A):** Ghost PO engine (rule-weighted, reads `risk_signals`); Vendor scoring + counterfactual engine (rule-based recompute).
- **AI (B):** vendor rubric grading prompts; verify `risk_signals → ghost_po_scores → vendor_scores` join chain actually produces cited outputs (Part 4) — test this explicitly, it's easy to build each engine in isolation and skip the join.
- **Frontend (C):** Ghost PO watchlist screen, vendor comparison screen with interactive slider.
- **Data/Voice (D):** begin voice pipeline — `/voice/query` intent router, STT integration, TTS integration, dashboard briefing generation + caching.
- **Milestone:** the Part 4 chain is demonstrable — a flagged clause visibly affects a PO's watchlist score and a vendor's ranking.

### Week 3 — Voice completion, demo features, hardening

- **Backend (A):** negotiation simulator pipeline; collusion detection engine + Louvain clustering.
- **AI (B):** negotiation simulator's contradiction-detection prompt tuning; collusion synthetic dataset tuning (cluster legibility — see prior review notes on 15–20 vendors, 2 clusters).
- **Frontend (C):** negotiation simulator UI, collusion graph (D3), audit trail screen, voice UX polish (waveform, streaming captions).
- **Data/Voice (D):** pre-generate and cache all demo-critical voice outputs; build `demo_reset.py`; full rehearsal of the 2-minute storyboard, timed.
- **Days 19–21:** demo hardening only — no new features. Fix reliability issues, re-cache anything flaky, rehearse the live segments (slider + negotiation sim) repeatedly.

### Priority classification

| Feature                                                           | Classification                                                             |
| ----------------------------------------------------------------- | -------------------------------------------------------------------------- |
| Contract Risk Scoring                                             | Must Build                                                                 |
| Ghost PO Watchlist                                                | Must Build                                                                 |
| Vendor Counterfactuals                                            | Must Build                                                                 |
| Voice dashboard briefing + contract Q&A                           | Must Build (this is now core, not stretch, per this session's requirement) |
| Audit Trail                                                       | Must Build (cheap, cross-cutting, and is the credibility screen)           |
| Negotiation Simulator                                             | Should Build                                                               |
| Voice Ghost PO briefing + vendor voice Q&A                        | Should Build                                                               |
| Vendor Collusion Detection                                        | Stretch Goal                                                               |
| General hands-free dashboard voice mode beyond the scripted paths | Stretch Goal                                                               |
| Real telephony / unscripted live calls                            | Do Not Build                                                               |
| Fine-tuned ML classifier (vs. rule-weighted) for Ghost PO         | Do Not Build (for this timeline)                                           |

**Critical path:** Week 1's extraction → clause scoring pipeline. Everything else is downstream of it. If Week 1 slips, cut Collusion Detection first, then general voice mode, before touching the three core engines or the dashboard briefing.

---

## VOICE ARCHITECTURE (dedicated section)

### Why voice matters here, not just because it's available

A procurement manager reviewing a contract on-site, in a meeting, or between calls doesn't want to click through a document tree — they want to ask "any risky clauses?" and get an answer while doing something else. Voice is the right modality specifically because procurement work is interstitial: it happens in the gaps between other tasks. This is also why voice output always shows citations on screen simultaneously — a spoken answer without visible evidence would violate Meridian's core explainability constraint, so voice is designed as _audio narration of the same cited evidence_, never a separate, less-grounded channel.

### 8. Stack recommendation and comparison

| Option                          | STT/TTS              | Verdict for this build                                                                                                                                                                                                                                                                                                                        |
| ------------------------------- | -------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Google Cloud Speech-to-Text** | STT                  | **Primary STT.** Mature, low-latency, strong accuracy on clear audio, generous free tier, no exotic setup. Best reliability-to-effort ratio for a 3-week build.                                                                                                                                                                               |
| **Google Cloud TTS**            | TTS                  | **Primary TTS.** Natural enough for an enterprise analyst voice, low latency, easy to pre-cache audio files ahead of the demo.                                                                                                                                                                                                                |
| Gemini native audio             | STT (conversational) | **Secondary path** for the conversational voice-query flow specifically (where you want STT + intent understanding in one call rather than STT→separate LLM). Use for `/voice/query`'s live interactive moments; don't rely on it for the negotiation simulator, where you want STT and reasoning as separable, individually-cacheable steps. |
| faster-whisper                  | STT                  | **Offline fallback only.** Run locally as a backup path if the live network connection is unreliable at the venue — not the primary path, since it's slower and lower accuracy than Google STT, but it's your insurance policy against venue wifi failing during judging.                                                                     |
| ElevenLabs                      | TTS                  | **Not recommended for this build.** Higher voice quality than Google TTS, but adds a third-party API dependency with its own latency/reliability profile for marginal demo benefit — the content of what's said matters far more to judges than voice naturalism. Reconsider only if Google TTS sounds noticeably robotic in testing.         |
| OpenAI Realtime API             | STT+TTS combined     | **Not recommended.** Genuinely impressive tech, but it's a full duplex streaming architecture that adds real integration complexity and a new latency/failure surface for a 3-week timeline — the payoff (marginally more natural conversational turn-taking) doesn't justify the risk of it breaking live.                                   |
| Deepgram                        | STT                  | **Not recommended.** No clear advantage over Google STT for this use case, adds an extra vendor/API key to manage.                                                                                                                                                                                                                            |
| Azure Speech                    | STT/TTS              | **Not recommended.** Same reasoning as Deepgram — no differentiated benefit over the Google stack already chosen for Gemini, and consolidating vendors reduces integration risk.                                                                                                                                                              |

**Bottom line: Google STT + Google TTS as the reliable backbone, Gemini native audio for the conversational intent-understanding step, faster-whisper as an offline safety net. Skip ElevenLabs, OpenAI Realtime, Deepgram, and Azure — not because they're worse technology, but because every additional vendor is one more thing that can fail during live judging for a benefit that doesn't move the needle on what judges are actually scoring.**

### 8.1 Voice Assistant architecture (`/voice/query`)

```
Audio input
    ↓
STT (Google Cloud Speech-to-Text)
    ↓
Intent classification (lightweight LLM call: classify into a fixed set of
   intents — summarize, find-risk, compare-vendors, explain-clause,
   what-needs-attention — plus extract entity references like "these two
   vendors" from context_id passed by the frontend)
    ↓
Route to the relevant engine's existing read path (NOT a new reasoning
   path — voice queries reuse Part 5's engines, they don't duplicate them)
    ↓
Response text generated (grounded in the engine's actual output + citations)
    ↓
TTS (Google Cloud TTS) — streamed back to frontend
    ↓
Frontend: plays audio + highlights cited entities on screen simultaneously
    ↓
Written to voice_sessions + audit_logs (transcript, intent, citations, timestamps)
```

This single pipeline serves the Voice Assistant, Contract Review Assistant, Dashboard Voice Mode, and Vendor Comparison Assistant from the requirements — they are the same endpoint with different `context_type` values, which is exactly what keeps this feeling like one assistant rather than five voice features.

### 8.2 Ghost PO Voice Briefing

Generated on a schedule (or on-demand for the demo), not per-request: the briefing text is composed from the current `ghost_po_scores` (top N by risk) using a template-constrained LLM call (fixed sentence structure, filled with real numbers and citations — not free-form generation), then synthesized to audio and cached. This keeps the briefing both natural-sounding and guaranteed to be numerically accurate to the underlying data.

### 8.3 Negotiation Simulator voice pipeline

As specified in the requirements — vendor audio → STT → statement extraction → semantic matching → clause retrieval → contradiction detection → risk scoring → evidence retrieval → real-time UI alert → TTS explanation. Per Part 5.4, only the contradiction judgment is a live LLM call; everything else is either scripted (the vendor audio) or deterministic (embedding retrieval).

### 9. Voice UX

- **Mic states:** idle (subtle pulse), listening (waveform responds to input amplitude), processing (three-dot "thinking" indicator, not a spinner — consistent with the staged-progress pattern used elsewhere), speaking (waveform driven by output audio).
- **Live transcription:** streamed word-by-word as STT returns partial results, so the user sees their own query being understood in real time.
- **Streaming responses:** TTS audio begins playing as soon as the first sentence of the response is synthesized, not after the full response — reduces perceived latency.
- **Interrupt handling:** a tap on the mic while Meridian is speaking stops playback immediately and starts listening — no "please wait" blocking state.
- **Citations appearing while speaking:** as each cited entity (clause, PO, vendor) is mentioned in the spoken response, its corresponding UI element highlights — synced via timestamp markers embedded when the response text is generated.
- **Confidence indicators:** if the underlying engine output had low confidence, the response panel shows a subtle "lower confidence" tag rather than a fully authoritative-sounding answer — voice output inherits the same honesty constraint as text output.

### 10. Voice in the product story

Voice is not a novelty layer here — it's the interface for the moments procurement work actually happens in: standing in a meeting, walking a site, on a call with a vendor. A dashboard is something you check; a briefing is something you're told. Meridian's spoken briefing is designed to feel like the moment a real analyst would hand you a one-line summary before you even ask — and because it's built on the same cited knowledge store as every screen, it never says anything the UI can't immediately back up.

---

_This blueprint is the master planning document. Engineers should be able to begin Week 1 work directly from Parts 6, 7, 8, and 11 without a further planning meeting._
