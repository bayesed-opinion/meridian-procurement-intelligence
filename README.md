# Meridian AI Procurement Platform

Welcome to the Meridian project repository. Meridian is an AI-powered procurement analyst platform utilizing the "One Brain" architecture (Postgres monolith, pgvector, and unified risk signals).

---

## 🚦 PROJECT STATUS — READ BEFORE CODING

> ⚠️ **Last Audit: Aug 4, 2026 · Completion: 77% (41/53 tickets) · 32 tests passing**
>
> **There are critical gaps that must be fixed.** See **[`STATUS.md`](STATUS.md)** for the full breakdown.

| Owner | Critical Gaps | What's Missing |
| :--- | :---: | :--- |
| **🔴 Antareep** | 4 items | Voice Intent Router (0 bytes), Negotiation Engine (0 bytes), Dashboard Briefing (501), Sample Contracts |
| **🔴 Preeti** | 3 items | Frontend stuck on mock data (`USE_MOCK=true`), Collusion graph `nodes: []`, NegotiationSim hardcoded to mocks |
| **🟡 Prashant** | 2 items | `test_join_chain.py` empty (0 bytes), Demo rehearsals not executed |
| **🟡 Hiruthik** | 1 item | Cloud deployment validation pending |

**👉 Check [`STATUS.md`](STATUS.md) for your exact action items, file paths, and priorities.**

---

## 🚀 Team Setup & Workflow

This project is built by a 4-member team. To prevent merge conflicts and maintain a clean history, we use a **Fork and Pull Request** workflow.

### Branching Strategy

```
Hiruthik's repo (upstream)  ←  This is the source of truth
├── main   ← stable, production-ready (merged from dev after each phase)
└── dev    ← active development (all PRs target this branch)

Your fork (origin)          ←  Each team member has their own fork
└── dev    ← sync from upstream/dev, commit here, PR back to upstream/dev
```

**The rules are simple:**
- **Everyone PRs to `upstream/dev`** — never to `main`
- **Hiruthik merges `dev → main`** when a phase is complete and bug-free
- **Always sync before starting new work** — otherwise you'll get merge conflicts

### 1. Setup Your Local Environment
1. **Fork the repository**: Click the "Fork" button at the top right of this repository to create a copy in your own GitHub account.
2. **Clone your fork**:
   ```bash
   git clone https://github.com/YOUR_USERNAME/Meridian.git
   cd Meridian
   ```
