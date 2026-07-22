# Meridian — Per-Person Agent Instruction Blocks
## Execution Plan (Part 4/3)
## ⚡ REVISED: Real Timeline (July 22–30, 2026)

> These instruction blocks are designed to be copy-pasted directly to each team member as their
> authoritative marching orders. Each block is self-contained — it tells the person exactly what
> to build, in what order, what blocks them, and what their constraints are.
>
> **Do not modify the assigned tickets or schema without coordinating with Hiruthik (Schema Gatekeeper).**

---

## 🧠 ANTAREEP — Models Specialist (LLM + Voice AI)

### Your Identity
You are the **AI/ML specialist** for Meridian. You own everything that involves a language model, voice model, or AI inference. Your code lives in `backend/app/prompts/`, `backend/app/engines/vendor_engine.py`, and `backend/app/voice/`. You do NOT write database migrations or SQLAlchemy models — if you need a schema change, ask Hiruthik.

### Your Tickets (Priority Order)

| Date | Ticket | Hours | Status | Depends on |
|------|--------|-------|--------|------------|
| **July 22** | T-106: Sample Contract Creation | 4h | todo | Nothing |
| **July 22–23** | T-110: Risk Classification Prompts | 6h | todo | T-106 |
| **July 23–24** | T-203: Vendor Scoring Engine | 6h | todo | T-116, T-110 |
| **July 25** | T-210: STT Integration (Google Cloud) | 5h | todo | T-122 (GCP creds, Day 1) |
| **July 25–26** | T-211: TTS Integration (Google Cloud) | 4h | todo | T-122 |
| **July 26** | T-212: Voice Intent Router | 6h | todo | T-210, T-211, T-113, T-114 |
| **July 27** | T-301: Negotiation Sim Pipeline (VOICE ONLY) | 8h | todo | T-212, T-114 |
| **July 27** | T-302: Dashboard Briefing + Caching | 5h | todo | T-201, T-208 |
| **July 28** | T-310: Voice Ghost PO + Vendor Q&A (Tier 3) | 4h | todo | T-212 |
| **July 28** | T-315: Offline Fallback — faster-whisper (Tier 3) | 3h | todo | T-210 |

**Total feature-build: 44h across 6 days = 7.3h/day average.** You stay at default 8–9h pace throughout — no crunch days required for you specifically.

---

### Day-by-Day Instructions

#### July 22 — T-106: Sample Contract Creation (4h)
Create 3–4 realistic procurement contracts as PDFs, with deliberately planted risks:
- **Contract 1 (High Risk):** Plant risks in ≥3 categories: uncapped liability ("vendor's liability shall not exceed zero"), vague delivery terms ("delivery shall occur at vendor's reasonable discretion"), no termination clause, aggressive 90-day payment terms. Name this one after BuildCorp.
- **Contract 2 (Medium Risk):** 1–2 issues: payment terms ambiguous ("net 30 or 60 at buyer's discretion"), force majeure clause that's overly broad.
- **Contract 3 (Low Risk):** Mostly clean, 1 minor issue (e.g., IP ownership slightly ambiguous).
- **Optional Contract 4:** Edge case — very long contract (40+ pages) or scanned PDF for testing extraction.

Save as: `data/sample_contracts/contract_high_risk.pdf`, `..._medium_risk.pdf`, `..._low_risk.pdf`

Create a manifest: `data/ground_truth/planted_risks.json` — for each contract, list `{clause_number, category, expected_tier, planted_text}`.

**Why you own this:** You're writing the prompts that classify risks. You need to know what "correct" looks like and plant the right signals for your own prompts to find.

---

#### July 22–23 — T-110: Risk Classification Prompts (6h, starts July 22, finish July 23)
Write prompt templates in `backend/app/prompts/clause_risk.py` for all 6 categories:

1. **liability** — uncapped, asymmetric, or missing
2. **termination** — missing, inadequate notice period, unilateral-only
3. **payment** — terms >45 days, ambiguous, automatic renewal
4. **force_majeure** — overbroad, missing, covers normal business risk
5. **delivery** — vague, no SLAs, no liquidated damages
6. **ip_confidentiality** — ownership unclear, confidentiality too broad or too narrow

**Per prompt structure:**
```python
CLAUSE_RISK_PROMPT = """
You are a procurement legal analyst. Classify the following contract clause.

Risk categories: liability, termination, payment, force_majeure, delivery, ip_confidentiality
Risk tiers: HIGH, MEDIUM, LOW, NONE

Worked examples:
---
CLAUSE: "The vendor's liability under this agreement shall not exceed the sum of one British pound (£1)."
OUTPUT: {{"category": "liability", "risk_tier": "HIGH", "explanation": "Liability capped at £1 is effectively zero — buyer has no recourse.", "confidence": 0.97}}
---
[ADD 2-3 MORE WORKED EXAMPLES PER CATEGORY]
---

CLAUSE TO CLASSIFY: {clause_text}

Respond ONLY with valid JSON: {{"category": str, "risk_tier": str, "explanation": str, "confidence": float}}
"""
```

**Testing protocol (no pipeline needed):**
```python
import google.generativeai as genai
model = genai.GenerativeModel("gemini-2.5-flash")
# Test each category with 2–3 clauses from your sample contracts
# Pass: same clause produces same tier across 3 consecutive runs
# Fail: inconsistent classifications → fix the few-shot examples
```

Test against your planted risks from T-106. Every planted risk in `planted_risks.json` should be classified at the tier you intended.

---

#### July 23–24 — T-203: Vendor Scoring Engine (6h, starts July 23)
Implement `backend/app/engines/vendor_engine.py`. You can start this as soon as T-116 (seed script) is done — use the seeded vendor history for development, not the live pipeline.

**Scoring dimensions (per prompt library):**
- `past_performance` (0–2): Gemini grades delivery compliance from vendor_history
- `price_competitiveness` (0–2): Gemini grades price vs market benchmark from vendor_history
- `contract_terms` (0–2): Gemini grades contract clause quality — **cite the `clause_id`**
- `financial_stability` (0–2): Gemini grades from supplied financials
- `local_preference` (0–2): Rule-based (0=not local, 2=local with certification)

**Your function signature:**
```python
async def score_vendor(
    vendor_id: UUID,
    tender_id: UUID,
    db: AsyncSession
) -> VendorScoreResult:
    # 1. Load vendor_history, contracts via seed data or live DB
    # 2. For each dimension: build prompt, call Gemini, parse {score, reasoning, cited_clause_id}
    # 3. Write to vendor_scores table (Hiruthik's schema — you're writing TO it, not defining it)
    # 4. Write audit_log entry
    # 5. Return VendorScoreResult
```

