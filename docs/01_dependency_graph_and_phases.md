# Meridian — Execution Plan (Part 1/3)
## Dependency Graph · Phase Breakdown · Calendar Plan
## ⚡ REVISED: Real Timeline (July 22–30, 2026)

---

## IMPORTANT — TIMELINE CORRECTION

This document supersedes all previous versions. The original 17-day plan is **void**.

| | Date | Notes |
|---|---|---|
| **Day 1** | July 22 (today) | Feature build begins |
| **Day 2** | July 23 | |
| **Day 3** | July 24 | |
| **Day 4** | July 25 | ⚠️ Crunch day (Hiruthik); Voice cut-line EOD |
| **Day 5** | July 26 | ⚠️ Crunch day (Hiruthik + Prashant); all engines must be done |
| **Day 6** | July 27 | Feature-complete target |
| **Day 7** | July 28 | Hardening + bug-fixing |
| **Day 8** | July 29 | Rehearsal + final polish |
| **Submission** | July 30 | No new work |

---

## 1. CAPACITY MATH (Mixed-Model, Approved)

### Productivity assumptions
- **Default:** 8–9 productive hours/day for all four people (≈10h at desk with breaks/overhead)
- **Crunch days:** July 25 (Hiruthik) and July 26 (Hiruthik + Prashant) at 10–11h productive. All others stay at 8–9h even on those days.

### Per-person ticket hours (feature build only, excluding hardening)

| Person | Feature-build hours | Role |
|--------|--------------------|----- |
| Antareep | 44h | Models specialist (LLM + Voice AI) |
| Hiruthik | 48h | Backend + GCP + Schema Gatekeeper |
| Prashant | 42h | Co-backend (Engines + Data) |
| Preeti | 48h | All Frontend + Voice UI |
| **Team** | **182h** | |

*Preeti post-redistribution (T-214 → Hiruthik, T-307 → Prashant, T-304 Tier 2): 48h*

### Available capacity (6-day feature build)

| Scenario | Per-person cap | Team cap | Required | Utilization |
|----------|---------------|----------|----------|-------------|
| 8h/day baseline | 48h | 192h | 182h | **95%** ✅ |
| Mixed (2 crunch days) | ~50h avg | ~200h | 182h | **91%** ✅ |

**Verdict: The plan fits at 8–9h/day with a 5–9% buffer. No mandatory crunch hours required for Antareep or Preeti — only Hiruthik/Prashant on their two flagged days.**

---

## 2. TEAM ROLES

| Person | Role | What they own |
|--------|------|---------------|
| **Antareep** | Models Specialist | All LLM prompt engineering, STT/TTS integration, voice AI logic, negotiation sim AI |
| **Hiruthik** | Backend + GCP + Schema Gatekeeper | Core backend infrastructure, GCP config, all Alembic migrations, pipeline orchestration |
| **Prashant** | Co-Backend | Ghost PO engine, counterfactual engine, collusion engine, invoice reconciliation, data generation |
| **Preeti** | Frontend | All frontend screens, voice UI components, cross-screen polish |

### Schema Gatekeeper Rule
Hiruthik is the **sole gatekeeper** for all schema/migration changes. He is the only person who may:
- Create or modify Alembic migration files in `backend/alembic/versions/`
- Modify SQLAlchemy model definitions in `backend/app/models/`
- Run `alembic revision` or `alembic upgrade` commands

Other agents: if your work needs a schema change, stop, document the requirement, and coordinate with Hiruthik. Do not modify migration or model files.

---

## 3. CRITICAL-PATH DEPENDENCY GRAPH

