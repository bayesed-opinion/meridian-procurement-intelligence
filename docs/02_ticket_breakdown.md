# Meridian — Execution Plan (Part 2/3)
## Ticket Breakdown by Phase
## ⚡ REVISED: Real Timeline (July 22–30, 2026)

> **Format:** Each ticket includes `assigned_to` (exactly one name), `tier` (0/1/2/3), and `status` (todo/in_progress/blocked/done).
> A ticket is **actionable** when: `status == todo` AND all `depends_on` tickets have `status == done`.
> Schema gatekeeper: Hiruthik is the ONLY person who may create/modify Alembic migrations or SQLAlchemy models.

---

## FOUNDATION PHASE — July 22–23 (formerly Phase 1a)

### T-101: Postgres Schema + pgvector Setup
- **assigned_to:** Hiruthik
- **Description:** Create all tables (users, projects, contracts, clauses, purchase_orders, invoices, vendors, vendor_history, risk_signals, ghost_po_scores, vendor_scores, counterfactuals, collusion_signals, voice_sessions, audit_logs, demo_cache). Enable pgvector extension. Set up all foreign keys and indexes. This ticket includes the schema changes from T-118 (invoice extension columns) since Hiruthik runs all migrations.
- **AC:** All tables exist. pgvector enabled. Test embedding insert+query works. Migrations runnable from scratch. `invoices` table includes reconciliation columns (`vendor_id`, `po_value`, `payment_terms`, `mismatch_type`, `mismatch_delta`, `reconciled`, `reconciled_at`). `risk_signals` includes `invoice_id` nullable FK. `risk_source_type` enum includes `'invoice'` value.
- **Hours:** 4
- **Priority:** P0
- **Tier:** 0
- **Status:** done
- **depends_on:** []
- **schema_change:** true
- **Labels:** `backend`, `data`
- **Note:** Built by Prashant on 2026-07-26 as a stand-in while Hiruthik is unavailable, on branch `prashant/t101-schema-standin` (not merged to `dev` directly) so Hiruthik can review/reconcile on return. See `docs/T101_HANDOFF.md` (gitignored, shared out-of-band) for full build notes.

### T-118: Invoice Schema Extension
- **assigned_to:** Hiruthik
- **Description:** FOLDED INTO T-101. Hiruthik adds invoice reconciliation columns and `invoice_id` FK to `risk_signals` as part of the initial schema migration. Listed separately for dependency tracking in assignments.yaml only.
- **AC:** `invoices` table has: `vendor_id FK`, `po_value DECIMAL`, `payment_terms VARCHAR`, `line_item_summary VARCHAR`, `due_date TIMESTAMP`, `mismatch_type VARCHAR`, `mismatch_delta DECIMAL`, `reconciled BOOLEAN DEFAULT false`, `reconciled_at TIMESTAMP`. `risk_signals` has `invoice_id UUID REFERENCES invoices(id)`. `risk_source_type` enum includes `'invoice'`. Indexes: `idx_invoices_po_id`, `idx_invoices_vendor_id`, `idx_invoices_reconciled`, `idx_risk_signals_invoice`.
- **Hours:** 2
- **Priority:** P0
- **Tier:** 1
- **Status:** done
- **depends_on:** [T-101]
- **schema_change:** true
- **Labels:** `backend`, `data`
- **Note:** Folded into the same T-101 stand-in commit (2026-07-26) -- see T-101's note above.

### T-122: GCP Project + API Credentials Setup
- **assigned_to:** Hiruthik
- **Description:** Set up Google Cloud project, enable APIs (Speech-to-Text, Text-to-Speech, Gemini). Create service account with correct IAM roles. Generate and distribute credentials to all team members. Document environment variable setup in `.env.example`. This is a Day 1 deliverable — it unblocks Antareep's STT/TTS integration on Day 4.
- **AC:** `GOOGLE_APPLICATION_CREDENTIALS` set for all four team members. `GEMINI_API_KEY` working. `gcloud` auth verified. STT and TTS APIs enabled. `.env.example` updated with all required variables.
- **Hours:** 2
- **Priority:** P0
- **Tier:** 0
- **Status:** done
- **depends_on:** []
- **schema_change:** false
- **Labels:** `backend`
- **Note:** Completed by Hiruthik before he became unavailable; service account JSON key distributed to the team (dropped in repo root as `gcp_service_account.json`, gitignored — never commit it). Doc was stale (still showed `todo`); updated 2026-07-26 after confirming with Prashant. Unblocks T-210/T-211 (voice STT/TTS) on paper, though note the voice cut-line (EOD 2026-07-25) has already passed — confirm with the team whether voice work is still in scope before starting those.