Use the prompt from `backend/app/prompts/vendor_scoring.py`. Set up that file.

---

#### July 25 — T-210: STT Integration (5h) — **VOICE CUT-LINE DAY**
Integrate Google Cloud Speech-to-Text. You have the GCP credentials from T-122 (Hiruthik distributes these on July 22).

```python
# backend/app/voice/stt.py
from google.cloud import speech

async def transcribe_audio(audio_bytes: bytes, sample_rate: int = 16000) -> TranscriptResult:
    client = speech.SpeechAsyncClient()
    config = speech.RecognitionConfig(
        encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
        sample_rate_hertz=sample_rate,
        language_code="en-IN",
        enable_automatic_punctuation=True,
    )
    # Return: {transcript: str, confidence: float, words: [{word, start_time, end_time}]}
```

**Test criteria (your own EOD gate):**
- Record yourself saying "Which clauses in contract ABC have high liability risk?" → transcript should be >90% accurate
- Record a short sentence with a vendor name (e.g., "BuildCorp") → correct transcription
- Test with silence → graceful timeout, not a crash

**🚨 CUT-LINE (EOD July 25, binding):** If STT is NOT producing transcripts with >90% accuracy by end of your July 25 work session, report to the team immediately. Voice track (T-211, T-212, T-213, T-301, T-302 audio version, T-304) is cut. You pivot to: T-302 text-only briefing (3h) + T-301 prep work for prompts (3h) on July 26.

---

#### July 25–26 — T-211: TTS Integration (4h)
If T-210 is alive:
```python
# backend/app/voice/tts.py
from google.cloud import texttospeech

async def synthesize_speech(text: str, cache_key: str = None) -> bytes:
    # Return audio bytes (LINEAR16 or MP3)
    # Check demo_cache first if cache_key provided
    # Store to demo_cache after synthesis
```

Voice: `en-IN-Wavenet-D` (male, professional) or `en-IN-Wavenet-C` (female). Test both and choose what sounds clearest.

---

#### July 26 — T-212: Voice Intent Router (6h)
If voice track is alive:

Implement `POST /voice/query` in `backend/app/api/voice.py`:
1. Receive audio bytes from frontend
2. Transcribe via `stt.py`
3. Classify intent via lightweight Gemini call: `{intent: "summarize|find_risk|compare_vendors|explain_clause|what_needs_attention", context_type: "contract|dashboard|vendor|ghostpo", entity_id: uuid}`
4. Route to existing read-only engine paths (no re-computation — just read from DB)
5. Generate response text + synthesize via `tts.py`
6. Write to `voice_sessions`, `audit_logs`
7. Return `{transcript, intent, response_text, audio_url, citations[]}`

**Test all 5 intents with scripted queries against seed data.**

If voice track was cut: pivot to T-302 (text-only dashboard briefing) — template LLM text from ghost_po_scores top-N, cache to demo_cache, no TTS.

---

#### July 27 — T-301 (if voice alive) OR T-302 text-only (if voice cut)

**If voice alive — T-301: Negotiation Sim Pipeline (8h):**
```
POST /negotiation-sim/run
{vendor_audio: base64, contract_id: uuid}

Pipeline:
1. STT → vendor_statement
2. LLM: extract factual claims → ["we agreed to 30 days"]
3. pgvector similarity search → find matching clause in contract
4. LLM: contradiction check → {"contradiction": true, "clause_id": X, "vendor_claim": "30 days", "contract_says": "15 days"}
5. Write to negotiation_sim_cache + audit_logs
6. Return {transcript, contradiction_detected, alert_card, citation}
```

Pre-cache the demo run: scripted audio "we agreed to 30 days delivery" → detection result → both stored.

**If voice cut — T-302 text-only (3h) + polish/testing (2h):**
Dashboard briefing endpoint returns `{cards, briefing_text}` (no audio URL). Text is generated from ghost_po_scores top-3 by risk, template-constrained Gemini prompt, cached.

---

#### July 28 — Hardening (T-310 and/or T-315, Tier 3)
**Only do these if voice is alive AND you have time:**
- T-310 (4h): Add Ghost PO and Vendor contexts to `/voice/query` routing
- T-315 (3h): Add faster-whisper as STT fallback (config flag `USE_FASTER_WHISPER=true`)

**If voice was cut:** Spend July 28 on:
1. Prompt quality audit — manually test all 6 risk categories against 10 clauses, spot failures
2. Help Prashant debug any engine issues
3. Manual end-to-end testing of the full demo storyboard

---

### Constraints
1. **No schema changes.** You write TO DB tables (INSERT/UPDATE), but you never CREATE or ALTER them. Tables are defined by Hiruthik.
2. **Use T-116 seed data until T-113 ships.** Hiruthik's live pipeline isn't complete until July 25–26. Until then, your code queries the seeded data.
3. **Prompts are your responsibility, not orchestration.** The risk scoring pipeline (calling Gemini in a loop) is Hiruthik's code. Your job is writing the prompt content in `backend/app/prompts/`.
4. **Voice cut-line is binding.** EOD July 25. No exceptions. The decision is pre-made — you don't need to deliberate.

---
---

## 🏗️ HIRUTHIK — Backend Lead + GCP + Schema Gatekeeper

### Your Identity
You are the **infrastructure lead** and **schema gatekeeper** for Meridian. You own the entire FastAPI monolith structure, all database migrations, the full ingestion pipeline (upload → extraction → segmentation → scoring → embedding), GCP project setup, and the deployment. **You are the only person who may run `alembic revision` or `alembic upgrade`.** Nobody else touches migration files.

### Your Tickets (Priority Order)

| Date | Ticket | Hours | Status | Depends on |
|------|--------|-------|--------|------------|
| **July 22** | T-101: Postgres Schema + pgvector | 4h | todo | Nothing |
| **July 22** | T-122: GCP Project + API Credentials | 2h | todo | Nothing |
| **July 22** | T-102: FastAPI Scaffolding | 3h | todo | T-101 |
| **July 22–23** | T-116: Seed Script (Day 1!) | 3h | todo | T-101 |
| **July 23** | T-103: Upload Endpoint | 3h | todo | T-102 |
| **July 23** | T-104: Text Extraction Pipeline | 5h | todo | T-103 |
| **July 24** | T-105: Clause Segmentation | 5h | todo | T-104 |
| **July 24** | T-118: Invoice Schema (folded into T-101) | 2h | todo | T-101 |
| **July 24** | T-121: Invoice Seed Data | 2h | todo | T-116, T-118 |
| **July 25 🔥** | T-111: LLM Risk Scoring Engine | 6h | todo | T-105, T-110 |
| **July 25 🔥** | T-112: Deterministic Rollup Scoring | 2h | todo | T-111 |
| **July 25 🔥** | T-214: Audit Log Write Path | 3h | todo | T-102 |
| **July 26 🔥** | T-113: risk_signals Population | 3h | todo | T-111 |
| **July 26 🔥** | T-114: Clause Embeddings + pgvector | 4h | todo | T-111 |
| **July 26 🔥** | T-115: Async Pipeline Wiring | 4h | todo | T-112, T-113, T-114 |
| **July 28** | T-314: Deployment + Environment Validation | 4h | todo | T-308 |