```mermaid
graph TD
    T101["T-101: Postgres Schema + pgvector"] --> T102["T-102: FastAPI Scaffolding"]
    T101 --> T103["T-103: Upload Endpoint"]
    T101 --> T118["T-118: Invoice Schema Extension"]
    T101 --> T116["T-116: Seed Script (Day 1!)"]
    T116 --> T121["T-121: Invoice Seed Data"]
    T118 --> T121
    T102 --> T103
    T103 --> T104["T-104: Text Extraction"]
    T104 --> T105["T-105: Clause Segmentation"]
    T105 --> T111["T-111: LLM Risk Scoring Engine"]
    T110["T-110: Risk Prompts (Antareep)"] --> T111
    T111 --> T112["T-112: Rollup Scoring"]
    T111 --> T113["T-113: risk_signals Population"]
    T111 --> T114["T-114: Embeddings + pgvector"]
    T112 --> T115["T-115: Async Pipeline"]
    T113 --> T115
    T114 --> T115
    T116 --> T201["T-201: Ghost PO Engine"]
    T113 --> T201
    T119["T-119: Invoice Dataset (Prashant)"] --> T120["T-120: Invoice Reconciliation Engine"]
    T118 --> T120
    T113 --> T120
    T120 --> T201
    T201 --> T202["T-202: Ghost PO API"]
    T116 --> T203["T-203: Vendor Scoring Engine"]
    T110 --> T203
    T203 --> T208["T-208: Counterfactual Engine"]
    T201 --> T204["T-204: Cross-Engine Join Verification"]
    T203 --> T204
    T122["T-122: GCP Credentials (Day 1!)"] --> T210["T-210: STT Integration"]
    T122 --> T211["T-211: TTS Integration"]
    T210 --> T212["T-212: Voice Intent Router"]
    T211 --> T212
    T113 --> T212
    T114 --> T212
    T207["T-207: Collusion Dataset"] --> T305["T-305: Collusion Detection Engine"]
    T212 --> T301["T-301: Negotiation Sim Pipeline"]
    T114 --> T301
    T212 --> T302["T-302: Dashboard Briefing"]
    T201 --> T302
    T208 --> T302
    T202 --> T302
    T305 --> T306["T-306: Collusion Graph (D3) — largely built"]
    T301 --> T308["T-308: demo_reset.py"]
    T302 --> T308
    T204 --> T308
    T208 --> T308
    T305 --> T308
    T308 --> HARDENING["HARDENING (July 28–29)"]

    style T101 fill:#e74c3c,stroke:#c0392b,color:#fff
    style T116 fill:#e74c3c,stroke:#c0392b,color:#fff
    style T122 fill:#e74c3c,stroke:#c0392b,color:#fff
    style T111 fill:#e74c3c,stroke:#c0392b,color:#fff
    style T113 fill:#e74c3c,stroke:#c0392b,color:#fff
    style T201 fill:#e67e22,stroke:#d35400,color:#fff
    style T203 fill:#e67e22,stroke:#d35400,color:#fff
    style T308 fill:#e74c3c,stroke:#c0392b,color:#fff
    style HARDENING fill:#27ae60,stroke:#1e8449,color:#fff
    style T118 fill:#2980b9,stroke:#1a5276,color:#fff
    style T119 fill:#2980b9,stroke:#1a5276,color:#fff
    style T120 fill:#2980b9,stroke:#1a5276,color:#fff
    style T121 fill:#2980b9,stroke:#1a5276,color:#fff
```

**Red = critical path.** `Schema → Seed Script → risk_signals → Ghost PO + Vendor Engines → demo_reset → Hardening`

**Blue = invoice integration nodes** (new). Invoice reconciliation feeds into Ghost PO engine.

**Orange = parallel engine track** (Ghost PO + Vendor, can be developed in parallel once seed data exists).

> [!IMPORTANT]
> **T-116 (Seed Script) and T-122 (GCP Credentials) are Day 1 deliverables.** These two tickets are on the critical path for unblocking the rest of the team. T-116 must be done by EOD July 22 so Prashant can start Ghost PO engine on July 24. T-122 must be done by EOD July 22 so Antareep can start STT/TTS integration on July 25.

### Riskiest Dependency Chain

**Extraction → Segmentation → LLM Risk Scoring → risk_signals → (Ghost PO + Vendor Engines)**

Every downstream feature reads from `clauses` and `risk_signals`. If risk classification prompts are unreliable, nothing downstream works correctly.

**Contingency (Day 1):** T-116 (hardcoded seed script) loads 3–4 pre-scored contracts directly into `clauses` and `risk_signals`, bypassing the live pipeline. This lets Prashant and Antareep develop engines against real data shapes from Day 3 onward, even if the live pipeline is still being debugged.

### Parallel Tracks (non-blocking)

