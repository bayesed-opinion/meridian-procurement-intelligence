# 📋 Meridian — Project Status & Gap Report
### Last Updated: Aug 4, 2026 (10:20 PM IST)
### Audited by: Hiruthik (automated deep-dive code audit on every file)

---

> [!IMPORTANT]
> **Everyone: Read this entire document before writing any code.**
> Check your name in the "Gaps & Ownership" section below. If your name is listed, those items are **your responsibility** to fix immediately.

---

## 🎯 Overall Completion: 77% (41 of 53 tickets verified complete)

| Phase | Tickets | Done | Gaps | Completion |
| :--- | :---: | :---: | :---: | :---: |
| Foundation (T-101→T-121) | 12 | **12** | 0 | ✅ 100% |
| Pipeline (T-105→T-214) | 8 | **8** | 0 | ✅ 100% |
| Engines (T-120→T-305) | 8 | **7** | 1 | ⚠️ 88% |
| Voice (T-210→T-213) | 4 | **2** | 2 | 🔴 50% |
| Demo Assembly (T-301→T-308) | 8 | **4** | 4 | 🔴 50% |
| Hardening (T-309→T-317) | 7 | **6** | 1 | ⚠️ 86% |
| Frontend (T-108→T-311) | 12 | **9** | 3 | ⚠️ 75% |
| Rehearsal (T-316) | 1 | 0 | 1 | 🔴 0% |

---

## 🚨 CRITICAL GAPS — Who Owns What

### 🔴 Antareep — 4 Critical Items

| # | Ticket | What's Missing | File(s) | Priority |
| :---: | :--- | :--- | :--- | :---: |
| 1 | **T-212** | Voice Intent Router — **file is 0 bytes (empty)**. STT+TTS work but there's no brain to route queries to engines. | `backend/app/voice/intent_router.py`<br>`backend/app/prompts/intent_detection.py`<br>`backend/app/prompts/voice_response.py` | P0 |
| 2 | **T-301** | Negotiation Sim Pipeline — **engine file is 0 bytes (empty)**. The scripted fallback works via mock data only, but the actual backend engine logic does not exist. | `backend/app/engines/negotiation_engine.py` | P0 |
| 3 | **T-302** | Dashboard Briefing Generation — **API returns 501**. Pre-cached static text works in demo mode, but dynamic LLM briefing generation is unimplemented. | `backend/app/api/dashboard.py`<br>`backend/app/prompts/briefing.py`<br>`scripts/generate_briefing.py` | P1 |
| 4 | **T-106** | Sample Contract PDFs — status still `todo` in assignments.yaml. Unclear if `data/sample_contracts/` has real PDFs. | `data/sample_contracts/` | P1 |

**Also:** `backend/app/api/voice.py` and `backend/app/api/negotiation.py` both return `501 Not Implemented` — Antareep must wire these to the engines once T-212 and T-301 are done.

---

### 🔴 Preeti — 3 Critical Items

| # | Ticket | What's Missing | File(s) | Priority |
| :---: | :--- | :--- | :--- | :---: |
| 1 | **Frontend Mock Mode** | **The entire frontend runs on mock data by default.** `USE_MOCK` defaults to `true` because `VITE_USE_MOCK` is never set. Create `frontend/.env` with `VITE_USE_MOCK=false`. | `frontend/.env` (create)<br>`frontend/src/api/client.ts` | P0 |
| 2 | **Collusion Graph** | Real API mode returns `nodes: []` — D3 graph renders zero vendors when mocks are off. Extract nodes from backend response edges. | `frontend/src/api/collusion.ts` (line 13) | P0 |
| 3 | **Negotiation Sim** | Page directly imports `SCRIPTED_TRANSCRIPT` and `MOCK_NEGOTIATION_RESULT` from `mocks.ts`. Even with `USE_MOCK=false`, it never calls the real API. Wire it to `runNegotiationSim()` when mocks are off. | `frontend/src/pages/NegotiationSim.tsx` | P1 |