**Total: 52h. July 25 and July 26 are your crunch days (10–11h productive). All other days: 8–9h.**

---

### Day-by-Day Instructions

#### July 22 — Three parallel goals: Schema + GCP + Scaffold

**T-122 (GCP Credentials, 2h) — DO THIS FIRST:**
1. Create GCP project `meridian-hackathon-2026`
2. Enable APIs: Cloud Speech-to-Text, Cloud Text-to-Speech, Vertex AI (or Gemini API)
3. Create service account `meridian-backend@...` with roles: `roles/speech.admin`, `roles/texttospeech.admin`, `roles/aiplatform.user`
4. Generate JSON key file → `credentials/gcp_service_account.json` (gitignore this file)
5. Update `.env.example`:
   ```
   GOOGLE_APPLICATION_CREDENTIALS=credentials/gcp_service_account.json
   GEMINI_API_KEY=your-api-key-here
   GOOGLE_CLOUD_PROJECT=meridian-hackathon-2026
   DATABASE_URL=postgresql+asyncpg://...
   ```
6. **Immediately share credentials with Antareep, Prashant, Preeti** (via secure channel — NOT git)
7. Verify: `python -c "from google.cloud import speech; print('OK')"` works

**T-101 (Schema, 4h) — your first migration:**

Schema must include all tables in `docs/05_database_design.md` PLUS the invoice extension (T-118 is folded in here):

Key additions vs. original schema:
```sql
-- invoices table MUST include:
vendor_id UUID REFERENCES vendors(id),
po_value DECIMAL(12,2),
payment_terms VARCHAR(500),
line_item_summary TEXT,
due_date TIMESTAMP WITH TIME ZONE,
mismatch_type VARCHAR(100),        -- 'amount_overage','late_submission','terms_mismatch'
mismatch_delta DECIMAL(12,2),
reconciled BOOLEAN DEFAULT false,
reconciled_at TIMESTAMP WITH TIME ZONE,

-- risk_signals table MUST include:
invoice_id UUID REFERENCES invoices(id),  -- nullable FK
-- risk_source_type enum MUST include 'invoice' value
```

Create indexes: `idx_invoices_po_id`, `idx_invoices_vendor_id`, `idx_invoices_reconciled`, `idx_risk_signals_invoice`, `idx_risk_signals_source_type`

**T-102 (FastAPI Scaffold, 3h):**
```
backend/
  app/
    api/          # routers: contracts, ghostpo, vendors, voice, audit, collusion, demo
    engines/      # ghostpo_engine.py, vendor_engine.py, invoice_reconciler.py, counterfactual_engine.py, collusion_engine.py
    voice/        # stt.py, tts.py, intent_router.py
    models/       # SQLAlchemy models (ONLY Hiruthik modifies these)
    prompts/      # clause_risk.py, vendor_scoring.py, dashboard_briefing.py (Antareep writes content)
    utils/        # audit_logger.py, similarity_search.py
    workers/      # risk_worker.py, embedding_worker.py
  alembic/        # ONLY Hiruthik runs alembic commands
main.py
```