| Track | Can start | Blocked until |
|-------|-----------|---------------|
| Frontend UI shells (all screens, mock data) | July 22 | Real API integration per screen |
| T-106 Sample contracts + T-110 Risk prompts | July 22 | Nothing — Antareep works independently |
| T-107 PO dataset + T-119 Invoice dataset | July 22 | Nothing — Prashant works independently |
| T-207 Collusion bid dataset | July 22 | Nothing — fully independent data |
| T-203 Vendor scoring engine | July 24 (seed data) | T-116 seed + T-110 prompts |
| T-201 Ghost PO engine | July 24 (seed data) | T-116 seed |
| T-210/T-211 STT/TTS | July 25 | T-122 GCP credentials only |

### Artificially-Sequential Dependencies — Decoupled

| Original blocker | Decoupled as | How |
|-----------------|-------------|-----|
| T-113 (risk_signals) → T-201 (Ghost PO) | Ghost PO codes against seed data from T-116 | Seed has realistic risk_signals shape. Engine correctness-tested against live data only after T-113 ships. |
| Live pipeline → Engine development | Engines develop against T-116 seed data from July 24 | No waiting for live extraction pipeline |
| Voice pipeline → Negotiation Sim | Neg sim has a fully-scripted fallback (T-304b) | Scripted fallback has zero STT dependency — can be built independently |
| Backend APIs → Frontend screens | Frontend uses hardcoded mock JSON | Preeti never blocked on backend |

---

## 4. SCOPE TIERS (Binding)

### Tier 0 — Irreducible Core
*Demo is coherent if only these are built: contract risk → Ghost PO watchlist → vendor comparison + counterfactual*

Tickets: T-101, T-102, T-103, T-104, T-105, T-106, T-107, T-108, T-109, T-110, T-111, T-112, T-113, T-116, T-117, T-118, T-119, T-120, T-121, T-122, T-201, T-202, T-203, T-205, T-206, T-208, T-209, T-303 (basic cards only), T-308

### Tier 1 — Must Build
*Judges will notice absence: embeddings, async pipeline, invoice signals in watchlist, audit trail*

Tickets: T-114, T-115, T-204, T-214, T-307, T-302 (text-only version), T-311, T-313, T-314, T-317

### Tier 2 — Should Build (with binding cut-lines)
*Differentiators — build if Tier 0+1 is solid*

| Ticket | Cut-line |
|--------|----------|
| T-210 STT | EOD July 25 — if STT not producing transcripts, cut entire voice track |
| T-211 TTS | EOD July 25 |
| T-212 Voice intent router | EOD July 25 — depends on T-210/T-211 |
| T-213 Voice mic component | EOD July 25 — depends on T-212 |
| T-302 Dashboard briefing (audio) | EOD July 26 — depends on voice core |
| T-301 Negotiation sim (live voice) | EOD July 26 — depends on voice core |
| T-304 Negotiation sim UI (full voice) | EOD July 26 — depends on T-301 |
| **T-304b** Negotiation sim scripted fallback | **No cut-line — build this regardless as the safety net** |
| T-207 Collusion dataset | EOD July 26 |
| T-305 Collusion detection engine | EOD July 27 |
| T-306 Collusion graph (D3, already built) | EOD July 27 — integration only |
| T-309 Pre-cache demo outputs | EOD July 28 |
| T-310 Voice Ghost PO/Vendor Q&A | EOD July 27 |
| T-312 Voice UX polish | EOD July 28 — only if voice was built |

### Tier 3 — Stretch
*Only if spare time exists on July 28*

Tickets: T-315 (offline faster-whisper fallback), T-310

> [!IMPORTANT]
> **Voice cut-line is PRE-DECIDED and binding.** If STT+TTS are not producing correct transcripts by **EOD July 25**, the entire voice track (T-210, T-211, T-212, T-213, T-301, T-302 audio version, T-304) is cut immediately — no mid-sprint debate. T-304b (scripted negotiation sim fallback) is NOT cut when voice is cut; it is always built.

---

## 5. CALENDAR PLAN (July 22–29)

### July 22 — Day 1: Foundation + Data Generation

**Default pace: 8–9h/person**

| Person | Tickets | Notes |
|--------|---------|-------|
| **Hiruthik** | T-101 (4h) + T-102 (3h) + T-122 GCP creds (2h) | Schema deployed EOD. GCP credentials distributed to all team members. |
| **Antareep** | T-106 (4h) + T-110 start (3h of 6h) | Sample contracts created. Risk prompts drafted. Can test prompts directly against Gemini API without pipeline. |
| **Prashant** | T-107 (4h) + T-119 (3h) | PO dataset + invoice dataset scripts. Fully independent. |
| **Preeti** | T-109 (4h) + T-108 start (3h of 5h) | React scaffold up, all routes, upload screen started with mock data. |