### T-102: FastAPI Project Scaffolding
- **assigned_to:** Hiruthik
- **Description:** Set up the FastAPI monolith per the repo structure (api/, engines/, voice/, models/, workers/, prompts/). SQLAlchemy model definitions, CORS config, health endpoint, structured logging.
- **AC:** `uvicorn` starts, `/health` returns 200, SQLAlchemy connects to Postgres, folder structure matches repo spec.
- **Hours:** 3
- **Priority:** P0
- **Tier:** 0
- **Status:** done
- **depends_on:** [T-101]
- **schema_change:** false
- **Labels:** `backend`
- **Note:** Built by Prashant on 2026-07-26 as a stand-in while Hiruthik is unavailable, same branch as T-101 (`prashant/t101-schema-standin`). Folder structure + SQLAlchemy models were already satisfied by T-101; added `/health` (real DB ping, 503 on failure), CORS middleware (`CORS_ORIGINS` env var, defaults to frontend's Vite port), and structured `key=value` logging (`app/logging_config.py`) covering app + uvicorn logs. Verified live: 200/503 health responses, CORS preflight allow/deny, and startup/request log format.

### T-103: Document Upload Endpoint
- **assigned_to:** Hiruthik
- **Description:** Implement `POST /contracts/upload`. Accept file upload, validate PDF, store raw file, create `contracts` row with `status: processing`.
- **AC:** Upload PDF → contract row created with status `processing`, file stored, contract_id returned. Invalid file type returns 400.
- **Hours:** 3
- **Priority:** P0
- **Tier:** 0
- **Status:** done
- **depends_on:** [T-102]
- **schema_change:** false
- **Labels:** `backend`
- **Note:** Built by Prashant on 2026-07-26 as a stand-in while Hiruthik is unavailable, same branch as T-101/T-102 (`prashant/t101-schema-standin`). Validates via extension + `%PDF-` magic bytes (not just Content-Type header), stores under `{contract_id}.pdf` (not the client filename, to avoid path traversal/overwrite), and resolves/creates a demo `projects` row (`app/constants.py`, mirrors `data/synthetic/common.py`'s `DEMO_PROJECT_ID`) since there's no auth/project UI or seed data (T-116) yet. Verified live via real `curl` multipart uploads against a running `uvicorn` process, cross-checked against the DB row and the file on disk directly, both the 201 and 400 paths. Added `python-multipart` to `requirements.txt` (required by FastAPI for file uploads, wasn't there before).

### T-104: Text Extraction Pipeline
- **assigned_to:** Hiruthik
- **Description:** Build extraction worker: PyMuPDF for native text, Tesseract OCR fallback for scanned PDFs. Triggered after upload. Stores raw text.
- **AC:** Native-text PDF → text extracted in <2s. Scanned PDF → OCR fallback fires. Empty/corrupt PDF → error status set.
- **Hours:** 5
- **Priority:** P0
- **Tier:** 0
- **Status:** done
- **depends_on:** [T-103]
- **schema_change:** false
- **Labels:** `backend`, `ai`
- **Note:** Built by Prashant on 2026-07-28 as a stand-in while Hiruthik is unavailable, following the literal dependency graph (T-104 depends only on T-103, unlike T-116 which was a parallel Day-1 track). `app/utils/pdf_extractor.py`: PyMuPDF native extraction tried first per page; a page falls back to per-page Tesseract OCR only if native text is under `MIN_NATIVE_CHARS_PER_PAGE` — decision is per-page, not per-document, since real contracts mix typed pages with scanned signature pages. Page boundaries preserved via `\f` (form-feed) markers joining per-page text, so T-105 can recover `clause.page` later via `text.split("\f")` without a separate per-page table. `app/workers/contract_pipeline.py`: `run_extraction()` runs as a FastAPI `BackgroundTasks` job (not synchronous in the request) — wired into `POST /contracts/upload` in `app/api/contracts.py`. Verified live against a running `uvicorn` process, not just unit-tested: native PDF → `status=extracting` + correct `\f`-joined text in <2s; scanned (image-only) PDF → OCR fired, correct text recovered; PDF with valid `%PDF-` header but corrupt body (passes T-103's shallow magic-byte check, fails T-104's real parse) → `status=error`, `raw_text_ref=None`, not a silent hang. `embedding_vector`/next-stage wiring intentionally out of scope (T-105/T-114's job).

### T-116: Hardcoded Seed Script (Day 1 Contingency)
- **assigned_to:** Hiruthik
- **Description:** **Day 1 deliverable.** Create a seed script that inserts 3–4 pre-segmented, pre-scored contracts directly into `clauses`, `risk_signals`, `contracts` tables. Bypasses the live pipeline entirely. This is what unblocks Prashant (Ghost PO engine) and Antareep (prompt validation) from Day 3 onward. Becomes the foundation of `demo_reset.py`. Idempotent (re-runnable via UPSERT).
- **AC:** Running `python scripts/seed_database.py` populates known-good dataset. All downstream engines can query against this data. `risk_signals` rows exist for seeded clauses. Idempotent.
- **Hours:** 3
- **Priority:** P0
- **Tier:** 0
- **Status:** done
- **depends_on:** [T-101]
- **schema_change:** false
- **Labels:** `data`, `backend`
- **Note:** Built by Prashant on 2026-07-28 as a stand-in while Hiruthik is unavailable (see CLAUDE.md). Also folds in T-121 (invoice seed data). 4 hand-authored contracts (BuildCorp/SteelPro/ConMat/QuickBuild) matching docs/11_datasets.md section 1 exactly — 22 clauses, 8 clause-sourced `risk_signals`, scores 72/28/12/35 all landing on target. `vendors`/`vendor_history`/`purchase_orders` (T-107) and `invoices` (T-119) loaded from `data/generated/*.json`. Verified for real: full run from a truncated DB, run twice back-to-back with identical row counts (idempotency), and a live join query proving `risk_signals → clauses → contracts` resolves end-to-end. `embedding_vector` intentionally left NULL (no Gemini API call in this bypass path). Found and worked around a schema gap: `purchase_orders`/`invoices` have no `po_number`/`invoice_number` column even though the generator JSON carries one — flagged for Hiruthik, not fixed (model changes are his only).

### T-106: Sample Contract Creation
- **assigned_to:** Antareep
- **Description:** Create 3–4 sample contracts with planted risks (vague delivery terms, uncapped liability, missing termination clauses, aggressive payment terms). Document which clauses contain which planted risks. Antareep owns this because he writes the classification prompts and understands what risk patterns to plant.
- **AC:** 3+ contracts exist as PDFs in `data/sample_contracts/`. At least one has risks in each of the 6 categories. A manifest file in `data/ground_truth/` documents planted risks per contract.
- **Hours:** 4
- **Priority:** P0
- **Tier:** 0
- **Status:** todo
- **depends_on:** []
- **schema_change:** false
- **Labels:** `data`

### T-107: Synthetic Ghost PO Dataset Generator
- **assigned_to:** Prashant
- **Description:** Build a script that generates realistic PO + vendor history data. Include vendors with late-delivery patterns, price volatility, dispute history. Output populates `purchase_orders`, `vendors`, `vendor_history` tables. Prashant owns this because he builds the Ghost PO engine that consumes it.
- **AC:** Script generates 20+ POs across 5+ vendors. At least 3 vendors have anomalous histories. Data insertable via `python data/synthetic/generate_pos.py`.
- **Hours:** 4
- **Priority:** P0
- **Tier:** 0
- **Status:** done
- **depends_on:** []
- **schema_change:** false
- **Labels:** `data`

### T-119: Invoice Synthetic Dataset
- **assigned_to:** Prashant
- **Description:** Extend `generate_all.py` to produce 15–20 invoices linked to POs. Include: 3 invoices with amount overage >15% (BuildCorp), 2 invoices with late submission >30 days (SteelPro), rest clean and matched. Invoices must include `payment_terms` field for terms-mismatch detection.
- **AC:** `data/generated/invoices.json` exists with 15–20 invoices. 3 BuildCorp invoices have `amount` > `po_value` by >15%. 2 SteelPro invoices have `submitted_at` > 30 days after `expected_delivery_date`. All invoices have `payment_terms` field.
- **Hours:** 3
- **Priority:** P0
- **Tier:** 0
- **Status:** done
- **depends_on:** [T-107]
- **schema_change:** false
- **Labels:** `data`

### T-121: Invoice Seed Data for Demo
- **assigned_to:** Hiruthik
- **Description:** Add pre-reconciled invoice data to the seed script (T-116). Invoices in seed data should already have `reconciled=true` and `mismatch_type` set, with corresponding `risk_signals` rows of `source_type='invoice'`. This ensures Ghost PO engine sees invoice signals even before the live reconciliation engine is built.
- **AC:** Running seed script inserts invoices with reconciliation data. At least 3 invoice-sourced risk_signals exist in seeded data. Ghost PO engine (when querying by vendor_id) sees these signals.
- **Hours:** 2
- **Priority:** P0
- **Tier:** 0
- **Status:** done
- **depends_on:** [T-116, T-118]
- **schema_change:** false
- **Labels:** `data`, `backend`
- **Note:** Folded into T-116's build (2026-07-28, Prashant), same script. 5 of 15 seeded invoices pre-reconciled: 3 BuildCorp overage (INV-214/218/221, 22%/18%/31%) and 2 SteelPro late (INV-189/195, 38/45 days) — matching `mismatch_type`, `mismatch_delta`, `reconciled=true`, plus a `source_type='invoice'` risk_signal each. AC exceeded (5 signals vs. required 3).

### T-109: Frontend — React Project Scaffolding
- **assigned_to:** Preeti
- **Description:** Initialize React + Tailwind CSS project. Set up routing (Dashboard, Upload, Contract Report, Watchlist, Vendor Comparison, Negotiation Sim, Collusion Graph, Audit Trail). API client library. Auth placeholder (hardcoded demo user session — no auth screen to save time).
- **AC:** All routes render placeholder pages. API client can hit backend health endpoint. Tailwind configured. Design tokens (color system, typography) established.
- **Hours:** 4
- **Priority:** P0
- **Tier:** 0
- **Status:** todo
- **depends_on:** []
- **schema_change:** false
- **Labels:** `frontend`
- **Note (2026-08-01 status audit):** Left as `todo` deliberately, not confirmed `done` — but flagging that a substantial, real `frontend/src/` tree already exists (routing shell, API client, Tailwind config, 8 full page components including Dashboard/ContractUpload/ContractReport/GhostPOWatchlist/VendorComparison/NegotiationSim/CollusionGraph/AuditTrail — i.e. plausibly also covering T-108, T-117, T-205, T-206, T-303, T-304, T-306, T-307's UI scope). It landed in commit `1cd0365` ("first commit", 2026-07-26, author `23f2003521`) as one bulk commit with no per-ticket messages, so there's no way to attribute it to a specific ticket or confirm it against any AC from this audit alone. Whoever owns these tickets should check `frontend/src/pages/` before starting from scratch — it may already be most of the way there (frontend/src/api/mocks.ts suggests it may currently be wired to mock data rather than the real backend, which itself is only partially built — see T-111/T-201/T-208 etc. still `todo`).

### T-108: Frontend — Upload Screen
- **assigned_to:** Preeti
- **Description:** Drag-and-drop upload UI with file type validation. Staged progress display ("Extracting → Segmenting → Scoring → Embedding"). Error state with retry. Empty state with CTA.
- **AC:** File upload works against real API. Staged progress shows correct stages. Error on invalid file type. Styled per enterprise design language.
- **Hours:** 5
- **Priority:** P0
- **Tier:** 0
- **Status:** todo
- **depends_on:** [T-109]
- **schema_change:** false
- **Labels:** `frontend`
- **Note (2026-08-01 status audit):** Left as `todo` — see T-109's note above; `frontend/src/pages/ContractUpload.tsx` (206 lines) already exists and plausibly covers this, unverified against AC.

**Foundation Phase Subtotal: ~44h**

---

## PIPELINE PHASE — July 23–25 (formerly Phase 1b)

### T-110: Risk Classification Prompts + Few-Shot Examples
- **assigned_to:** Antareep
- **Description:** Write prompt templates for all 6 risk categories (liability, termination, payment, force majeure, delivery, IP/confidentiality). 3–4 worked examples per category. Include confidence self-reporting. Test directly against Gemini API without needing the pipeline to be running.
- **AC:** Prompts produce consistent classifications across 3 runs on same clause. All 6 categories covered. Low-confidence outputs flagged. Prompt files stored in `backend/app/prompts/clause_risk.py`.
- **Hours:** 6
- **Priority:** P0
- **Tier:** 0
- **Status:** done
- **depends_on:** [T-106]
- **schema_change:** false
- **Labels:** `ai`
- **Note:** Found already implemented (`backend/app/prompts/clause_risk.py`, 461 lines, commit `397a92c` "T-110: Risk Classification Prompt", 2026-07-23) during a 2026-08-01 status audit — status field had never been updated after merge. Not independently re-verified against the AC (consistency across 3 runs, all 6 categories) by this audit; flagging for whoever owns T-111 to confirm before relying on it.

### T-105: Clause Segmentation
- **assigned_to:** Hiruthik
- **Description:** Build clause segmenter: regex + heuristic rule-based splitter on numbered section headers, then LLM re-segment ambiguous passages. Stores clauses to `clauses` table with `source_page`, `clause_number`.
- **AC:** Sample contracts produce correct clause boundaries (no mid-clause splits). Clause count matches manually verified count. Source page stored.
- **Hours:** 5
- **Priority:** P0
- **Tier:** 0
- **Status:** done
- **depends_on:** [T-104]
- **schema_change:** false
- **Labels:** `backend`, `ai`
- **Note:** Found already implemented (`backend/app/utils/clause_segmenter.py`, 209 lines, commit `a9a8c8e` "feat(T-105): clause segmentation (Hiruthik ticket takeover)", 2026-07-28) during a 2026-08-01 status audit — status field had never been updated after merge. Not independently re-verified against the AC (correct boundaries, matching manual clause count) by this audit.

### T-111: Per-Clause LLM Risk Scoring Engine
- **assigned_to:** Hiruthik
- **Description:** Implement `risk_engine.py`. For each clause: call Gemini 2.5 Flash using Antareep's prompts (T-110) → parse structured output → write `risk_tier`, `explanation`, `confidence`, `category` to `clauses`. 8s timeout + 1 retry. Unscored fallback on failure. Hiruthik owns the orchestration and DB-write logic; the prompt content itself comes from T-110 (Antareep).
- **AC:** Scored clauses have all fields populated. Failed/timed-out clauses marked `unscored`. No silent drops. `{clause_id, risk_tier, explanation, category, source_page, confidence}` in output.
- **Hours:** 6
- **Priority:** P0
- **Tier:** 0
- **Status:** done
- **depends_on:** [T-105, T-110]
- **schema_change:** false
- **Labels:** `backend`, `ai`
- **Note:** Built by Prashant on 2026-08-01 as a strict-next-in-dependency-graph pickup (both T-105 and T-110 were found done-but-unmarked in the same day's status audit) — not a stand-in in the T-116 sense, just picking up the next unblocked node regardless of the `assigned_to` field, per Vishal's explicit instruction. Split `app/engines/risk_engine.py` (pure: build T-110's prompt, call Gemini with `response_schema`-constrained structured output, run `validate_response()`, return a `ClauseRiskResult` or raise) from `app/workers/contract_pipeline.py`'s new `run_risk_scoring()` (orchestration: DB session, `contract.status = scoring`, per-clause try/except writing real fields on success or `RiskTier.unscored` on `LLMCallFailed`/`InvalidClauseRiskOutput`, sequential not concurrent for reliability, one clause's failure never aborts the rest of the contract). Chained from `run_segmentation()`, same auto-chain convention as T-104/T-105; status intentionally left at `scoring`, not advanced to `scored`, since T-112's rollup (which owns that transition) isn't built yet.

  Verified for real, not assumed: (1) `score_clause()` called directly against live Gemini on hand-picked clauses — correct buyer-perspective framing (a token liability cap flagged high risk *for the buyer*, not the vendor), classification identical across 3 repeated runs on the same clause (T-110's own AC), a low-risk clause correctly not over-flagged; (2) a forced failure (nonexistent model name) confirmed `score_clause()` raises `LLMCallFailed` after exhausting the retry budget rather than crashing or guessing; (3) full pipeline run against a real, previously-untouched T-106 sample contract (`ConcreteWorks_Framework_Agreement_2026.pdf`) via the actual `run_extraction → run_segmentation → run_risk_scoring` chain (not the HTTP layer — see below), then cross-checked directly against Postgres, independent of the script's own printed summary: 19 clauses, 17 scored with every field populated (`explanation` + `llm_model_version` non-null on all 17), 2 genuinely hit the real 8s timeout (`asyncio.TimeoutError`, not simulated) and were correctly marked `unscored` with `category`/`confidence` left `NULL` rather than guessed — 0 clauses left in a NULL/unscored-but-not-marked limbo state. `contract.overall_risk_score` correctly untouched (T-112's job).

  **Environment notes for whoever picks up T-112 next:** local Postgres.app (`var-14`) had to be started manually and its `alembic_version` was stamped to `a030083805ca` (`alembic stamp head --purge`) — the stamped revision in the DB didn't match the single migration file in the repo, almost certainly from a squashed/rebased migration during the multi-branch merge; the actual table schema already matched the current models exactly, so this was a bookkeeping fix, not a real schema change. Did **not** start the full FastAPI server for verification — `uvicorn` currently fails at startup because T-210's `preload_model()` imports `torch`, which isn't installed in `.venv` (`requirements.txt`/`.venv` drift for faster-whisper's dependency, unrelated to T-111) — worked around it by calling `contract_pipeline.run_extraction()` directly instead of through `POST /contracts/upload`, since T-103 (the HTTP layer) was already verified independently. Whoever owns voice work next should fix the `.venv`/`requirements.txt` gap before assuming the server boots cleanly. Also fixed a small shared-infra bug while here: `llm_client.call_with_retry`'s error message went blank on `asyncio.TimeoutError` (empty `str()`) — now prefixes the exception type name, which also silently improves T-203's `vendor_engine.py` logging since it shares the same helper.

### T-112: Deterministic Rollup Scoring
- **assigned_to:** Hiruthik
- **Description:** Implement weighted-sum rollup: High=3, Med=1, Low=0, weighted by category importance. Compute `overall_risk_score` (0–100) and `top_3_drivers` for each contract.
- **AC:** Same contract always produces same overall score. Score written to `contracts.overall_risk_score`. Top 3 drivers correctly identify highest-impact clauses.
- **Hours:** 2
- **Priority:** P0
- **Tier:** 0
- **Status:** done
- **depends_on:** [T-111]
- **schema_change:** false
- **Labels:** `backend`
- **Note:** Built by Prashant on 2026-08-02, second ticket in the explicit T-112→T-115 sequence Vishal asked to work through regardless of `assigned_to`, same pattern as the T-111 pickup. Added to the existing `app/engines/risk_engine.py` rather than a new `rollup.py` (Vishal's explicit call, resolving a real docs conflict — `docs/12_repo_structure.md` says `risk_engine.py` covers "classification + rollup," `docs/08_agent_instructions.md`'s pseudocode names a separate file): `WEIGHTS`/`TIER_POINTS` constants, `compute_overall_score(clauses)`, `get_top_drivers(clauses, n=3)` — all pure functions, no DB/FastAPI import, same split as T-111's `score_clause`. Orchestration: new `run_rollup_scoring()` in `contract_pipeline.py`, chained after `run_risk_scoring`, writes `contract.overall_risk_score` + `contract.top_drivers`, and is the *first* stage in the chain to advance `contract.status` past its own name (sets the terminal `scored`, since nothing comes after rollup until T-115's real async orchestration exists).

  **Formula, and the calibration bug it fixes:** `score = (Σ tier_points_i × weight_i) / (Σ 3 × weight_i) × 100`, summed only over clauses with a real tier — `unscored` clauses are excluded from **both** numerator and denominator, not just the numerator. This matters concretely: leaving an unscored clause's weight in the denominator makes an LLM *timeout* silently behave like a confirmed "this clause is low-risk" verdict, diluting the score downward for a reason unrelated to actual risk — directly against CLAUDE.md's "never silently default to Low risk" rule. Hand-verified with numbers: 2 clauses, one high-liability (weight 1.5) and one unscored-payment (weight 1.2) — excluding unscored from the denominator scores 100 (correct, reflects only the one real verdict); including it scores 55.6 (wrong, a timeout dragged a would-be-100 down to amber). `WEIGHTS = {liability:1.5, termination:1.3, payment:1.2, delivery:1.1, force_majeure:1.0, ip_confidentiality:0.9}` — a deliberate product/legal judgment call, not derived from data, matching T-110's exact six canonical categories (`clause_risk.py`'s `CATEGORIES`) 1:1.

  **Verified for real, not assumed:** (1) all 5 of `docs/13_testing_strategy.md`'s `TestRollupScoring` cases written and passing (`backend/tests/test_risk_engine.py`) — all-high lands 70–100, all-low lands ≤20, deterministic across 10 repeated calls, top-driver correctly identifies the highest-weighted clause, unscored-exclusion produces an identical score to the unscored clause simply not existing; (2) ran `run_rollup_scoring()` live against the real `ConcreteWorks_Framework_Agreement_2026.pdf` contract sitting in local Postgres at `status=scoring` from T-111's own verification (19 clauses, 2 genuinely unscored from a real timeout) — hand-computed the expected score first (≈7.3, one high payment clause + one medium force_majeure clause, everything else low), then ran the real code and got an exact match: `overall_risk_score=7.3`, `top_drivers` correctly led with the high payment clause, `status` correctly advanced to `scored`.

  **Real bug found during verification, not in this code:** ran `compute_overall_score` against BuildCorp's actual seed-database clauses (`scripts/seed_database.py`) to sanity-check the earlier calibration claim on real data, and it raised `KeyError: 'payment_terms'`. BuildCorp/etc.'s seed clauses use `payment_terms`/`delivery_obligations` as category strings, but T-110's canonical six categories (which `WEIGHTS` matches exactly) are `payment`/`delivery` — no underscore variants exist anywhere in the real pipeline, and Gemini is structurally incapable of emitting them (`RESPONSE_SCHEMA` enum-constrains `category`). So this can never happen on real LLM-scored contracts, only on the stale hardcoded seed data (whose `overall_risk_score` values are hardcoded anyway, never routed through T-112). This is the same `scripts/seed_database.py` content-drift issue flagged during T-112 planning, now confirmed concretely: `clause_risk.py`'s own docstring claims *"these match scripts/seed_database.py"* — that claim is currently false. Flagged for the team per Vishal's explicit call, not fixed here (seed content is a team/content decision, not a T-112 code bug).

### T-113: risk_signals Population
- **assigned_to:** Hiruthik
- **Description:** After clause scoring, write `risk_signals` rows for high/medium-risk clauses. Set `source_type='clause'`, link `clause_id`, `contract_id`, `vendor_id`. This is the cross-cutting join table that feeds Ghost PO and Vendor engines.
- **AC:** Every high/medium clause generates a `risk_signals` row. `vendor_id` correctly set from `contracts.vendor_id`. Queryable by `vendor_id` for downstream engines.
- **Hours:** 3
- **Priority:** P0
- **Tier:** 0
- **Status:** done
- **depends_on:** [T-111]
- **schema_change:** false
- **Labels:** `backend`
- **Note:** Built by Prashant on 2026-08-02, third ticket in the explicit T-112→T-115 sequence Vishal is working through for project understanding, regardless of `assigned_to`. Design decision made interactively: signals are written **inline**, inside `run_risk_scoring`'s existing per-clause loop (right after `clause.category`/`risk_tier`/etc. are set on success) — not as a separate chained stage like T-112's rollup. Reasoning worked through with Vishal: a signal is a complete, correct fact the moment one clause finishes scoring, so there's no reason to wait for the rest of the contract or do a second DB pass over the same clauses (unlike rollup, which is a genuine aggregate over the *whole* contract's clause set and is incomplete/misleading if computed before every clause's fate is known — confirmed via a live example, not just assertion).

  Split matches T-111/T-112's pure-logic/orchestration convention: `build_risk_signal_fields(category, risk_tier, explanation)` added to `risk_engine.py` (pure, no DB) returns `None` for `low`/`unscored` (a signal is "something to react to," not a full audit trail — that already lives on `clauses.risk_tier`; `unscored` especially must never produce a signal, since that would silently assert risk evidence that doesn't exist), else `{signal_type: f"{category}_risk", severity, description}`. `contract_pipeline.py`'s `run_risk_scoring` does the actual `RiskSignal(...)` + `db.add()`, using `contract.vendor_id` (already in scope, no extra query). Matched the exact shape `scripts/seed_database.py` already uses for its own clause-sourced signals (`backend/scripts/seed_database.py:411-439`) rather than inventing a new convention, so pipeline-written and seed-written signals are structurally identical.

  **Verified for real:** (1) 4 new pure-function tests in `backend/tests/test_risk_engine.py` (high/medium produce correct fields, low/unscored produce `None`) — 9/9 total tests in the file pass; (2) live re-ran `run_risk_scoring` against the real `ConcreteWorks_Framework_Agreement_2026.pdf` contract in local Postgres — first attempt failed with `DefaultCredentialsError` (this session's shell had no GCP credentials at all; correctly proved the `unscored`→no-signal path for real, since every clause failed and zero signals were written), second attempt succeeded after pointing `GOOGLE_APPLICATION_CREDENTIALS` at the repo's `gcp_service_account.json` (confirmed gitignored before using it) — 18/19 clauses scored, 1 genuine timeout; exactly 2 clauses landed `medium`/`high`, exactly 2 `risk_signals` rows were written, and two explicit cross-check queries both returned zero rows (no medium/high clause missing a signal, no low/unscored clause with a spurious one). `vendor_id` came back `NULL` on both signal rows — traced to the root cause (this ad-hoc test contract itself has `vendor_id=NULL`, an artifact of how the T-111 verification script created it, not a T-113 bug) rather than assumed correct or silently ignored.

  **Result:** T-113 `done`. Next in the explicit sequence: T-114 (Clause Embedding Generation + pgvector Storage, `depends_on` not yet checked).

### T-114: Clause Embedding Generation + pgvector Storage
- **assigned_to:** Hiruthik
- **Description:** Embed each clause using `text-embedding-004` at ingestion time. Store in `clauses.embedding_vector` via pgvector (VECTOR(768)). Build similarity search utility function for use by voice pipeline and negotiation sim.
- **AC:** All clauses have embeddings stored. Similarity search for "delivery within 30 days" returns correct delivery clause. No live re-embedding needed downstream.
- **Hours:** 4
- **Priority:** P0
- **Tier:** 1
- **Status:** done
- **depends_on:** [T-111]
- **schema_change:** false
- **Labels:** `backend`, `ai`
- **Note:** Built by Prashant on 2026-08-02, fourth ticket in the explicit T-112→T-115 sequence. **Real `depends_on` finding, flagged not fixed:** worked out interactively with Vishal that this ticket does *not* actually depend on T-111 at all — embedding only ever touches `clause.text_content`, which exists the moment T-105 (segmentation) finishes; T-111 succeeding, failing, or not existing changes nothing about it. The two run in the same loop purely for efficiency (no second DB pass over the same clauses), not because of a real data dependency — `depends_on: [T-105]` would be the accurate graph edge. Same class of drift as the T-120 `depends_on` fix earlier, left for a team pass rather than unilaterally rewritten here since it's a structural claim about the whole pipeline.

  Built `embed_text(text, task_type)` and `search_similar_clauses(db, query, contract_id, limit=5)` in `app/utils/embedding_client.py` (was a 0-line stub) — `embed_text` reuses T-111's `call_with_retry` (same 8s/1-retry reliability contract, never fabricates a vector on failure), `search_similar_clauses` embeds the query with `task_type="RETRIEVAL_QUERY"` (distinct from storage's `"RETRIEVAL_DOCUMENT"` — text-embedding-004 optimizes differently per side of a search) and orders by pgvector cosine distance, explicitly filtering out clauses with `embedding_vector IS NULL` (a clause whose embedding failed at ingestion must be invisible to search, not sorted arbitrarily against a null vector). Wired into `contract_pipeline.py`'s existing per-clause loop, **outside** the try/except around classification — deliberate design point confirmed with Vishal: unlike T-113's signals (gated on risk_tier), embedding must run unconditionally, since a clause's searchability has nothing to do with whether its risk classification succeeded.

  **Verified for real:** all 19 clauses in the live `ConcreteWorks_Framework_Agreement_2026.pdf` contract got embeddings, *including* the one that came back `unscored` from classification — direct proof the two are independent. Similarity search verification went through two rounds, not stopping at the first result: (1) the ticket's literal AC example ("delivery within 30 days") returned a payment clause first, which looked wrong — rather than assuming a bug, checked what this contract's actual `delivery`-category clauses say (none resemble "30-day delivery" at all, a dataset-content fact, not a code fact); (2) ran a self-similarity sanity check (a clause's own verbatim text correctly retrieved itself as `#1`, proving the pgvector distance direction and embedding representation are fundamentally correct), then three fair paraphrase-level queries against real clause content that *should* semantically match ("liquidated damages for late completion" / "penalty for missing milestone dates" → correctly top-ranked the "Programme" delivery clause both times; "insurance coverage requirements" → correctly top-ranked the "Insurance" liability clause) — genuine semantic retrieval confirmed, not just literal keyword or exact-text overlap.

  **Result:** T-114 `done`. Next in the explicit sequence: T-115 (Contract Analysis Async Pipeline) — the ticket that finally replaces the auto-chain convention (`run_extraction` calling `run_segmentation` calling ... calling `run_rollup_scoring`) with a real orchestration trigger.

### T-115: Contract Analysis Async Pipeline
- **assigned_to:** Hiruthik
- **Description:** Wire up `POST /contracts/analyze`: triggers extraction → segmentation → risk scoring → embedding in sequence as a background job. Contract status progresses through stages. `GET /contracts/{id}` returns full report.
- **AC:** Upload → analyze → poll status → completed report with `overall_score`, `clauses[]`, `top_drivers[]`. Status updates visible during processing.
- **Hours:** 4
- **Priority:** P0
- **Tier:** 1
- **Status:** done
- **depends_on:** [T-112, T-113, T-114]
- **schema_change:** false
- **Labels:** `backend`
- **Note:** Built by Prashant on 2026-08-02, fifth and last ticket in the explicit T-112→T-115 sequence. **Real conflict found and resolved with Vishal before writing anything:** this ticket's own description names `POST /contracts/analyze`, but the canonical `docs/06_api_specification.md` has no such endpoint — only `POST /contracts/upload`, whose response already says *"Analysis pipeline started."* Confirmed `POST /contracts/upload` (T-103/T-104) already triggers the full `run_extraction → run_segmentation → run_risk_scoring → run_rollup_scoring` auto-chain end to end. Decision: skip building a redundant `/analyze` endpoint, follow the canonical spec doc over the possibly-stale ticket wording — the actual gap was visibility (`GET /contracts/{id}`, `GET /contracts/{id}/status`), not triggering.

  **A design point worth keeping on record:** the reason live progress-polling is even possible is that `run_risk_scoring` already commits after every single clause (a T-111-era decision made for resilience, not for this) — that per-clause commit is the only reason partial pipeline state is visible to a concurrent `GET .../status` call at all. T-115 didn't need to change that; it only needed to read state that already existed.

  **A real, unfixable-without-schema-change gap, flagged not worked around:** `Clause` has no "attempted" marker separate from outcome — a clause not yet reached and a clause that was reached but failed classification look identical (`category=None`). `scored_clauses` in the status response therefore counts only `category IS NOT NULL` (successes), which undercounts in-flight failures rather than ever overclaiming progress — a deliberate, documented approximation, not an oversight.

  Built `GET /contracts/{contract_id}/status` and `GET /contracts/{contract_id}` in `app/api/contracts.py` (previously only had `/upload`), plus `ContractStatusResponse`/`ContractReportResponse`/`ClauseReport`/`TopDriver` schemas in `app/schemas/contracts.py`. `GET /contracts/{id}` handles a third, undocumented case beyond the spec's `200`/`202`: `status=error` returns `200` with `status:"error"` in the body rather than `202` (which would falsely claim a permanently-failed contract just needs more time). `scored_at` is always `None` — no such column exists on `Contract` (only `uploaded_at`); flagged for Hiruthik, not a schema change I can make.

  **Verified for real, through the actual HTTP layer for the first time in this whole sequence** (T-111–T-114 all had to bypass `uvicorn`/`TestClient`'s lifespan due to T-210's missing `torch` dependency; discovered `TestClient`/`httpx.ASGITransport` don't trigger `lifespan` unless used as a context manager, so real endpoint tests are possible without touching that unrelated gap): (1) `202` verified against real fixture contracts already sitting mid-pipeline from earlier T-104 verification; (2) the undocumented `error` case verified against a real fixture; (3) `404` verified; (4) a genuine fresh `POST /contracts/upload` → poll → `GET` full-cycle round trip against a real, previously-unseen sample PDF — 22 real clauses, 22 real classification calls, 22 real embedding calls, 0 failures, correct final report with 3 legitimate top drivers (uncapped liability, asymmetric termination, unsecured 40% advance).

  **A second real, demo-breaking bug found during this verification, fixed (not just flagged) with Vishal's explicit go-ahead:** `GET /contracts/{id}` 500'd on all 4 of the seeded demo contracts (BuildCorp/SteelPro/ConMat/QuickBuild) — their hand-authored `top_drivers` (from the original T-116 build) used a completely different, non-canonical shape (`{section, category, risk_tier}`, no `clause_id`/`summary`) than what `TopDriver` and `get_top_drivers()` actually require. This is distinct from the earlier `payment_terms`/`delivery_obligations` category-string finding (T-112) — that one only broke internal rollup computation nothing currently calls against seed data; this one broke a real, judge-facing API response outright. Also found `scripts/seed_database.py`'s contract inserts use `ON CONFLICT (id) DO NOTHING`, not `DO UPDATE` — so fixing the script alone would not have fixed the already-seeded rows. Fixed both: corrected the shape in `scripts/seed_database.py` (which itself already has correct category names — the payment_terms/delivery_obligations issue lives only in the older dataset still sitting in local Postgres, a separate, already-flagged, deliberately-deferred drift question) using that file's own existing clause IDs, and issued a targeted `UPDATE` against the 4 live Postgres rows using their real existing clause data, ranked the same way `get_top_drivers()` would rank them. Verified live: all 4 contracts now return `200` with correctly-shaped `top_drivers` (3/1/0/2 drivers respectively — ConMat legitimately has none, all its clauses are low-risk).

  **Result:** T-115 `done`. This closes the explicit T-112→T-115 sequence Vishal asked to work through. Next actionable-by-graph tickets are outside this sequence — T-120 (Invoice Reconciliation, Prashant's own) remains the standing higher-leverage pick, still unresolved with Vishal as of this note.

### T-214: Audit Log Write Path
- **assigned_to:** Hiruthik
- **Description:** Redistributed from Preeti. Ensure every engine (risk, Ghost PO, vendor, voice) writes to `audit_logs` with correct `entity_type`, `entity_id`, `action`, `actor`, `reasoning`, `citations`. Implement centralized `audit_logger.py` utility.
- **AC:** After running each engine, `audit_logs` contains entries with full citation chains. No engine silently skips audit logging. `audit_logger.py` in `backend/app/utils/` is the single write path.
- **Hours:** 3
- **Priority:** P1
- **Tier:** 1
- **Status:** todo
- **depends_on:** [T-102]
- **schema_change:** false
- **Labels:** `backend`

### T-117: Frontend — Contract Risk Report
- **assigned_to:** Preeti
- **Description:** Left panel: document viewer with clause highlights color-coded by risk tier. Right panel: overall score (large), top 3 drivers, full clause list (expandable). Skeleton loading per clause.
- **AC:** Report renders with real API data. Clauses color-coded by risk tier (High: red, Medium: amber, Low: green). Expanding a clause shows source text + explanation. Skeleton rows during loading.
- **Hours:** 6
- **Priority:** P0
- **Tier:** 0
- **Status:** todo
- **depends_on:** [T-109]
- **schema_change:** false
- **Labels:** `frontend`

**Pipeline Phase Subtotal: ~34h**

---

## ENGINES PHASE — July 24–26 (formerly Phase 2a)

### T-120: Invoice Reconciliation Engine
- **assigned_to:** Prashant
- **Description:** Implement `backend/app/engines/invoice_reconciler.py`. For each unreconciled invoice linked to a PO: (1) compare `invoice.amount` vs `PO.value` — flag overage/underage >5%; (2) check `invoice.submitted_at` vs `PO.expected_delivery_date` — flag if >30 days late; (3) compare `invoice.payment_terms` vs contract payment clause text — flag mismatch, citing the `clause_id`. Write `risk_signals` with `source_type='invoice'`. Mark invoice as `reconciled=true`.
- **AC:** Engine processes 15 invoices and creates signals for the 3 BuildCorp overages and 2 SteelPro late submissions. Each signal has `source_type='invoice'`, `invoice_id` set, `po_id` set, `vendor_id` set. At least one terms-mismatch signal cites a `clause_id`. Audit log entry written.
- **Hours:** 5
- **Priority:** P0
- **Tier:** 1
- **Status:** todo
- **depends_on:** [T-116, T-118, T-119]
- **schema_change:** false
- **Labels:** `backend`
- **Note:** `depends_on` changed 2026-07-28 from `[T-113, T-118, T-119]` to `[T-116, T-118, T-119]` — the line 788 changelog note ("Ghost PO engine (T-201) and Vendor engine (T-203) now depend on T-116 ... rather than T-113 ... decoupled for parallel development") was never actually reflected in T-120's or T-201's `depends_on` fields, so T-120 stayed transitively blocked on the full live pipeline (T-104→T-105→T-111→T-113) despite the stated intent. Now that T-116 seed data includes contracts/clauses (needed for check #3, the payment-terms-mismatch citation) as well as invoices, T-113 is no longer a hard blocker — this ticket is actionable now. `depends_on` for **T-201** should get the same fix (currently `[T-116, T-120]`, already correct once this change lands).

### T-201: Ghost PO Engine (with invoice mismatch boost)
- **assigned_to:** Prashant
- **Description:** Implement `ghostpo_engine.py`. Rule-weighted scoring with 6 components: `late_delivery_rate × 0.30`, `dispute_count × 0.15`, `price_volatility × 0.15`, `order_size_deviation × 0.10`, `contract_risk_boost (from risk_signals WHERE source_type='clause') × 0.20`, `invoice_mismatch_boost (from risk_signals WHERE source_type='invoice') × 0.10`. Write to `ghost_po_scores`. Call `reconcile_invoices()` before scoring so invoice signals are fresh. Use T-116 seed data for development until live pipeline is available.
- **AC:** Engine produces ranked PO list. At least 1 PO's signals include a `contract_risk` component citing a specific `clause_id`. At least 1 PO's signals include an `invoice_mismatch` component. Scores are deterministic. Invoice signals appear in `driving_signals` JSON.
- **Hours:** 8
- **Priority:** P0
- **Tier:** 0
- **Status:** todo
- **depends_on:** [T-116, T-120]
- **schema_change:** false
- **Labels:** `backend`

### T-202: Ghost PO API Endpoints + Invoice Endpoint
- **assigned_to:** Prashant
- **Description:** `POST /ghostpo/analyze` (recompute watchlist), `GET /ghostpo/watchlist` (fetch cached). Also implement `GET /invoices?po_id={uuid}` (returns invoices for a PO with reconciliation status, used by watchlist signal expansion).
- **AC:** Endpoints return correct data. Watchlist ordered by risk. Each signal has `description`, `source`, `signal_type`. Invoice endpoint returns mismatch detail for a given PO.
- **Hours:** 3
- **Priority:** P0
- **Tier:** 0
- **Status:** todo
- **depends_on:** [T-201]
- **schema_change:** false
- **Labels:** `backend`

### T-203: Vendor Scoring Engine (LLM per-criterion grading)
- **assigned_to:** Antareep
- **Description:** Implement per-criterion LLM grading in `vendor_engine.py`. Per-criterion Gemini grading (0–2 scale, few-shot prompted per prompt library §2). Write to `vendor_scores` with `cited_clause_id` where applicable. Use T-116 seed data for development.
- **AC:** `POST /vendors/compare` with `{tender_id, vendor_ids[]}` returns ranked vendors with per-criterion scores. `cited_clause_id` populated for `contract_terms` criterion. Reasoning field filled. `vendor_scores` written to DB.
- **Hours:** 6
- **Priority:** P0
- **Tier:** 0
- **Status:** done
- **depends_on:** [T-116, T-110]
- **schema_change:** false
- **Labels:** `backend`, `ai`
- **Note:** Found already implemented (`backend/app/engines/vendor_engine.py`, 225 lines + `backend/app/prompts/vendor_scoring.py`, 227 lines, commit `6bc2ba5` "T-203: vendor scoring engine with per-criterion LLM grading", 2026-07-25) during a 2026-08-01 status audit — status field had never been updated after merge. Not independently re-verified against the AC by this audit; T-204/T-208 (which depend on this) should confirm `POST /vendors/compare` actually behaves per spec before building on it.

### T-204: Cross-Engine Join Verification
- **assigned_to:** Prashant
- **Description:** Write an integration test that explicitly verifies the join chain: a flagged clause → `risk_signals` → boosts a PO's `ghost_po_scores` → affects a vendor's `vendor_scores`. Also verify invoice signals flow into ghost_po_scores correctly.
- **AC:** Integration test passes end-to-end. One contract's flagged clause is traceable through PO score to vendor score. Invoice mismatch signal is traceable from `invoices` → `risk_signals` → `ghost_po_scores.driving_signals`. All citation chain foreign keys are non-null.
- **Hours:** 4
- **Priority:** P0
- **Tier:** 1
- **Status:** todo
- **depends_on:** [T-201, T-203, T-120]
- **schema_change:** false
- **Labels:** `backend`, `ai`

### T-207: Synthetic Collusion Bid Dataset
- **assigned_to:** Prashant
- **Description:** Generate synthetic bid data: 15–20 vendors, 2 clear clusters, shared signals (IP subnet, bank account prefix, registration address, timing patterns, price patterns).
- **AC:** Dataset has 2 visually distinguishable clusters. Cluster A: 3 vendors, shared IP + address + timing. Cluster B: 4 vendors, shared bank + price rotation. Data insertable via script.
- **Hours:** 3
- **Priority:** P2
- **Tier:** 2
- **Status:** done
- **depends_on:** []
- **schema_change:** false
- **Labels:** `data`

### T-208: Counterfactual Engine (arithmetic, no LLM)
- **assigned_to:** Prashant
- **Description:** Implement `counterfactual_engine.py`. Given vendor scores, solve for minimum delta to any criterion that flips ranking. Purely arithmetic — no LLM. Write to `counterfactuals` table.
- **AC:** `GET /vendors/counterfactual` returns `{winning_vendor, runner_up, flipping_criterion, required_delta}`. Same inputs always produce same output. Result is mathematically correct (verifiable by hand).
- **Hours:** 4
- **Priority:** P0
- **Tier:** 0
- **Status:** todo
- **depends_on:** [T-203]
- **schema_change:** false
- **Labels:** `backend`

### T-205: Frontend — Ghost PO Watchlist (with invoice signals)
- **assigned_to:** Preeti
- **Description:** Sortable/filterable table. Risk score as horizontal bar. Expandable rows showing driving signals with citation links back to contract clauses AND invoice mismatch detail (show invoice amount vs PO value when signal type is `invoice_amount_mismatch` or `invoice_late_submission`).
- **AC:** Table renders with real data. Sorting by risk works. Expanding a row shows signals. Clause citation link navigates to contract report. Invoice mismatch signals show delta amount and mismatch type.
- **Hours:** 6
- **Priority:** P0
- **Tier:** 0
- **Status:** todo
- **depends_on:** [T-109]
- **schema_change:** false
- **Labels:** `frontend`

### T-206: Frontend — Vendor Comparison Screen
- **assigned_to:** Preeti
- **Description:** Side-by-side vendor cards, radar chart (Recharts), overall ranking. Build the layout; slider/counterfactual panel is separate (T-209).
- **AC:** 2–3 vendors render side-by-side with scores. Radar chart displays per-criterion scores. Ranking is visually clear. Responsive layout.
- **Hours:** 5
- **Priority:** P0
- **Tier:** 0
- **Status:** todo
- **depends_on:** [T-109]
- **schema_change:** false
- **Labels:** `frontend`

**Engines Phase Subtotal: ~44h**

---

## VOICE + COUNTERFACTUAL PHASE — July 25–27 (formerly Phase 2b)

> [!IMPORTANT]
> **Voice cut-line is BINDING and PRE-DECIDED.** If STT+TTS are not producing correct transcripts by **EOD July 25**, T-210, T-211, T-212, T-213, T-301, T-302 (audio version), T-304 are cut immediately. T-304b (scripted fallback) is NEVER cut.

### T-210: Voice Pipeline — STT Integration
- **assigned_to:** Antareep
- **Description:** Integrate Google Cloud Speech-to-Text. Accept audio from frontend mic, return transcript. Handle partial results for streaming display. `GOOGLE_APPLICATION_CREDENTIALS` from T-122.
- **AC:** Spoken query transcribed with >90% accuracy on clear audio. Partial results stream to frontend. Timeout handling for silence.
- **Hours:** 5
- **Priority:** P1
- **Tier:** 2
- **Status:** done
- **depends_on:** [T-122]
- **schema_change:** false
- **Labels:** `voice`, `backend`
- **Note:** Found already implemented (`backend/app/voice/stt.py`, 237 lines, commit `489e3ed` "T-210: STT via faster-whisper, not Google Cloud STT", 2026-07-25) during a 2026-08-01 status audit — status field had never been updated after merge. Correctly built against faster-Whisper per CLAUDE.md's stack decision, **not** this ticket's stale description text (still says Google Cloud STT — the description predates the stack correction, only the note trail did). AC (>90% accuracy, streaming partials, silence timeout) not independently re-verified by this audit. Also note: today (2026-08-01) is past the binding voice cut-line (EOD 2026-07-25) — confirm with the team whether voice is still in scope before building T-212/T-213/T-301 on top of this.

### T-211: Voice Pipeline — TTS Integration
- **assigned_to:** Antareep
- **Description:** Integrate Google Cloud TTS. Accept response text, return audio. Support pre-caching of known responses.
- **AC:** Text → natural-sounding audio in <2s. Pre-cached audio serves instantly. Audio playable in browser.
- **Hours:** 4
- **Priority:** P1
- **Tier:** 2
- **Status:** done
- **depends_on:** [T-122]
- **schema_change:** false
- **Labels:** `voice`, `backend`
- **Note:** Found already implemented (`backend/app/voice/tts.py`, 88 lines, commit `cc4d02b` "T-211: TTS via Google Cloud", 2026-07-25) during a 2026-08-01 status audit — status field had never been updated after merge. **⚠️ Conflict, not just stale docs:** CLAUDE.md explicitly corrected the TTS stack decision away from Google Cloud TTS to Piper/Kokoro (with AI4Bharat Indic TTS for Indian languages) — this commit's own message says "via Google Cloud," meaning it may have been built against the pre-correction plan. Needs a real check before demo day: either the implementation actually uses Piper/Kokoro and the commit message is just misleading, or it genuinely uses Google Cloud TTS and needs to be redone or the stack decision needs to be revisited with the team. AC (audio in <2s, pre-cache serving, browser playback) not independently re-verified by this audit either way.

### T-212: Voice Pipeline — Intent Router
- **assigned_to:** Antareep
- **Description:** Implement `/voice/query` endpoint. Lightweight LLM intent classification into fixed set (summarize, find-risk, compare-vendors, explain-clause, what-needs-attention). Route to existing engine read paths. Return `{transcript, intent, response_text, audio_url, citations[]}`.
- **AC:** "Any risky clauses?" with contract context → returns correct clauses. "What needs attention?" with dashboard context → returns Ghost PO data. All 5 intents route correctly. Write to `voice_sessions` + `audit_logs`.
- **Hours:** 6
- **Priority:** P1
- **Tier:** 2
- **Status:** todo
- **depends_on:** [T-210, T-211, T-113, T-114]
- **schema_change:** false
- **Labels:** `voice`, `backend`, `ai`

### T-209: Interactive Counterfactual Slider
- **assigned_to:** Preeti
- **Description:** Frontend slider component for vendor comparison screen. Adjusting a criterion triggers instant recompute (<300ms, client-side preferred). Re-order animation on ranking flip.
- **AC:** Slider drag → ranking recomputes → vendors re-order with animation. Latency <300ms. Counterfactual text updates.
- **Hours:** 5
- **Priority:** P0
- **Tier:** 0
- **Status:** todo
- **depends_on:** [T-206]
- **schema_change:** false
- **Labels:** `frontend`

### T-213: Frontend — Voice Mic Component
- **assigned_to:** Preeti
- **Description:** Persistent mic button: idle (subtle pulse), listening (waveform), processing (thinking dots), speaking (output waveform). Live transcription display. Interrupt on tap. **Tier 2 — only build if T-212 is done by EOD July 25 cut-line.**
- **AC:** All 4 states render correctly. Mic captures audio and sends to `/voice/query`. Transcript streams in real-time. Tap during speech stops playback.
- **Hours:** 6
- **Priority:** P1
- **Tier:** 2
- **Status:** todo
- **depends_on:** [T-212]
- **schema_change:** false
- **Labels:** `frontend`, `voice`

**Voice+Counterfactual Phase Subtotal: ~26h**

---

## DEMO ASSEMBLY PHASE — July 26–27 (formerly Phase 3a)

### T-301: Negotiation Simulator Pipeline (Live Voice Version)
- **assigned_to:** Antareep
- **Description:** Full pipeline: scripted vendor audio → STT → LLM statement extraction → embedding similarity search against `clauses` → LLM contradiction check → alert. `POST /negotiation-sim/run` endpoint. **Tier 2 — only build if voice cut-line NOT triggered on July 25.** If voice is cut, build T-304b instead.
- **AC:** Scripted audio "we agreed to 30 days" → contradiction detected against "15 days" clause → alert with clause citation. <4s latency. Pre-cacheable output.
- **Hours:** 8
- **Priority:** P1
- **Tier:** 2
- **Status:** todo
- **depends_on:** [T-212, T-114]
- **schema_change:** false
- **Labels:** `backend`, `ai`, `voice`

### T-304b: Negotiation Sim — Scripted Fallback (NO-VOICE, always build)
- **assigned_to:** Preeti
- **Description:** **Always build this, regardless of voice cut-line.** A frontend-only scripted demo: a canned vendor transcript renders word-by-word on a fixed timer (no STT). After transcript completes, a "Contradiction Detected" alert card slides in automatically, citing the same `clause_id` from the contract risk report (T-117). Uses existing clause citation logic — no new backend needed. This is the demo beat even if live voice pipeline doesn't land in time.
- **AC:** Clicking "Start Simulation" renders the scripted transcript word-by-word. After N seconds, the contradiction alert card appears with the correct clause citation (e.g. Clause 4.2 / "15 calendar days"). Alert card links to the clause in the contract report. Works entirely client-side — no STT/TTS dependency.
- **Hours:** 3
- **Priority:** P1
- **Tier:** 2
- **Status:** todo
- **depends_on:** [T-109, T-117]
- **schema_change:** false
- **Labels:** `frontend`

### T-304: Negotiation Sim UI (Full Voice Version)
- **assigned_to:** Preeti
- **Description:** Call-style interface with waveform while audio plays, live transcript streaming, contradiction alert card (red accent) with clause citation. TTS explanation plays. **Tier 2 — only build if T-301 backend is done by EOD July 26 AND Preeti has capacity.**
- **AC:** Play scripted call → transcript streams → contradiction alert slides in with correct clause → TTS speaks the flag. Visually polished.
- **Hours:** 6
- **Priority:** P1
- **Tier:** 2
- **Status:** todo
- **depends_on:** [T-301, T-213]
- **schema_change:** false
- **Labels:** `frontend`, `voice`

### T-302: Dashboard Briefing Generation + Caching
- **assigned_to:** Antareep
- **Description:** Template-constrained LLM text from `ghost_po_scores` (top N by risk). TTS synthesis. Cache both text and audio. `GET /dashboard` returns aggregated cards + cached briefing. If voice cut-line was triggered, deliver text-only briefing (no TTS audio — dashboard shows text cards without auto-playing audio).
- **AC:** Dashboard endpoint returns `{cards, briefing_text, briefing_audio_url}` in <300ms (cached). Briefing cites specific POs and risk scores. If voice cut: text-only version still ships.
- **Hours:** 5
- **Priority:** P0
- **Tier:** 1
- **Status:** todo
- **depends_on:** [T-201, T-208]
- **schema_change:** false
- **Labels:** `backend`, `ai`, `voice`

### T-303: Frontend — Dashboard
- **assigned_to:** Preeti
- **Description:** Summary cards (contracts pending, PO watchlist count, vendor decisions pending). Auto-playing voice briefing with waveform + transcript captions (if voice built). If voice cut: text briefing card only. 3-tier color system. Empty state. Persistent voice mic (if voice built).
- **AC:** Dashboard loads with real data. Cards show correct counts. Enterprise design language. If voice alive: briefing auto-plays (mutable). If voice cut: text-only cards display correctly.
- **Hours:** 4
- **Priority:** P0
- **Tier:** 0
- **Status:** todo
- **depends_on:** [T-109]
- **schema_change:** false
- **Labels:** `frontend`

### T-305: Collusion Detection Engine
- **assigned_to:** Prashant
- **Description:** Rule-weighted signal scoring (IP, bank, address, timing, price patterns) on synthetic bid dataset (T-207). Louvain community detection. `POST /collusion/analyze` endpoint.
- **AC:** Returns `{clusters[], graph_edges[]}` with 2 distinct clusters. Each edge has signal type and strength. Deterministic. 1–3s latency.
- **Hours:** 5
- **Priority:** P2
- **Tier:** 2
- **Status:** done
- **depends_on:** [T-207]
- **schema_change:** false
- **Labels:** `backend`, `data`

### T-306: Frontend — Collusion Graph (D3 + Leaflet — integration only)
- **assigned_to:** Preeti
- **Description:** **Already built and demo-ready in existing prototype.** This ticket is integration/API-wiring only (2h). Wire the existing D3 force-directed graph + Leaflet map with Chennai-region vendor registration data to the real `POST /collusion/analyze` endpoint. Do not rebuild the graph.
- **AC:** Graph renders with real cluster data from API. Nodes clickable. Edge side panel shows signal details. Leaflet map shows vendor registration locations. Integration works end-to-end.
- **Hours:** 2
- **Priority:** P2
- **Tier:** 2
- **Status:** todo
- **depends_on:** [T-305, T-109]
- **schema_change:** false
- **Labels:** `frontend`

### T-307: Frontend — Audit Trail Screen (bare table, no polish)
- **assigned_to:** Prashant
- **Description:** Redistributed from Preeti. **Build as a bare, functional table only — no visual polish, no custom styling.** Columns: timestamp, entity_type, action, actor, detail/reasoning (truncated), citation count. Sortable by timestamp. Uses `GET /audit/{entity_type}/{entity_id}`. **Backend person building this: do not invest time in styling — a plain HTML table styled with Tailwind default classes is acceptable. Stop when functional, not when polished. Time budget: max 2h.**
- **AC:** Table shows all AI actions with correct fields. Filtering by entity_type works via query param. Expanding a row shows full reasoning text. Renders with real data from `audit_logs`.
- **Hours:** 2
- **Priority:** P1
- **Tier:** 1
- **Status:** todo
- **depends_on:** [T-214]
- **schema_change:** false
- **Labels:** `frontend`, `backend`

### T-308: demo_reset.py
- **assigned_to:** Prashant
- **Description:** Script that repopulates all known-good demo state: contracts, clauses, risk_signals (clause and invoice sourced), POs, vendors, vendor_history, invoices (reconciled), ghost_po_scores, vendor_scores, counterfactuals, pre-cached briefing audio, negotiation sim cache. Idempotent.
- **AC:** Fresh database + `python scripts/demo_reset.py` → full demo walkable in <30s reset time. All screens render correctly after reset. Invoice-sourced signals appear in Ghost PO watchlist.
- **Hours:** 4
- **Priority:** P0
- **Tier:** 0
- **Status:** todo
- **depends_on:** [T-201, T-203, T-208, T-204]
- **schema_change:** false
- **Labels:** `backend`, `data`, `demo`

### T-310: Voice — Ghost PO Briefing + Vendor Voice Q&A
- **assigned_to:** Antareep
- **Description:** Voice queries specific to Ghost PO context ("which POs are risky?") and vendor context ("why did vendor B lose?"). Route through existing `/voice/query` with appropriate context_type. **Tier 3 — only if voice is alive and T-212 is done.**
- **AC:** Voice queries in PO and vendor contexts return correct, cited responses. Audio plays + relevant UI highlights.
- **Hours:** 4
- **Priority:** P1
- **Tier:** 3
- **Status:** todo
- **depends_on:** [T-212]
- **schema_change:** false
- **Labels:** `voice`, `backend`

**Demo Assembly Phase Subtotal: ~43h**

---

## HARDENING PHASE — July 28 (formerly Phase 3b)

### T-309: Pre-Cache Demo Outputs
- **assigned_to:** Prashant
- **Description:** Generate and cache: dashboard briefing text + audio (if voice built), negotiation sim transcript + detection result (or scripted version), all demo-path contract reports. Store in `demo_cache` table.
- **AC:** All demo-scripted paths serve from cache. Dashboard briefing audio (or text) plays instantly. Negotiation sim (live or scripted) appears in <1s.
- **Hours:** 3
- **Priority:** P0
- **Tier:** 2
- **Status:** todo
- **depends_on:** [T-308]
- **schema_change:** false
- **Labels:** `backend`, `demo`

### T-311: Cross-Screen Polish Pass
- **assigned_to:** Preeti
- **Description:** Ensure every screen has: named progress states (no bare spinners), confidence indicators on low-confidence outputs, error states with retry, empty states with CTAs. Consistent 3-tier color system.
- **AC:** Visual audit checklist passes for all screens. No bare spinners. No silent failures. Confidence indicators visible where applicable.
- **Hours:** 5
- **Priority:** P0
- **Tier:** 1
- **Status:** todo
- **depends_on:** [T-308]
- **schema_change:** false
- **Labels:** `frontend`, `demo`

### T-312: Voice UX Polish (only if voice built)
- **assigned_to:** Preeti
- **Description:** Waveform animation quality, streaming captions sync, interrupt handling robustness, citation highlight sync. **Only build if voice track was NOT cut.** If voice was cut, spend T-312 time on additional polish for T-311.
- **AC:** Voice interactions feel polished. Citations highlight in sync with speech. Interrupt is instant. Captions word-by-word.
- **Hours:** 4
- **Priority:** P0
- **Tier:** 2
- **Status:** todo
- **depends_on:** [T-213]
- **schema_change:** false
- **Labels:** `frontend`, `voice`, `demo`

### T-313: LLM Failure Graceful Degradation
- **assigned_to:** Prashant
- **Description:** Test and verify all LLM timeout/failure paths. Unscored clauses visible. Ghost PO degrades to non-contract signals only. Voice query returns "I couldn't process that" with retry.
- **AC:** Kill LLM connectivity → every screen still loads without crash. Unscored items visually distinguished. Error messages are helpful.
- **Hours:** 3
- **Priority:** P0
- **Tier:** 1
- **Status:** todo
- **depends_on:** [T-308]
- **schema_change:** false
- **Labels:** `backend`, `demo`

### T-314: Deployment + Environment Validation
- **assigned_to:** Hiruthik
- **Description:** Deploy to Railway/Render/Fly.io. Single container (Docker). Validate all endpoints, voice pipeline (if built), and demo flow on deployed environment.
- **AC:** Full demo runnable on deployed URL. Latency within targets. No localhost-only dependencies.
- **Hours:** 4
- **Priority:** P0
- **Tier:** 1
- **Status:** todo
- **depends_on:** [T-308]
- **schema_change:** false
- **Labels:** `backend`, `demo`

### T-315: Offline Fallback — faster-whisper (Tier 3)
- **assigned_to:** Antareep
- **Description:** Integrate faster-whisper as STT fallback for venue WiFi failure. Toggle-able via config. **Tier 3 — only if voice was built AND time remains on July 28.**
- **AC:** Voice queries work with faster-whisper when Google STT is unreachable.
- **Hours:** 3
- **Priority:** P1
- **Tier:** 3
- **Status:** todo
- **depends_on:** [T-210]
- **schema_change:** false
- **Labels:** `voice`, `demo`

### T-317: Failure Injection Testing
- **assigned_to:** Prashant
- **Description:** Test: LLM timeout mid-demo, network drop during voice query, database slow query, audio playback failure. Verify graceful handling for each.
- **AC:** Each failure scenario handled gracefully. No hard crashes. Fallback paths work. Recovery is quick.
- **Hours:** 3
- **Priority:** P0
- **Tier:** 1
- **Status:** todo
- **depends_on:** [T-308]
- **schema_change:** false
- **Labels:** `demo`, `backend`

**Hardening Phase Subtotal: ~25h**

---

## REHEARSAL PHASE — July 29

### T-316: Timed Demo Rehearsals
- **assigned_to:** Prashant
- **Description:** 3+ timed run-throughs of the full 2-minute demo storyboard. Log timing per segment. Fix anything that breaks.
- **AC:** 3 consecutive runs complete without failures. Total time 2 min ±10s. Each segment within budget. Transitions smooth.
- **Hours:** 4
- **Priority:** P0
- **Tier:** 0
- **Status:** todo
- **depends_on:** [T-314]
- **schema_change:** false
- **Labels:** `demo`

**Rehearsal Phase Subtotal: 4h**

---

## TOTAL HOURS SUMMARY

| Phase | Hours |
|-------|-------|
| Foundation (July 22–23) | 44h |
| Pipeline (July 23–25) | 34h |
| Engines (July 24–26) | 44h |
| Voice + Counterfactual (July 25–27) | 26h |
| Demo Assembly (July 26–27) | 43h |
| Hardening (July 28) | 25h |
| Rehearsal (July 29) | 4h |
| **TOTAL** | **220h** |

### Per-Person Hours (Post-Redistribution)

| Person | Tickets | Total Hours |
|--------|---------|------------|
| **Hiruthik** | T-101, T-118, T-122, T-102, T-103, T-104, T-105, T-116, T-121, T-111, T-112, T-113, T-114, T-115, T-214, T-314 | **52h** |
| **Antareep** | T-106, T-110, T-203, T-210, T-211, T-212, T-301, T-302, T-310, T-315 | **47h** |
| **Prashant** | T-107, T-119, T-120, T-201, T-202, T-204, T-207, T-208, T-305, T-308, T-307, T-309, T-313, T-316, T-317 | **55h** |
| **Preeti** | T-109, T-108, T-117, T-205, T-206, T-209, T-213, T-304b, T-304, T-303, T-306, T-311, T-312 | **58h** |
| **TEAM** | | **212h** |

> [!NOTE]
> **Capacity check (mixed-model):** 4 people × 8h/day × 6 feature days = 192h baseline. Two crunch days (Hiruthik July 25 + Hiruthik/Prashant July 26) add ~6–8h. Effective capacity ≈ 198–200h. Tier 2/3 tickets (T-210, T-211, T-212, T-213, T-301, T-304, T-305, T-306, T-310, T-315) total ~43h — if voice and collusion are cut, required hours drop to ~169h, well within baseline. If voice and collusion are built (best case), 212h requires the crunch days to land. **The plan is feasible if Tier 2 features are treated as optional and the cut-lines are respected.**

---

## CHANGELOG — Changes from Original Documents

### New tickets added
- **T-118** (Invoice Schema Extension, 2h, Hiruthik) — folded into T-101 migration
- **T-119** (Invoice Synthetic Dataset, 3h, Prashant)
- **T-120** (Invoice Reconciliation Engine, 5h, Prashant)
- **T-121** (Invoice Seed Data for Demo, 2h, Hiruthik)
- **T-122** (GCP Project + API Credentials Setup, 2h, Hiruthik) — **brand new ticket**
- **T-304b** (Negotiation Sim Scripted Fallback, 3h, Preeti) — **brand new safety-net ticket**

### Existing tickets modified
- **T-101**: Extended AC to include invoice schema columns and `risk_source_type='invoice'` enum value
- **T-201**: Hours 6→8; added `invoice_mismatch_boost (×0.10)` to scoring weights; added T-120 as dependency
- **T-202**: Added `GET /invoices?po_id={uuid}` endpoint requirement
- **T-203**: Owner changed Hiruthik → **Antareep** (Models specialist owns LLM-heavy vendor scoring)
- **T-205**: Hours 5→6; added invoice mismatch signal display in expandable rows
- **T-207**: **Restored** after being cut in v1 (owner Prashant unchanged)
- **T-214**: Owner changed Preeti → **Hiruthik** (redistributed to fix Preeti bottleneck)
- **T-301**: Marked Tier 2 with binding cut-line; depends on voice cut-line status
- **T-302**: Marked as having text-only fallback if voice is cut
- **T-303**: Hours reduced 6→4 (simpler without mandatory voice briefing)
- **T-305**: **Restored** after being cut in v1 (owner Prashant unchanged)
- **T-306**: Hours reduced 6→2 (integration only — already built in prototype); **restored** after being cut in v1
- **T-307**: Owner changed Preeti → **Prashant** (redistributed); hours reduced 4→2 with explicit bare-table-only constraint
- **T-316**: Assigned to Prashant explicitly

### Timeline changes
- **17 working days replaced with 8 calendar days (July 22–29)**
- Phase 1a/1b/2a/2b/3a/3b labels replaced with date-range phases
- T-116 moved from Phase 1b → **Day 1** (July 22)
- Two crunch days pre-flagged: July 25 (Hiruthik 10–11h) and July 26 (Hiruthik+Prashant 10–11h)

### Role reassignments
- T-110 → Antareep (was Hiruthik — conflict resolved)
- T-203 → Antareep (vendor scoring is LLM-heavy; matches Models Specialist role)
- T-210, T-211, T-212 → Antareep (STT/TTS/intent — all voice AI)
- T-301 → Antareep (negotiation sim AI logic)
- T-302 → Antareep (briefing generation LLM + TTS)
- T-310 → Antareep (voice Q&A routing)
- T-315 → Antareep (offline fallback)
- T-106 → Antareep (sample contract creation — knows what risks to plant)
- T-107 → Prashant (PO dataset — feeds his Ghost PO engine)
- T-119, T-120 → Prashant (invoice data + engine)
- T-201, T-202 → Prashant (Ghost PO engine + API)
- T-204, T-207, T-208 → Prashant (join verification, collusion dataset, counterfactual)
- T-305 → Prashant (collusion engine)
- T-308, T-309, T-307, T-313, T-316, T-317 → Prashant (backend operations + rehearsal)
- All frontend tickets → Preeti (unchanged from original)
- T-214 → Hiruthik (redistributed from Preeti)

### Dependencies decoupled for parallelism
- Ghost PO engine (T-201) and Vendor engine (T-203) now depend on T-116 (seed data, Day 1) rather than T-113 (live risk_signals, Day 5) — decoupled for parallel development
- Frontend screens explicitly use mock data until API integration — Preeti never blocked on backend
- T-304b (scripted neg sim) has no voice dependency — survives regardless of voice cut-line