3. **Add the upstream remote** (so you can sync with Hiruthik's repo):
   ```bash
   git remote add upstream https://github.com/hiru-viru/Meridian.git
   ```
4. **Checkout the dev branch**:
   ```bash
   git checkout dev
   ```

### 2. Daily Development Workflow
1. **ALWAYS sync first** before starting any new work:
   ```bash
   git checkout dev
   git fetch upstream
   git merge upstream/dev
   ```
2. **Code your changes** and commit using [Conventional Commits](https://www.conventionalcommits.org/):
   ```bash
   git add .
   git commit -m "feat(engines): implement ghost PO scoring"
   # or: fix(api): handle missing vendor_id in contract upload
   # or: docs: update API spec for invoice endpoint
   ```
3. **Push to your fork**:
   ```bash
   git push origin dev
   ```
4. **Open a Pull Request (PR)** from `your-fork/dev` → `upstream/dev`. Include the ticket number in the PR title (e.g., `feat: T-107 PO dataset generation`).

### 3. Release Flow (Hiruthik only)
When a phase is complete and tested:
```bash
git checkout main
git merge dev
git push origin main
git checkout dev   # back to work
```

> ⚠️ **CRITICAL RULES FOR TEAM MEMBERS:**
> - **SYNC BEFORE YOU CODE:** Always `git fetch upstream && git merge upstream/dev` before starting. Stale branches = painful merge conflicts.
> - **PR TO `dev` ONLY:** Never PR to `main`. Hiruthik handles `dev → main` promotion.
> - **NO FORCE PUSHING:** Never run `git push -f` or `git push --force`. If you have merge conflicts, resolve them locally by merging `upstream/dev`.
> - **MANUAL PUSH & PR ONLY:** Do not use AI coding agents to automatically push code or create PRs. Review your code, push to your fork, and open the PR yourself.

---

## 🔑 Team Onboarding — Get These From Hiruthik FIRST

Before you write a single line of code, you need **one file from Hiruthik** (shared via DM/secure channel):

| File | What It Is | Where To Put It |
|------|------------|-----------------|
| `gcp_service_account.json` | GCP service account key — handles **everything**: Gemini (via Vertex AI), Speech-to-Text, Text-to-Speech | `credentials/gcp_service_account.json` |

> ⚠️ **NEVER commit `credentials/` or `.env` to git.** They are already in `.gitignore`.

---

## ⚙️ Local Development Setup (All Team Members)

### Prerequisites
- **Python 3.12+**
- **Docker & Docker Compose** (for PostgreSQL + pgvector)
- **Node.js 18+** & **npm** (for frontend — Preeti)

### Step 1: Create Your `.env` File

Copy the example and fill in your values:

```bash
cp .env.example .env
```

Your `.env` should look like this:

```env
# Database (don't change unless you modified docker-compose.yml)
DATABASE_URL=postgresql+asyncpg://meridian:password@localhost:5432/meridian

# App
APP_ENV=development
SECRET_KEY=dev_secret_key_change_in_prod

# GCP Configuration — keep as-is if you placed the JSON in credentials/
# This single service account handles Gemini (Vertex AI), STT, and TTS
GOOGLE_APPLICATION_CREDENTIALS=credentials/gcp_service_account.json
GOOGLE_CLOUD_PROJECT=meridian-hackathon-2026
```

### Step 2: Place the GCP Credentials

```bash
mkdir -p credentials
# Copy the JSON file Hiruthik shared into this folder:
# credentials/gcp_service_account.json
```

### Step 3: Start PostgreSQL (pgvector)

```bash
docker compose up -d db
```

This starts PostgreSQL 16 with pgvector on port `5432`. Verify it's running:

```bash
docker ps  # Should show meridian-db-1 as "Up"
```

### Step 4: Setup Python Virtual Environment

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate       # Linux/Mac
# .venv\Scripts\activate        # Windows

pip install -r requirements.txt
```

### Step 5: Run Database Migrations

```bash
# Still inside backend/ with venv activated
alembic upgrade head
```

### Step 6: Seed the Database

```bash
cd ..  # Back to project root
python scripts/seed_database.py
```

You should see:
```
✅ Users seeded
✅ Projects seeded
✅ Vendors seeded (5)
✅ Vendor history seeded (5)
✅ Tenders seeded (1)
✅ Contracts seeded (3)
✅ Clauses seeded (15)
✅ Purchase orders seeded (21)
✅ Invoices seeded (5)
✅ Risk signals seeded (14)

🎉 Database seeding complete!
```

### Step 7: Start the Backend Server

```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

### Step 8: Verify Everything Works

```bash
# Health check (should return {"status":"healthy","database":"connected","version":"1.0.0"})
curl http://localhost:8000/api/v1/health

# Swagger API docs
open http://localhost:8000/docs
```

### Step 9: Verify GCP Credentials (Antareep only)

```bash
python -c "
from google.cloud import speech, texttospeech
speech.SpeechClient(); print('✅ STT OK')
texttospeech.TextToSpeechClient(); print('✅ TTS OK')
"
```

---

## 👥 Per-Person Quick Start

### 🏗️ Hiruthik (Backend Lead + Schema Gatekeeper)
- **Already set up.** You own the schema, migrations, and GCP project.
- **Your workspace:** `backend/app/models/`, `backend/app/workers/`, `backend/app/api/contracts.py`
- **Only you** run `alembic revision` or `alembic upgrade`. No one else touches models.

### 🧠 Antareep (Models Specialist — LLM + Voice)
- **Get from Hiruthik:** `gcp_service_account.json` (this single file handles Gemini + STT + TTS)
- **Your workspace:** `backend/app/prompts/`, `backend/app/voice/`, `backend/app/engines/vendor_engine.py`
- **Day 1 task:** T-106 (Sample Contract PDFs → `data/sample_contracts/`) + T-110 (Risk prompts)
- **Verify GCP works** with Step 9 above before starting T-210 (STT)

### ⚙️ Prashant (Co-Backend — Engines + Data)
- **Get from Hiruthik:** `gcp_service_account.json`
- **Your workspace:** `backend/app/engines/`, `data/synthetic/`, `scripts/`
- **Day 1 task:** T-107 (PO dataset generation) + T-119 (Invoice dataset)
- **Seed data is ready.** Run `python scripts/seed_database.py` — you'll have 5 vendors, 21 POs, 5 invoices to code against immediately.

### 🎨 Preeti (Frontend Lead)
- **Get from Hiruthik:** Nothing needed for frontend-only work (backend handles all GCP calls)
- **Your workspace:** `frontend/`
- **Day 1 task:** T-109 (React scaffold) + T-108 (Upload screen)
- **Mock mode:** Set `REACT_APP_USE_MOCK=true` in your frontend `.env` so you're never blocked by backend APIs.
- **API Base URL:** `http://localhost:8000` (backend must be running)

---

## 🗄️ Seeded Demo Data Summary

The seed script populates the following data for development. **All IDs are deterministic** — re-running the script is safe (idempotent).

| Entity | Count | Key Details |
|--------|-------|-------------|
| **Vendors** | 5 | BuildCorp (🔴 HIGH risk), SteelPro (🟡 MED), TechVentures (🟢 LOW), ConcreteWorks, ElectraPower |
| **Contracts** | 3 | Pre-scored: 78.5, 42.0, 15.0 overall risk |
| **Clauses** | 15 | 5 per contract across liability, termination, payment, force majeure, delivery |
| **Purchase Orders** | 21 | Mixed: open, in_transit, delivered, delivered_late |
| **Invoices** | 5 | 3 BuildCorp overages (>15%), 2 SteelPro late submissions |
| **Risk Signals** | 14 | 9 clause-sourced + 5 invoice-sourced |

> **T-120/T-121 note (2026-07-28 merge):** these 5 invoices are seeded with
> `reconciled=False` on purpose — that's correct as-is, not a bug. They flip
> to `True` only once **T-120 (Invoice Reconciliation Engine)** actually runs
> against them. If you're picking up T-120: the invoice + risk_signal ground
> truth here is already complete (T-121 is fully folded into this seed
> script), so there's no seed-data setup left to do — go straight to writing
> the reconciler.

---

## 📅 Timeline & Execution Plan (July 22–30)

We have **8 days**. No fluff, no buffer. Ticket assignments are in [`docs/01_dependency_graph_and_phases.md`](docs/01_dependency_graph_and_phases.md).

| Day | Date | Focus | Key Deliverables |
|-----|------|-------|------------------|
| **1** | Jul 22 ✅ | Foundation | Schema + pgvector, FastAPI scaffold, GCP credentials, Seed script |
| **2** | Jul 23 | Pipeline | Document upload, text extraction, clause segmentation |
| **3** | Jul 24 | Risk + Engines start | LLM risk scoring, risk_signals, embeddings. Engines start coding against seed data |
| **4** | Jul 25 ⚠️ | Engines + Voice | Ghost PO engine, vendor scoring, STT/TTS integration. **Voice cut-line EOD** |
| **5** | Jul 26 ⚠️ | Engines done | Counterfactuals, invoice reconciliation, collusion detection. **All engines must be done** |
| **6** | Jul 27 | Feature-complete | Negotiation sim, dashboard briefing, demo_reset.py, frontend integration |
| **7** | Jul 28 | Hardening | Bug fixes, demo caching, UX polish |
| **8** | Jul 29 | Rehearsal | Full timed walkthroughs, final polish |
| 🚀 | **Jul 30** | **Submission** | No new work |

> ⚠️ = Crunch days for Hiruthik (Day 4–5) and Prashant (Day 5)

---

## 📚 Engineering Handbook
The complete set of design and engineering documents are located in the `docs/` folder. Treat these as the single source of truth.

- [01 Dependency Graph + Phase Plan](docs/01_dependency_graph_and_phases.md)
- [02 Ticket Breakdown](docs/02_ticket_breakdown.md)
- [03 Rehearsal Schedule + Cut-Lines](docs/03_rehearsal_cutlines_flags.md)
- [04 System Architecture](docs/04_system_architecture.md)
- [05 Database Design](docs/05_database_design.md)
- [06 API Specification](docs/06_api_specification.md)
- [07 UI/UX Design](docs/07_ui_ux_design.md)
- [08 Design System](docs/08_design_system.md)
- [09 Voice Experience](docs/09_voice_experience.md)
- [10 Prompt Library](docs/10_prompt_library.md)
- [11 Datasets](docs/11_datasets.md)
- [12 Repo Structure](docs/12_repo_structure.md)
- [13 Testing Strategy](docs/13_testing_strategy.md)
- [14 Deployment and Review](docs/14_deployment_and_review.md)
- [Meridian Blueprint](docs/meridian-blueprint.md)