**EOD July 22 gates:**
- [ ] Schema deployed, pgvector enabled, test embedding works
- [ ] GCP credentials distributed to all team members
- [ ] Sample contracts created (3–4 PDFs with planted risks)
- [ ] React app running with all route placeholders

---

### July 23 — Day 2: Pipeline Foundation + Prompts

**Default pace: 8–9h/person**

| Person | Tickets | Notes |
|--------|---------|-------|
| **Hiruthik** | T-103 (3h) + T-104 (5h) + T-116 seed script start (2h of 3h) | Upload endpoint + extraction pipeline. Seed script started. |
| **Antareep** | T-110 finish (3h remaining) + T-203 start (3h of 6h) | All 6 risk category prompts finalized. Vendor scoring prompts drafted. |
| **Prashant** | T-207 (3h) + engine interface contracts (2h) | Collusion bid dataset generated. Writes function signatures for Ghost PO and collusion engines. |
| **Preeti** | T-108 finish (2h) + T-117 start (4h of 6h) | Upload screen done. Contract risk report UI started with mock clause data. |

**EOD July 23 gates:**
- [ ] Upload endpoint accepts PDF, creates contract row
- [ ] Text extraction runs on native PDF and OCR fallback
- [ ] All 6 risk prompts produce consistent classifications on test clauses

---

### July 24 — Day 3: Segmentation + Seed + Engines Begin

**Default pace: 8–9h/person**

| Person | Tickets | Notes |
|--------|---------|-------|
| **Hiruthik** | T-105 (5h) + T-116 finish (1h) + T-118 (2h) + T-121 (2h) | Segmentation done. Seed script done. Invoice schema + seed data in DB. **This is the unblock day for Prashant.** |
| **Antareep** | T-203 finish (3h) + prompt validation against seed data (2h) | Validate all prompts against seed clauses. Lighter day — quality gate. |
| **Prashant** | T-201 start (4h of 8h — against T-116 seed data) + T-202 start (1h) | **Unblocked by seed script.** Builds Ghost PO engine using seeded risk_signals. |
| **Preeti** | T-117 finish (2h) + T-205 start (4h of 6h) | Contract report done. Watchlist UI started with mock signals. |

**EOD July 24 gates:**
- [ ] Clause segmentation correctly handles sample contracts (no mid-clause splits)
- [ ] Seed script loads known-good data (clauses, risk_signals, POs, vendors, invoices)
- [ ] Invoice schema extension deployed, invoice seed data in DB
- [ ] Ghost PO engine partially built, scores POs against seed data

---

### July 25 — Day 4: Risk Scoring + Voice Start (CRUNCH DAY — Hiruthik 10–11h)

**Hiruthik: 10–11h. Everyone else: 8–9h.**

| Person | Tickets | Notes |
|--------|---------|-------|
| **Hiruthik** | T-111 (6h) + T-112 (2h) + T-214 (3h) | 🔥 Crunch day. Risk scoring engine integrates Antareep's prompts. Rollup scoring. Audit log write path. |
| **Antareep** | T-210 (5h) + T-211 start (2h of 4h) | **Unblocked by T-122 GCP creds from Day 1.** STT integration. 🚨 **CUT-LINE EOD: If STT not producing transcripts, voice track is cut.** |
| **Prashant** | T-201 finish (4h) + T-202 finish (2h) + T-120 start (3h of 5h) | Ghost PO engine complete with invoice boost. API done. Invoice reconciliation started. |
| **Preeti** | T-205 finish (2h) + T-206 (5h) | Watchlist done. Vendor comparison screen done. |

**🚨 EOD July 25 CUT-LINE (binding, pre-decided):**
- If STT is NOT producing transcripts: **Cut T-211, T-212, T-213, T-301, T-302 (audio), T-304 immediately.** T-304b (scripted fallback) survives regardless.
- If STT IS working: proceed with voice track on July 26.

**EOD July 25 gates:**
- [ ] Upload → extract → segment → score works end-to-end (live pipeline, not just seed)
- [ ] risk_signals populated from scored clauses
- [ ] Audit log writes working for risk engine
- [ ] Ghost PO watchlist API returns scored POs with signal breakdown
- [ ] Vendor comparison API returns ranked vendors with scores

---