**Also fix these minor items:**
- `frontend/src/pages/ContractUpload.tsx` — UI says "max 20MB" but JS doesn't enforce file size limit
- `frontend/src/pages/GhostPOWatchlist.tsx` — Clause links hardcode contract ID as `c-buildcorp-01` instead of using dynamic ID
- `frontend/src/lib/constants.ts` — `VOICE_ENABLED = false` keeps voice mic hidden (set to `true` once Antareep's T-212 is done)
- Create `frontend/.env.example` documenting `VITE_API_BASE_URL` and `VITE_USE_MOCK`

---

### 🟡 Prashant — 2 Moderate Items

| # | Ticket | What's Missing | File(s) | Priority |
| :---: | :--- | :--- | :--- | :---: |
| 1 | **T-204** | Cross-Engine Join Test — **test file is 0 bytes (empty)**. Need integration test verifying `clause → risk_signals → ghost_po_scores → vendor_scores` chain works end-to-end. | `backend/tests/test_join_chain.py` | P1 |
| 2 | **T-316** | Demo Rehearsals — 3 timed 2-minute walkthroughs not yet executed. Can only happen once all gaps above are fixed. | Shared team activity | P2 |

**Also:** These test files are 0-byte stubs:
- `backend/tests/test_vendor_engine.py`
- `backend/tests/test_voice_pipeline.py`
- `backend/tests/test_negotiation.py`

---

### 🟡 Hiruthik — 1 Moderate Item

| # | Ticket | What's Missing | File(s) | Priority |
| :---: | :--- | :--- | :--- | :---: |
| 1 | **T-314** | Deployment validation on live URL — Dockerfile and docker-compose.yml exist but deployment to cloud platform not yet executed. | `docker-compose.yml`, `backend/Dockerfile` | P1 |

**Also fix:**
- Alembic migration `a030083805ca` missing `op.execute("CREATE EXTENSION IF NOT EXISTS vector;")` in `upgrade()`
- Remove unused stub `backend/app/utils/similarity_search.py`

---

## ✅ FULLY COMPLETE & VERIFIED TICKETS

### Foundation & Pipeline — 20 tickets ✅
T-101, T-102, T-103, T-104, T-105, T-107, T-110, T-111, T-112, T-113, T-114, T-115, T-116, T-118, T-119, T-121, T-122, T-214

### Engines — 7 tickets ✅
T-120 (Invoice Reconciler), T-201 (Ghost PO Engine), T-202 (Ghost PO API), T-203 (Vendor Scoring), T-207 (Collusion Dataset), T-208 (Counterfactual Engine), T-305 (Collusion Detection)

### Voice — 2 tickets ✅
T-210 (STT via faster-whisper), T-211 (TTS via Google Cloud)

### Demo & Hardening — 6 tickets ✅
T-308 (demo_reset.py), T-309 (Pre-cache), T-313 (LLM Failure Degradation), T-317 (Failure Injection), T-314 (Dockerfile exists)

### Frontend — 9 tickets ✅ (verified working with mock data)
T-108 (Upload), T-109 (Scaffolding), T-117 (Contract Report), T-205 (Ghost PO Watchlist), T-206 (Vendor Comparison), T-209 (Counterfactual Slider), T-303 (Dashboard), T-307 (Audit Trail), T-311 (Cross-Screen Polish)

---

## 🧪 Test Suite Status

| Test File | Status | Tests |
| :--- | :---: | :---: |
| `test_collusion_engine.py` | ✅ Passing | 7 |
| `test_risk_engine.py` | ✅ Passing | 9 |
| `test_ghostpo_engine.py` | ✅ Passing | 5 |
| `test_counterfactual.py` | ✅ Passing | 3 |
| `test_api/test_ghostpo.py` | ✅ Passing | 4 |
| `test_api/test_collusion.py` | ✅ Passing | 3 |
| `test_api/test_vendors.py` | ✅ Passing | 1 |
| `test_join_chain.py` | 🔴 **EMPTY** | 0 |
| `test_vendor_engine.py` | 🔴 **EMPTY** | 0 |
| `test_voice_pipeline.py` | 🔴 **EMPTY** | 0 |
| `test_negotiation.py` | 🔴 **EMPTY** | 0 |
| `test_api/test_contracts.py` | 🔴 **EMPTY** | 0 |
| **TOTAL** | | **32 passing** |

---

## 📌 Action Required

1. **Everyone** — Read this document, check your gaps section
2. **Sync your fork** — `git fetch upstream && git merge upstream/dev`
3. **Fix your gaps** — Start with P0 items first
4. **PR to `dev`** — Use clean commit messages with ticket numbers
5. **Ping Hiruthik** once your gaps are fixed so we can run the full test suite

> [!WARNING]
> **Do NOT mark tickets as "done" in `assignments.yaml` until the code has been verified by running `pytest` and checking the API endpoint returns a real response (not 501).**