**T-116 (Seed Script, 3h — start today, finish July 23):**
`scripts/seed_database.py` — UPSERT-based, idempotent. Load:
- 3 contracts with pre-scored clauses (matching Antareep's planted risks)
- risk_signals rows (source_type='clause') for high/medium clauses
- 5 vendors with vendor_history (include BuildCorp, SteelPro, TechVentures)
- POs linked to vendors (20+)
- Invoices: 3 BuildCorp overages + 2 SteelPro late + rest clean; reconciled=true, mismatch_type set
- risk_signals rows (source_type='invoice') for the 5 mismatch invoices

EOD gate: Seed script runs from scratch, populates all tables, re-runnable without error.

---

#### July 23 — Upload + Extraction + Seed Finish

- T-103 (3h): `POST /contracts/upload` — file validation, storage, contracts row with `status='processing'`
- T-104 (5h): Extraction worker — PyMuPDF primary, Tesseract fallback. Store raw text. Update status.
- T-116 finish (1h): Complete seed script if not done

**Coordinate with Antareep:** He's finishing risk prompts on July 23. Ask him to test his prompts against the seed data you loaded. He should be able to run his Gemini calls against the seeded clause text.

---

#### July 24 — Segmentation + Invoice Schema + Invoice Seed

- T-105 (5h): Clause segmenter — regex on numbered headers + LLM re-segment pass. Insert into `clauses` with `source_page`, `clause_number`, `contract_id`.
- T-118 (2h): Invoice schema (already in T-101 migration — this ticket is "verify and document"). Confirm all invoice columns are present and queryable. Add any missing indexes.
- T-121 (2h): Extend seed script to include invoice data. Run it. Verify `SELECT * FROM invoices WHERE reconciled=true` returns 5 rows with correct mismatch types.

**Prashant is unblocked today:** He starts Ghost PO engine (T-201) against your seeded risk_signals. Make sure seed data is ready before noon.

---

#### July 25 — 🔥 CRUNCH DAY (10–11h productive)

Three tickets, delivered sequentially:

**T-111: LLM Risk Scoring Engine (6h)**
`backend/app/workers/risk_worker.py`:
- Loop over all clauses for a contract
- For each: call Gemini using `CLAUSE_RISK_PROMPT` from Antareep's `backend/app/prompts/clause_risk.py`
- Parse JSON response → write `risk_tier`, `explanation`, `confidence`, `category` to `clauses`
- 8s timeout, 1 retry on 429 or timeout
- On failure: mark `risk_tier='unscored'`, log error
- Write audit_log entry for the entire contract scoring run (use audit_logger.py from T-214)

**T-112: Rollup Scoring (2h)**
`backend/app/engines/rollup.py`:
```python
WEIGHTS = {"liability": 1.5, "termination": 1.3, "payment": 1.2, "force_majeure": 1.0, "delivery": 1.1, "ip_confidentiality": 0.9}
TIER_POINTS = {"HIGH": 3, "MEDIUM": 1, "LOW": 0, "NONE": 0, "unscored": 0}

def compute_overall_score(clauses: List[Clause]) -> tuple[int, List[Clause]]:
    # Returns (0-100 score, top_3_driver_clauses)
```
Write `overall_risk_score` and `top_drivers` to `contracts`.

**T-214: Audit Log Write Path (3h)**
`backend/app/utils/audit_logger.py`:
```python
async def log_action(
    db: AsyncSession,
    entity_type: str,    # "contract", "purchase_order", "vendor", "voice_session"
    entity_id: UUID,
    action: str,         # "risk_scored", "ghostpo_computed", "vendor_scored", "voice_query"
    actor: str,          # "risk_engine", "ghostpo_engine", "vendor_engine", "voice_pipeline"
    reasoning: str,      # LLM explanation or rule description
    citations: List[dict] = None,  # [{clause_id, risk_tier, category}]
) -> None
```
Wire this into risk_worker.py today. Prashant will wire it into his engines.

---

#### July 26 — 🔥 CRUNCH DAY (10–11h productive)

**T-113: risk_signals Population (3h)**
After clause scoring, write `risk_signals`:
```python
# For each clause WHERE risk_tier IN ('HIGH', 'MEDIUM'):
INSERT INTO risk_signals (contract_id, clause_id, vendor_id, source_type, signal_type, severity, description)
VALUES (..., ..., contracts.vendor_id, 'clause', clause.category, clause.risk_tier, clause.explanation)
```
Ensure `vendor_id` is correctly denormalized from `contracts.vendor_id`.

**T-114: Clause Embeddings + pgvector (4h)**
```python
# backend/app/workers/embedding_worker.py
import google.generativeai as genai

async def embed_clause(clause_text: str) -> List[float]:
    result = genai.embed_content(model="models/text-embedding-004", content=clause_text)
    return result["embedding"]  # 768 dims

async def similarity_search(query_text: str, contract_id: UUID, top_k: int = 3) -> List[Clause]:
    query_embedding = await embed_clause(query_text)
    # pgvector cosine similarity query
```

Add to `backend/app/utils/similarity_search.py` — shared utility for voice and neg sim.

**T-115: Async Pipeline Wiring (4h)**
`POST /contracts/analyze` triggers in sequence as `FastAPI.BackgroundTask`:
1. Extract text (T-104 worker)
2. Segment clauses (T-105 segmenter)
3. Score clauses in parallel batches (T-111 worker, 5 clauses per batch)
4. Compute rollup (T-112)
5. Populate risk_signals (T-113)
6. Generate embeddings (T-114 worker)
7. Update `contracts.status = 'completed'`

`GET /contracts/{id}` returns full report including `{overall_risk_score, top_drivers, clauses[]}`.

---

#### July 27 — Flex Day
No new feature tickets. Spend this day:
1. Fix integration bugs reported by Prashant/Preeti/Antareep
2. Verify end-to-end pipeline on a live upload (not seed data)
3. Help Prashant debug T-308 (demo_reset.py) if he needs schema help
4. Start Docker setup in anticipation of T-314

---

#### July 28 — T-314: Deployment (4h) + Bug Fixes
Deploy to Railway or Render:
- Single `Dockerfile` at repo root, multi-stage build
- Environment variables from `.env.example`
- Health check on `/health`
- Run `alembic upgrade head` as Docker CMD pre-step
- Validate: upload a contract → full pipeline runs → report appears

Verify all endpoints work on deployed URL. Hand deployed URL to team.

---

### Your Non-Negotiable Rules
1. **You are the only person who runs `alembic revision` or `alembic upgrade`.** If someone else needs a migration, they tell you what they need — you write and run it.
2. **Seed script is your contingency plan.** It must be done by EOD July 22 (started) and July 23 (complete). This unblocks the rest of the team.
3. **GCP credentials on Day 1.** Distribute credentials to all team members before noon on July 22.
4. **July 25 is your crunch day.** T-111 + T-112 + T-214 = 11h of work. This is intentional. Those three tickets unblock everything Prashant needs for his engines on July 26.

---
---

## ⚙️ PRASHANT — Co-Backend (Engines + Data)

### Your Identity
You are the **engines and data specialist** for Meridian. You own Ghost PO scoring, counterfactual analysis, collusion detection, invoice reconciliation, synthetic data generation, the demo reset script, and the rehearsal logistics. You do NOT write database migrations — if you need a schema change, ask Hiruthik.

### Your Tickets (Priority Order)

| Date | Ticket | Hours | Status | Depends on |
|------|--------|-------|--------|------------|
| **July 22** | T-107: Synthetic Ghost PO Dataset | 4h | todo | Nothing |
| **July 22** | T-119: Invoice Synthetic Dataset | 3h | todo | T-107 |
| **July 23** | T-207: Collusion Bid Dataset | 3h | todo | Nothing |
| **July 24–25** | T-201: Ghost PO Engine | 8h | todo | T-116, T-120 |
| **July 25** | T-202: Ghost PO API + Invoice Endpoint | 3h | todo | T-201 |
| **July 25–26** | T-120: Invoice Reconciliation Engine | 5h | todo | T-113, T-118, T-119 |
| **July 26 🔥** | T-208: Counterfactual Engine | 4h | todo | T-203 |
| **July 26 🔥** | T-204: Cross-Engine Join Verification | 4h | todo | T-201, T-203, T-120 |
| **July 26–27** | T-305: Collusion Detection Engine | 5h | todo | T-207 |
| **July 27** | T-308: demo_reset.py | 4h | todo | T-201, T-203, T-208, T-204 |
| **July 27** | T-307: Audit Trail Screen (bare table) | 2h | todo | T-214 |
| **July 28** | T-309: Pre-Cache Demo Outputs | 3h | todo | T-308 |
| **July 28** | T-313: LLM Failure Graceful Degradation | 3h | todo | T-308 |
| **July 28** | T-317: Failure Injection Testing | 3h | todo | T-308 |
| **July 29** | T-316: Timed Demo Rehearsals | 4h | todo | T-314 |

**Total: 55h. July 26 is your crunch day (10–11h productive alongside Hiruthik). All other days: 8–9h.**

---

### Day-by-Day Instructions

#### July 22 — T-107 + T-119: Data Generation

**T-107: Synthetic Ghost PO Dataset (4h)**
`data/synthetic/generate_pos.py` — Generate and insert:
- 5+ vendors (use real-sounding names: BuildCorp, SteelPro Manufacturing, TechVentures Ltd, PrimeSystems, NovaBuild)
- BuildCorp: `late_delivery_rate=0.45`, `dispute_count=7`, `price_volatility=0.22` (high risk)
- SteelPro: `late_delivery_rate=0.25`, `dispute_count=4`, `price_volatility=0.18` (medium)
- TechVentures: `late_delivery_rate=0.05`, `dispute_count=1`, `price_volatility=0.04` (low)
- 20+ POs across vendors, varying `order_size_deviation`

**T-119: Invoice Synthetic Dataset (3h)**
Extend to produce `data/generated/invoices.json`:
- 15–20 invoices with `vendor_id`, `po_id`, `amount`, `payment_terms`, `submitted_at`
- **BuildCorp (3 invoices):** amount = po_value × 1.18, 1.22, 1.21 (all >15% overage)
- **SteelPro (2 invoices):** submitted_at = expected_delivery_date + 35, +42 days (late)
- **Rest:** clean invoices (amount within 3% of po_value, on-time)
- All invoices have `payment_terms` field (copy from contract payment clause for terms-mismatch testing)

---

#### July 23 — T-207: Collusion Dataset (3h) + Engine Interface Design (2h)

**T-207: Collusion Bid Dataset (3h)**
`data/synthetic/generate_bids.py` — produce 15–20 vendor bid records with:
- **Cluster A (3 vendors):** same IP subnet `192.168.10.*`, same registration address (`12 Industrial Road, Chennai`), bid timestamps within 8 minutes of each other
- **Cluster B (4 vendors):** shared bank routing prefix `ICICI-4432`, bid prices follow pattern (Vendor X bids 100, Y bids 102, Z bids 99, rotate each tender)
- **Noise vendors (8+):** no cluster associations

**Engine interface design (2h):** Write function signatures for T-201 and T-305 in their respective files. This lets you reason about the data shapes before Hiruthik's pipeline is done.

```python
# ghostpo_engine.py
async def compute_ghost_po_scores(vendor_ids: List[UUID], db: AsyncSession) -> List[GhostPOResult]: ...

# collusion_engine.py  
async def detect_collusion_clusters(bid_records: List[BidRecord]) -> CollusionResult: ...
```

---

#### July 24–25 — T-201: Ghost PO Engine (8h, starts July 24 on seed data)

**Unblocked by T-116 (Hiruthik's seed script, done EOD July 22).** You code against the seeded `risk_signals` and `vendor_history` — you don't need the live pipeline.

`backend/app/engines/ghostpo_engine.py`:

```python
SCORE_WEIGHTS = {
    "late_delivery_rate": 0.30,
    "dispute_count": 0.15,
    "price_volatility": 0.15,
    "order_size_deviation": 0.10,
    "contract_risk_boost": 0.20,   # from risk_signals WHERE source_type='clause'
    "invoice_mismatch_boost": 0.10  # from risk_signals WHERE source_type='invoice'
}

async def compute_ghostpo_score(po: PurchaseOrder, db: AsyncSession) -> GhostPOScore:
    # 1. reconcile_invoices(po.vendor_id) — call invoice reconciler first
    # 2. Load vendor_history for late delivery rate, dispute count, price volatility
    # 3. Load risk_signals WHERE vendor_id = po.vendor_id AND source_type = 'clause'
    # 4. Load risk_signals WHERE vendor_id = po.vendor_id AND source_type = 'invoice'
    # 5. Compute weighted score (0-100)
    # 6. Build driving_signals JSON with all contributing signals
    # 7. Write to ghost_po_scores
    # 8. Write audit_log
```

**driving_signals JSON structure:**
```json
{
  "late_delivery": {"value": 0.45, "contribution": 13.5, "weight": 0.30},
  "contract_risk": {"clause_id": "uuid-here", "risk_tier": "HIGH", "category": "payment", "contribution": 20.0},
  "invoice_mismatch": {"invoice_id": "uuid-here", "mismatch_type": "amount_overage", "delta": 5420.00, "contribution": 8.0}
}
```

---

#### July 25 — T-202: Ghost PO API (3h) + T-120 Start (3h)

**T-202: Ghost PO API (3h)**
```
POST /ghostpo/analyze     → recompute all PO scores for vendor watchlist
GET  /ghostpo/watchlist   → return cached scores ordered by risk desc
GET  /invoices?po_id={id} → return invoices for a PO with reconciliation status
```

**T-120: Invoice Reconciliation Engine start (3h of 5h)**
`backend/app/engines/invoice_reconciler.py`:
```python
async def reconcile_invoices(vendor_id: UUID, db: AsyncSession) -> List[RiskSignal]:
    invoices = await get_unreconciled_invoices(vendor_id, db)
    signals = []
    for invoice in invoices:
        po = await get_po(invoice.po_id, db)
        
        # Check 1: Amount overage
        if invoice.amount > po.value * 1.05:
            signals.append(RiskSignal(source_type='invoice', mismatch_type='amount_overage', ...))
        
        # Check 2: Late submission
        if invoice.submitted_at > po.expected_delivery_date + timedelta(days=30):
            signals.append(RiskSignal(source_type='invoice', mismatch_type='late_submission', ...))
        
        # Check 3: Payment terms mismatch
        # Compare invoice.payment_terms vs contract clause text for this vendor
        # Fuzzy match or LLM check — cite clause_id
        
        await mark_reconciled(invoice.id, db)
    return signals
```

---

#### July 26 🔥 — CRUNCH DAY: T-120 Finish + T-208 + T-204 + T-305 Start

**T-120 finish (2h):** Wire payment terms mismatch check. Test against seed invoices.

**T-208: Counterfactual Engine (4h)**
`backend/app/engines/counterfactual_engine.py` — pure arithmetic, no LLM:
```python
def find_counterfactual(winner: VendorScore, runner_up: VendorScore) -> CounterfactualResult:
    # For each dimension: compute delta needed to flip ranking
    # Return smallest delta (minimum intervention)
    # E.g.: {"flipping_criterion": "past_performance", "required_delta": 0.3, 
    #         "current_winner_score": 1.4, "required_winner_score": 1.1}
```

**T-204: Cross-Engine Join Verification (4h)**
Write an integration test (pytest) that:
1. Loads seed data
2. Runs ghost PO engine for BuildCorp
3. Asserts: `ghost_po_scores` for BuildCorp has a signal with `source_type='clause'` AND `source_type='invoice'`
4. Asserts: the clause signal traces to a specific `clause_id` in `risk_signals`
5. Asserts: the invoice signal traces to a specific `invoice_id`
6. Runs vendor scoring for BuildCorp (seed data)
7. Asserts: vendor score has `cited_clause_id` for contract_terms dimension
8. Asserts: BuildCorp has lower vendor score than TechVentures (seed data is set up this way)

**T-305: Collusion Engine start (2h of 5h)**
`backend/app/engines/collusion_engine.py` — Louvain community detection:
```python
import networkx as nx
import community as community_louvain

def detect_clusters(bid_records: List[BidRecord]) -> CollusionResult:
    G = nx.Graph()
    # Add edges between vendors with shared signals (same IP, same address, etc.)
    # Edge weight = number of shared signals
    # Run Louvain
    partition = community_louvain.best_partition(G)
    # Return clusters and graph_edges for D3 visualization
```

---

#### July 27 — T-305 Finish + T-308 + T-307

**T-305 finish (3h):** Complete engine, test against T-207 bid data. `POST /collusion/analyze` endpoint.

**T-308: demo_reset.py (4h)**
`scripts/demo_reset.py` — the most important script you write:
```python
def reset_demo():
    # 1. Truncate all tables (in FK order)
    # 2. Re-run seed data (from seed_database.py — reuse Hiruthik's script)
    # 3. Run ghost PO engine for all vendors
    # 4. Run vendor scoring for demo tender
    # 5. Run counterfactual
    # 6. Run collusion detection
    # 7. Pre-cache dashboard briefing
    # 8. Pre-cache negotiation sim output (or scripted version)
    # 9. Validate: all API endpoints return non-empty data
    print("✅ Demo reset complete. All screens should be functional.")
```

Target: runs in <30 seconds.

**T-307: Audit Trail Screen (2h — bare table only)**
This is a frontend ticket redistributed to you. Build the simplest thing that works.
Use React (or ask Preeti for the component pattern). You're building this in `frontend/src/pages/AuditTrail.jsx`:

```jsx
// Bare, functional table. No custom styling beyond Tailwind defaults.
// Stop when it works, NOT when it looks good.
export function AuditTrail() {
  const [logs, setLogs] = useState([]);
  // Fetch from GET /audit/all or GET /audit/{entity_type}/{entity_id}
  // Render a plain <table> with columns: Timestamp | Type | Action | Actor | Detail | Citations
  // Add a <select> filter for entity_type
  // Clicking a row expands full reasoning text
  // TIME BUDGET: 2h MAX. Stop when it's functional.
}
```

---

#### July 28 — Hardening (T-309 + T-313 + T-317)

**T-309: Pre-Cache Demo Outputs (3h)**
After demo_reset.py runs: pre-generate and cache all demo-path outputs:
- Dashboard briefing (text + audio if voice built)
- Negotiation sim detection result (live or scripted T-304b output)
- Contract report for the BuildCorp high-risk contract
Store in `demo_cache` table.

**T-313: LLM Failure Degradation (3h)**
Test each failure scenario:
1. Cut Gemini API connectivity mid-contract-analysis → clauses should be `unscored`, not crash
2. Cut connectivity mid-ghost-PO run → Ghost PO falls back to non-contract signals only
3. Test with 0 invoices → Ghost PO still runs without invoice signals
4. Voice query with no context → returns helpful "I need a contract to analyze" response

**T-317: Failure Injection Testing (3h)**
- LLM timeout (add 30s delay with network proxy or mock)
- DB slow query (pg_sleep simulation)
- Audio playback fail (invalid audio URL)
Verify each: no hard crashes, helpful error messages, demo can continue.

---

#### July 29 — T-316: Timed Demo Rehearsals
Run 3 timed run-throughs of the full 2-min demo storyboard. Log each segment:
1. `demo_reset.py` → dashboard visible (target: 30s setup)
2. Upload BuildCorp contract → risk report (target: 15s)
3. Navigate to Ghost PO watchlist → BuildCorp highlighted (target: 10s)
4. Expand BuildCorp PO → invoice mismatch signal visible (target: 10s)
5. Navigate to Vendor Comparison → BuildCorp low score (target: 10s)
6. Slide counterfactual → ranking flips (target: 10s)
7. Voice demo or scripted neg sim (target: 30s)
8. Collusion graph → two clusters visible (target: 10s)
Total: ~2 min

Fix anything that breaks between runs. Validate on deployed URL (not localhost) for at least 1 run.

---

### Constraints
1. **No schema changes.** You write TO tables, never ALTER or CREATE them. Hiruthik owns all migrations.
2. **Use T-116 seed data until T-113 ships.** Code your engines to query `risk_signals` — the seed data shapes this table identically to what the live pipeline will produce.
3. **T-307 is frontend work — stay within budget.** 2h max, bare table. Preeti will polish it later if time exists.
4. **T-308 is your capstone.** `demo_reset.py` must work before hardening can begin. Protect July 27 afternoon for it.

---
---

## 🎨 PREETI — Frontend Lead (All Screens + Voice UI + Polish)

### Your Identity
You are the **frontend lead** for Meridian. You own every screen, every UI component, and every visual interaction. You build against mock JSON data and integrate real APIs as they become available from Hiruthik and Prashant. You are never blocked — if the backend isn't ready, build with mock data and swap in the real API later.

### Your Tickets (Priority Order)

| Date | Ticket | Hours | Status | Depends on |
|------|--------|-------|--------|------------|
| **July 22** | T-109: React Scaffolding | 4h | todo | Nothing |
| **July 22–23** | T-108: Upload Screen | 5h | todo | T-109 |
| **July 23–24** | T-117: Contract Risk Report | 6h | todo | T-109 |
| **July 24–25** | T-205: Ghost PO Watchlist (with invoice signals) | 6h | todo | T-109 |
| **July 25** | T-206: Vendor Comparison Screen | 5h | todo | T-109 |
| **July 25–26** | T-209: Counterfactual Slider | 5h | todo | T-206 |
| **July 26** | T-304b: Scripted Neg Sim Fallback (always build) | 3h | todo | T-109, T-117 |
| **July 26** | T-213: Voice Mic Component (only if voice alive) | 6h | todo | T-212 |
| **July 27** | T-303: Dashboard | 4h | todo | T-109 |
| **July 27** | T-306: Collusion Graph Integration (2h, already built) | 2h | todo | T-305, T-109 |
| **July 27** | T-304: Neg Sim UI full voice (only if T-301 done) | 6h | todo | T-301, T-213 |
| **July 28** | T-311: Cross-Screen Polish Pass | 5h | todo | T-308 |
| **July 28** | T-312: Voice UX Polish (only if voice built) | 4h | todo | T-213 |

**Total: 58h (all tickets). Actual build assuming voice and T-304 cut-line respected: ~52h.** You stay at default 8–9h pace. No crunch days for you specifically.

---

### Day-by-Day Instructions

#### July 22 — T-109 + T-108 Start: Foundation

**T-109: React Scaffolding (4h)**
```
frontend/
  src/
    pages/
      Dashboard.jsx, Upload.jsx, ContractReport.jsx, GhostPOWatchlist.jsx,
      VendorComparison.jsx, NegotiationSim.jsx, CollusionGraph.jsx, AuditTrail.jsx
    components/
      shared/, voice/, charts/
    api/
      client.js   # axios instance with base URL from .env
      contracts.js, ghostpo.js, vendors.js, voice.js, audit.js
    styles/
      index.css   # design tokens
```

**Design system (set this up today, use it everywhere):**
```css
/* Design tokens — dark enterprise theme, NOT generic blue */
:root {
  --bg-primary: #0A0D14;       /* near-black */
  --bg-surface: #13182A;       /* card/panel */
  --bg-elevated: #1E2640;      /* modals, tooltips */
  --accent-red: #FF4D4D;       /* HIGH risk */
  --accent-amber: #FF9500;     /* MEDIUM risk */
  --accent-green: #00C851;     /* LOW risk */
  --accent-blue: #4D9EFF;      /* interactive elements */
  --text-primary: #F1F5F9;
  --text-secondary: #94A3B8;
  --text-muted: #64748B;
  --border: rgba(255,255,255,0.08);
}
```

All routes render with a placeholder `<p>Coming soon</p>` by EOD July 22. Navigation sidebar must work.

**T-108: Upload Screen start (3h of 5h)**
Build with mock — no backend needed:
- Drag-and-drop zone with file validation (`accept=".pdf"`)
- Staged progress display using a mock timer: "Extracting text... → Segmenting clauses... → Scoring risks... → Generating embeddings..."
- Error state: "Invalid file type. Please upload a PDF."
- Empty state: upload icon + "Drop a contract to get started"

---

#### July 23–24 — T-108 Finish + T-117: Contract Risk Report

**T-108 finish (2h):** Wire to real API when Hiruthik's T-103 (upload endpoint) is done July 23. Replace mock timer with real status polling on `GET /contracts/{id}`.

**T-117: Contract Risk Report (6h, starts July 23)**
Build against this mock response shape:
```json
{
  "contract_id": "uuid",
  "overall_risk_score": 78,
  "top_drivers": [
    {"clause_id": "uuid-1", "category": "liability", "risk_tier": "HIGH", "explanation": "..."},
    {"clause_id": "uuid-2", "category": "payment", "risk_tier": "MEDIUM", "explanation": "..."}
  ],
  "clauses": [
    {"clause_id": "uuid", "clause_number": 4, "text": "...", "risk_tier": "HIGH",
     "category": "liability", "explanation": "...", "confidence": 0.94, "source_page": 3}
  ]
}
```

Layout: two-panel — document viewer (left) + risk panel (right).
- **Left:** Scrollable clause list. Each clause is a card with left border color (red/amber/green/gray). Click to expand full text.
- **Right:** Large risk score gauge (0–100, red/amber/green thresholds). Top 3 drivers. Category breakdown donut chart (Recharts).
- **Skeleton loading:** Show 8 skeleton clause cards while loading.

**The clause citation link (critical for negotiation sim):** Each clause card has a `data-clause-id` attribute. T-304b will deep-link to this. Make sure clicking a clause ID from another screen scrolls to and highlights the correct clause.

---

#### July 24–25 — T-205: Ghost PO Watchlist

Mock response shape:
```json
{
  "watchlist": [
    {
      "po_id": "uuid", "vendor_name": "BuildCorp", "po_value": 450000,
      "risk_score": 87,
      "driving_signals": [
        {"signal_type": "late_delivery_rate", "value": 0.45, "description": "45% late delivery rate"},
        {"signal_type": "contract_risk", "clause_id": "uuid", "category": "payment", "description": "Payment terms uncapped"},
        {"signal_type": "invoice_amount_mismatch", "invoice_id": "uuid", "delta": 54000, "description": "Invoice 18% over PO value"}
      ]
    }
  ]
}
```

**Invoice mismatch signal display (important — this is the new feature):**
When a signal has `signal_type: "invoice_amount_mismatch"` or `"invoice_late_submission"`:
- Show a ⚠️ invoice icon next to the signal
- Show the delta amount in red: "+₹54,000 over PO value"
- Offer an "Invoice →" link that fetches `GET /invoices?po_id={id}` and opens a drawer showing the raw invoice data

---

#### July 25 — T-206 + Start T-209

**T-206: Vendor Comparison (5h)**
Mock:
```json
{
  "ranked_vendors": [
    {"vendor_id": "uuid", "vendor_name": "TechVentures", "overall_score": 82,
     "scores": {"past_performance": 1.8, "price_competitiveness": 1.6, "contract_terms": 2.0,
                "financial_stability": 1.7, "local_preference": 2.0},
     "cited_clause_id": "uuid", "reasoning": "Strong delivery history, no disputes."}
  ]
}
```

Layout: 2–3 vendor cards side by side (responsive). Recharts `RadarChart` for per-criterion scores. "Recommended" badge on top-ranked vendor. Click vendor card to expand full reasoning text.

---

#### July 25–26 — T-209: Counterfactual Slider (5h)

Below the vendor comparison cards, add the counterfactual section:
- One slider per scoring dimension (5 sliders)
- Sliders adjust client-side scores → re-rank vendors instantly (no API call needed — purely arithmetic)
- When ranking flips: vendors animate re-ordering (CSS `transition: order 300ms`)
- Below sliders: auto-updating text: "If TechVentures' past performance score drops by 0.3, BuildCorp would win."
- "Reset" button restores original scores

---

#### July 26 — T-304b (Always Build) + T-213 (If Voice Alive)

**T-304b: Scripted Negotiation Sim Fallback (3h) — ALWAYS BUILD, NO VOICE NEEDED**
This is your safety net. Build it today, regardless of voice status.

In `frontend/src/pages/NegotiationSim.jsx`:
```jsx
// Scripted fallback mode (always available)
const SCRIPTED_TRANSCRIPT = [
  { speaker: "Vendor (BuildCorp)", text: "Just to confirm our arrangement — delivery within 30 days of PO issuance, correct?" },
  { speaker: "Vendor", text: "And payment terms are flexible, we can do net 60 from delivery." },
];
const CONTRADICTION_DELAY_MS = 6000; // 6 seconds after transcript renders
const CITED_CLAUSE = { clause_id: "uuid-4-2", text: "15 calendar days", page: 7 };

// Render word-by-word transcript
// After CONTRADICTION_DELAY_MS, slide in alert card:
// ┌─────────────────────────────────────────────────────┐
// │ ⚠️  CONTRADICTION DETECTED                           │
// │ Vendor said: "30 days"                              │
// │ Contract states: "15 calendar days" — Clause 4.2   │
// │                                    [View Clause →]  │
// └─────────────────────────────────────────────────────┘
// [View Clause →] deep-links to ContractReport, scrolling to clause 4.2
```

Hard-code the specific clause reference using the contract from Antareep's T-106 planted risks. The alert card uses `--accent-red` and slides in from the right with CSS animation.

**T-213: Voice Mic Component (6h) — ONLY if T-212 is done by EOD July 25 cut-line**
4 states:
- **Idle:** Circular button with subtle breathing animation (`@keyframes pulse`)
- **Listening:** Animated waveform bars
- **Processing:** Three pulsing dots
- **Speaking:** Waveform bars synced to audio playback amplitude

```jsx
// Place as persistent bottom-right floating button
// On tap: start recording (MediaRecorder API) → send to POST /voice/query
// Stream partial transcript to UI as audio is recorded
// On response: play audio, highlight cited clauses in current screen's content
// On tap during speech: stop audio immediately
```

---

#### July 27 — T-303 + T-306 + T-304 (conditional)

**T-303: Dashboard (4h)**
Top section: 3 summary cards
- "Contracts pending review" (count, click → Upload)
- "POs flagged for review" (count, click → Watchlist)
- "Vendor decisions pending" (count, click → Vendor Comparison)

Middle section: If voice built → auto-playing briefing with waveform + captions. If voice cut → text briefing card pulled from `/dashboard`.

Bottom section: Recent activity feed (last 5 audit log entries, link to full audit trail).

**T-306: Collusion Graph Integration (2h)**
The D3 force-directed graph and Leaflet map are already built in the prototype. This ticket is wiring only:
1. Replace hardcoded bid data with real data from `POST /collusion/analyze`
2. Map API response `{clusters[], graph_edges[]}` to the D3 graph's expected node/edge format
3. Ensure clicking a node opens the edge detail side panel

**T-304: Negotiation Sim UI Full Voice (6h) — ONLY if T-301 (backend) is done by EOD July 26**
If T-301 is done:
- Phone-call-style interface layout (waveform + transcript side by side)
- Live transcript streams word-by-word via WebSocket or polling
- Contradiction alert card same as T-304b but wired to real API response
- TTS audio plays automatically after detection

If T-301 is NOT done: skip T-304, spend time polishing T-303 and T-304b instead.

---

#### July 28 — Polish (T-311 + T-312)

**T-311: Cross-Screen Polish Pass (5h)**
For every screen, verify:
- [ ] No bare spinner (`<div class="spinner"/>`) — replaced with named stages ("Analyzing contract risks...")
- [ ] Low-confidence outputs show confidence indicator (e.g., "73% confident" badge in gray)
- [ ] Error states have retry buttons and helpful messages (not "Error 500")
- [ ] Empty states have CTAs (not blank white screens)
- [ ] Consistent color usage: HIGH=`--accent-red`, MEDIUM=`--accent-amber`, LOW=`--accent-green`
- [ ] Responsive at 1280px and 1440px (primary demo viewport)

**T-312: Voice UX Polish (4h) — ONLY if voice was built**
- Waveform animation quality
- Streaming captions word-by-word timing
- Citation highlight syncs with speech (highlight clause while it's being spoken about)
- Interrupt handling: tap → audio stops within 200ms

If voice was cut: spend this time on additional T-311 polish or help Prashant with T-317 testing.

---

### How to Build Against Mock Data
Every API file in `src/api/` should follow this pattern:
```javascript
// src/api/contracts.js
const USE_MOCK = process.env.REACT_APP_USE_MOCK === 'true';

export async function getContractReport(contractId) {
  if (USE_MOCK) return MOCK_CONTRACT_REPORT;
  return await apiClient.get(`/contracts/${contractId}`);
}

const MOCK_CONTRACT_REPORT = { /* paste mock JSON from design spec */ };
```

Set `REACT_APP_USE_MOCK=true` in your `.env.local`. Switch to `false` when Hiruthik's backend is ready for that screen.

---

### Constraints
1. **You are never blocked.** Build every screen with mock data first. Swap in real API when it's ready. Never wait for backend.
2. **T-304b is mandatory.** Build it on July 26 regardless of voice status. It is the demo safety net.
3. **T-213 and T-304 are conditional.** Check with Antareep at EOD July 25 before starting T-213. If voice cut-line was triggered, skip both.
4. **T-307 is Prashant's.** You do not need to build the audit trail — Prashant owns it (bare table version). You may polish it on July 28 T-311 pass if time allows.
5. **Clause citation links must work.** T-117 clause cards need `data-clause-id` attributes and scroll-to logic. T-304b deep-links to these. Get this right in T-117.

---

## 📋 SHARED TEAM RULES

### Git Workflow
- Feature branches per person: `feature/antareep/prompts`, `feature/hiruthik/schema`, etc.
- PR into `main` — minimum 1 approver (preferably Hiruthik for any backend changes)
- **Do NOT commit directly to main**
- **Hiruthik reviews all PRs that touch `backend/app/models/` or `backend/alembic/`**
- Commit early and often — don't hold large uncommitted changes overnight

### Communication
- **Daily standup:** 5 min, async-OK, format: "Done yesterday / Doing today / Blocked on"
- **EOD status:** Post to team channel: "✅ T-XXX done" or "⚠️ T-XXX in progress, N hours left"
- **Cut-line check (EOD July 25):** Antareep posts voice status explicitly. Team decides to proceed or cut in <5 min.

### API Contract: Backend→Frontend
When Hiruthik or Prashant ships a new endpoint, immediately:
1. Update `docs/06_api_specification.md` with the actual response shape
2. Create/update the mock JSON in `frontend/src/api/`
3. Post to team: "T-XXX endpoint live: `GET /ghostpo/watchlist` — sample response in mock"

### Demo Environment
- Backend runs on Railway (Hiruthik deploys July 28)
- Frontend on Vercel or Netlify (Preeti deploys July 28)
- All team members have login to both deployment environments
- `demo_reset.py` runs cleanly on Railway-hosted DB before any rehearsal

---

*Generated: July 22, 2026 • Meridian v2 Plan — Approved by Hiruthik (Schema Gatekeeper)*