### July 26 — Day 5: Engines Complete + Voice Router + Full Integration (CRUNCH DAY — Hiruthik + Prashant 10–11h)

**Hiruthik + Prashant: 10–11h. Antareep + Preeti: 8–9h.**

| Person | Tickets | Notes |
|--------|---------|-------|
| **Hiruthik** | T-113 (3h) + T-114 (4h) + T-115 (4h) | 🔥 Crunch day. risk_signals population. Embeddings + pgvector. Full async pipeline wired end-to-end. |
| **Antareep** | T-211 finish (2h) + T-212 (6h) [if voice alive] OR T-302 text draft (3h) + T-301 prompt prep (3h) [if voice cut] | If voice alive: intent router. If cut: dashboard briefing as pre-cached text + neg sim AI prep. |
| **Prashant** | T-120 finish (2h) + T-208 (4h) + T-204 (4h) + T-305 start (2h of 5h) | 🔥 Crunch day. Invoice reconciliation done. Counterfactual engine done. Join verification done. Collusion engine started. |
| **Preeti** | T-209 (5h) + T-213 (voice mic, 6h) [if voice alive] OR T-303 start (3h) + T-304b start (3h) [if voice cut] | Counterfactual slider. Voice mic if voice alive; else pivot to dashboard + scripted neg sim. |

**🚨 EOD July 26 gates:**
- [ ] Full join chain working: clause → risk_signals → ghost_po_scores → vendor_scores
- [ ] Counterfactual engine: same inputs → same output, mathematically correct
- [ ] Invoice reconciliation producing signals in Ghost PO score breakdown
- [ ] If voice alive: intent router routes 5 query types correctly

---

### July 27 — Day 6: Demo Assembly + Feature Completion

**TARGET: Feature-complete by EOD. Default pace: 8–9h/person.**

| Person | Tickets | Notes |
|--------|---------|-------|
| **Hiruthik** | Integration debugging + help where blocked | Flex day. Fixes pipeline issues found during integration. |
| **Antareep** | T-301 (8h) [if voice alive] OR T-302 finish (3h) + T-304b finish (2h) [if voice cut] | If voice: full negotiation sim pipeline. If not: pre-cached briefing + scripted neg sim done. |
| **Prashant** | T-305 finish (3h) + T-308 (4h) + T-307 (2h) | Collusion engine done. demo_reset.py built. Audit trail (bare table, no styling). |
| **Preeti** | T-303 (4h) + T-306 (2h — integration) + T-304 (6h) [only if T-301 done] OR T-304b finish (2h) [if voice cut] | Dashboard. Collusion graph integrated. Neg sim UI only if backend done. |

**EOD July 27 gates (feature-complete):**
- [ ] demo_reset.py repopulates full demo state in <30s
- [ ] Full demo storyboard walkable end-to-end (even if some features use fallback paths)
- [ ] Collusion graph integrated (T-306 — uses already-built D3 component)
- [ ] Negotiation sim: either live voice pipeline OR scripted fallback — one must work

---

### July 28 — Day 7: Hardening + Deployment

**Default pace: 8h/person. Clear heads — do not crunch.**

| Person | Tickets | Notes |
|--------|---------|-------|
| **Hiruthik** | T-314 (4h) + bug fixes | Deploy to Railway/Render/Fly.io. Validate all endpoints on deployed URL. |
| **Antareep** | T-310 (4h) [if voice alive] + prompt tuning | Voice Q&A for Ghost PO/vendor context. Or: manual testing + prompt quality review. |
| **Prashant** | T-309 (3h) + T-313 (3h) + T-317 (3h) | Pre-cache demo outputs. LLM failure degradation. Failure injection tests. |
| **Preeti** | T-311 (5h) + T-312 (4h) [if voice built] | Cross-screen polish. Voice UX polish (only if voice track was built). |

---

### July 29 — Day 8: Rehearsal + Final Polish

**Default pace: 6–8h/person. Save energy for submission.**

| Person | Tickets | Notes |
|--------|---------|-------|
| **All** | T-316 (4h shared) | 3 timed run-throughs of 2-min demo storyboard. Fix anything that breaks. Final cache validation. |

**July 29 done-criteria:**
- [ ] 3 consecutive timed run-throughs complete without failures
- [ ] Demo runs correctly after fresh `demo_reset.py`
- [ ] Total time consistently 2 min ±10s
- [ ] All pre-cached audio plays correctly
- [ ] `demo_reset.py` validated on deployed URL

---

## 6. PHASE SUMMARY (Mapped to Calendar)

| Phase | Dates | Key deliverable | Gate |
|-------|-------|----------------|------|
| **Foundation** | July 22–23 | Schema, scaffold, data generation, seed script, GCP creds | Schema deployed, seed script loads correctly, GCP creds distributed |
| **Pipeline** | July 23–25 | Extraction, segmentation, prompts, embeddings | Clause segmentation correct on sample contracts |
| **Engines** | July 24–26 | Ghost PO, Vendor, Counterfactual, Invoice Reconciliation, Collusion | Full join chain demonstrable with real data |
| **Voice (conditional)** | July 25–27 | STT, TTS, Intent Router, Voice Mic | Voice cut-line: EOD July 25 |
| **Demo Assembly** | July 26–27 | Negotiation Sim (or fallback), Dashboard, Collusion Graph, demo_reset.py | Full storyboard walkable |
| **Hardening** | July 28 | Deploy, cache, failure testing, polish | All endpoints verified on deployed URL |
| **Rehearsal** | July 29 | Timed run-throughs | 3 clean runs, 2 min ±10s |

---

## 7. CHECKPOINT QUESTIONS (Calendar-Adapted)

### EOD July 24
1. Did segmentation correctly handle the planted-risk contracts without mid-clause splits?
2. Is seed data loaded and queryable across all tables?
3. Is invoice schema deployed and invoice seed data inserting correctly?

### EOD July 25 (cut-line day)
1. Does the full pipeline work end-to-end on a live upload?
2. **Is STT producing transcripts?** (Binding cut-line for voice track)
3. Does the Ghost PO watchlist show invoice mismatch signals?

### EOD July 26
1. Is the full join chain demonstrable: `clause → risk_signals → ghost_po_scores → vendor_scores`?
2. Does the counterfactual produce the same output for same inputs?
3. Is the invoice reconciliation engine producing signals that boost Ghost PO scores?

### EOD July 27
1. Does `demo_reset.py` restore full demo state in <30s?
2. Can the full 2-minute demo storyboard be walked through without a loading spinner >3s?
3. Does the collusion graph render correctly?

### EOD July 29
1. Has the demo been run on the actual deployed URL (not just localhost)?
2. Has someone other than the builder walked through the demo?
3. Is the offline fallback scenario practiced (faster-whisper or scripted neg sim)?

---

## 8. CHANGELOG — Changes from Original Documents

### vs. original `01_dependency_graph_and_phases.md`

**Timeline:**
- Replaced 17-day / 3-week abstract plan with 8 calendar days (July 22–29)
- Phases are now date-ranges, not "Phase 1a/1b/2a/2b/3a/3b" labels
- Two crunch days pre-flagged: July 25 (Hiruthik) and July 26 (Hiruthik + Prashant)

**Dependency graph — nodes added:**
- T-118 (Invoice Schema Extension) — new
- T-119 (Invoice Synthetic Dataset) — new
- T-120 (Invoice Reconciliation Engine) — new
- T-121 (Invoice Seed Data) — new
- T-122 (GCP Credentials Setup) — new
- T-304b (Scripted Negotiation Sim Fallback) — new

**Dependency graph — edges changed:**
- T-101 → T-118 (new)
- T-118 + T-113 + T-119 → T-120 (new)
- T-120 → T-201 (new: Ghost PO now depends on invoice reconciliation)
- T-116 + T-118 → T-121 (new)
- T-122 → T-210 + T-211 (new: voice unblocked by GCP creds, not schema)
- T-116 moved from Phase 1b to **Day 1** of foundation phase

**Dependency graph — collusion restored:**
- T-207, T-305, T-306 restored after being cut in v1

**Scope tier system:**
- Added 4-tier classification (Irreducible Core / Must Build / Should Build / Stretch)
- Voice cut-line made binding and pre-decided (EOD July 25)
- T-304b (scripted negotiation sim fallback) added as explicit Tier 2 safety net

**Team roles:**
- Replaced "3 tracks" model with corrected 4-person roles
- T-110 moved from Hiruthik to Antareep (resolves conflict)
- Schema gatekeeper explicitly defined with enforcement rules
- T-214 redistributed from Preeti to Hiruthik
- T-307 redistributed from Preeti to Prashant
