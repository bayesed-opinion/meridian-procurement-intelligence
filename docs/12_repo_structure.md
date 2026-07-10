# Meridian — Repository Structure + GitHub Configuration
## Engineering Handbook · Part 12

---

## 1. FOLDER HIERARCHY

```
meridian/
├── .github/
│   ├── workflows/
│   │   ├── ci.yml                    # Lint + test on PR
│   │   └── deploy.yml                # Deploy on merge to main
│   ├── ISSUE_TEMPLATE/
│   │   └── task.md
│   └── pull_request_template.md
│
├── backend/
│   ├── app/
│   │   ├── __init__.py               # FastAPI app factory
│   │   ├── main.py                   # Uvicorn entry point
│   │   ├── config.py                 # Settings (pydantic-settings)
│   │   ├── database.py               # SQLAlchemy engine + session
│   │   ├── dependencies.py           # Shared FastAPI dependencies
│   │   │
│   │   ├── api/                      # Route handlers
│   │   │   ├── __init__.py
│   │   │   ├── contracts.py          # /contracts/*
│   │   │   ├── ghostpo.py            # /ghostpo/*
│   │   │   ├── vendors.py            # /vendors/*
│   │   │   ├── voice.py              # /voice/*
│   │   │   ├── negotiation.py        # /negotiation-sim/*
│   │   │   ├── collusion.py          # /collusion/*
│   │   │   ├── audit.py              # /audit/*
│   │   │   ├── dashboard.py          # /dashboard
│   │   │   └── health.py             # /health
│   │   │
│   │   ├── engines/                  # Business logic
│   │   │   ├── __init__.py
│   │   │   ├── risk_engine.py        # Clause classification + rollup
│   │   │   ├── ghostpo_engine.py     # Rule-weighted PO scoring
│   │   │   ├── vendor_engine.py      # Vendor scoring + rubric
│   │   │   ├── counterfactual_engine.py  # Ranking flip computation
│   │   │   ├── collusion_engine.py   # Louvain clustering
│   │   │   └── negotiation_engine.py # Contradiction detection
│   │   │
│   │   ├── voice/                    # Voice pipeline
│   │   │   ├── __init__.py
│   │   │   ├── stt.py               # Google STT + faster-whisper fallback
│   │   │   ├── tts.py               # Google TTS + caching
│   │   │   └── intent_router.py     # Intent classification + routing
│   │   │
│   │   ├── models/                   # SQLAlchemy models
│   │   │   ├── __init__.py
│   │   │   ├── contract.py
│   │   │   ├── clause.py
│   │   │   ├── vendor.py
│   │   │   ├── purchase_order.py
│   │   │   ├── risk_signal.py
│   │   │   ├── ghost_po.py
│   │   │   ├── vendor_score.py
│   │   │   ├── collusion.py
│   │   │   ├── voice_session.py
│   │   │   ├── audit_log.py
│   │   │   └── demo_cache.py
│   │   │
│   │   ├── schemas/                  # Pydantic request/response schemas
│   │   │   ├── __init__.py
│   │   │   ├── contracts.py
│   │   │   ├── ghostpo.py
│   │   │   ├── vendors.py
│   │   │   ├── voice.py
│   │   │   └── common.py
│   │   │
│   │   ├── workers/                  # Background job handlers
│   │   │   ├── __init__.py
│   │   │   └── contract_pipeline.py  # Extract → segment → score → embed
│   │   │
│   │   ├── prompts/                  # Versioned prompt templates
│   │   │   ├── __init__.py
│   │   │   ├── clause_risk.py
│   │   │   ├── vendor_evaluation.py
│   │   │   ├── statement_extraction.py
│   │   │   ├── contradiction_check.py
│   │   │   ├── intent_detection.py
│   │   │   ├── summarization.py
│   │   │   ├── briefing.py
│   │   │   └── voice_response.py
│   │   │
│   │   └── utils/                    # Shared utilities
│   │       ├── __init__.py
│   │       ├── llm_client.py         # Gemini client with timeout/retry
│   │       ├── embedding_client.py   # text-embedding-004 client
│   │       ├── pdf_extractor.py      # PyMuPDF + Tesseract
│   │       ├── clause_segmenter.py   # Rule-based segmentation
│   │       └── audit_logger.py       # Centralized audit logging
│   │
│   ├── tests/
│   │   ├── conftest.py               # Fixtures, test DB
│   │   ├── test_risk_engine.py
│   │   ├── test_ghostpo_engine.py
│   │   ├── test_vendor_engine.py
│   │   ├── test_counterfactual.py
│   │   ├── test_voice_pipeline.py
│   │   ├── test_negotiation.py
│   │   ├── test_join_chain.py        # Cross-engine integration test
│   │   └── test_api/
│   │       ├── test_contracts.py
│   │       ├── test_ghostpo.py
│   │       └── test_vendors.py
│   │
│   ├── alembic/                      # DB migrations
│   │   ├── alembic.ini
│   │   ├── env.py
│   │   └── versions/
│   │
│   ├── requirements.txt
│   ├── Dockerfile
│   └── pyproject.toml
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── pages/
│   │   │   ├── Dashboard.jsx
│   │   │   ├── ContractUpload.jsx
│   │   │   ├── ContractReport.jsx
│   │   │   ├── GhostPOWatchlist.jsx
│   │   │   ├── VendorComparison.jsx
│   │   │   ├── NegotiationSim.jsx
│   │   │   ├── CollusionGraph.jsx
│   │   │   └── AuditTrail.jsx
│   │   │
│   │   ├── components/
│   │   │   ├── layout/
│   │   │   │   ├── Sidebar.jsx
│   │   │   │   ├── AppShell.jsx
│   │   │   │   └── PageHeader.jsx
│   │   │   ├── ui/
│   │   │   │   ├── Card.jsx
│   │   │   │   ├── RiskCard.jsx
│   │   │   │   ├── MetricCard.jsx
│   │   │   │   ├── AlertCard.jsx
│   │   │   │   ├── StatusChip.jsx
│   │   │   │   ├── RiskBar.jsx
│   │   │   │   ├── Button.jsx
│   │   │   │   ├── Table.jsx
│   │   │   │   └── Skeleton.jsx
│   │   │   ├── voice/
│   │   │   │   ├── VoiceMic.jsx
│   │   │   │   ├── VoicePanel.jsx
│   │   │   │   ├── Waveform.jsx
│   │   │   │   └── BriefingBar.jsx
│   │   │   ├── charts/
│   │   │   │   ├── RadarChart.jsx
│   │   │   │   ├── RiskBarChart.jsx
│   │   │   │   └── CollusionGraph.jsx   # D3
│   │   │   └── contract/
│   │   │       ├── ClauseList.jsx
│   │   │       ├── ClauseCard.jsx
│   │   │       ├── DocumentViewer.jsx
│   │   │       ├── RiskScore.jsx
│   │   │       └── CounterfactualSlider.jsx
│   │   │
│   │   ├── lib/
│   │   │   ├── api.js                 # API client (fetch wrapper)
│   │   │   ├── audio.js               # Audio capture + playback
│   │   │   ├── constants.js
│   │   │   └── utils.js
│   │   │
│   │   ├── hooks/
│   │   │   ├── useVoice.js            # Voice mic state management
│   │   │   ├── usePolling.js          # Contract status polling
│   │   │   └── useAudio.js            # Audio playback control
│   │   │
│   │   ├── App.jsx
│   │   ├── index.css                  # Design system tokens
│   │   └── main.jsx
│   │
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   └── index.html
│
├── data/
│   ├── sample_contracts/              # Planted-risk PDFs
│   │   ├── buildcorp_agreement.pdf
│   │   ├── steelpro_supply.pdf
│   │   ├── conmat_materials.pdf
│   │   └── quickbuild_services.pdf
│   ├── synthetic/                     # Generator scripts
│   │   ├── generate_all.py
│   │   ├── generate_contracts.py
│   │   ├── generate_pos.py
│   │   ├── generate_vendors.py
│   │   └── generate_collusion.py
│   ├── generated/                     # Generated output (gitignored)
│   └── ground_truth/                  # Expected classifications
│       ├── buildcorp_agreement.json
│       └── steelpro_supply.json
│
├── scripts/
│   ├── demo_reset.py                  # Full demo state reset
│   ├── seed_database.py               # Load synthetic data
│   ├── evaluate_accuracy.py           # Compare LLM vs ground truth
│   └── generate_briefing.py           # Pre-generate dashboard briefing
│
├── uploads/                           # Runtime file storage (gitignored)
├── docker-compose.yml                 # Local dev (app + postgres)
├── .env.example
├── .gitignore
└── README.md
```

---

## 2. CODING STANDARDS

### Python (Backend)
- **Formatter:** `black` (line length 100)
- **Linter:** `ruff`
- **Type hints:** Required on all function signatures
- **Async:** All DB operations and external API calls use `async/await`
- **Naming:** `snake_case` for functions/variables, `PascalCase` for classes
- **Imports:** Group: stdlib → third-party → local. Sorted by `isort`

### JavaScript (Frontend)
- **Formatter:** `prettier`
- **Linter:** `eslint` with recommended rules
- **Components:** Functional components with hooks only
- **Naming:** `PascalCase` for components, `camelCase` for functions/variables
- **State:** React hooks (`useState`, `useEffect`). No Redux (overkill for this scale).

### Shared
- **Commits:** Conventional commits (`feat:`, `fix:`, `chore:`, `docs:`)
- **PRs:** Must pass CI. Descriptive title. Link to ticket number.
- **No dead code:** Remove unused imports, commented-out code blocks

---

## 3. ENVIRONMENT VARIABLES

```bash
# .env.example

# Database
DATABASE_URL=postgresql+asyncpg://meridian:meridian@localhost:5432/meridian

# Gemini
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-2.5-flash

# Google Cloud (STT + TTS)
GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json

# Embedding
EMBEDDING_MODEL=models/text-embedding-004

# App
APP_ENV=development        # development | production | demo
SECRET_KEY=your-jwt-secret
CORS_ORIGINS=http://localhost:5173

# Voice
STT_PROVIDER=google         # google | whisper
TTS_PROVIDER=google
WHISPER_MODEL_SIZE=base      # base | small | medium (for faster-whisper fallback)

# File storage
UPLOAD_DIR=./uploads

# Demo mode
DEMO_MODE=false              # If true, serve from demo_cache
```

---

## 4. DOCKER

### docker-compose.yml (local dev)
```yaml
version: '3.8'
services:
  app:
    build: ./backend
    ports: ["8000:8000"]
    environment:
      - DATABASE_URL=postgresql+asyncpg://meridian:meridian@db:5432/meridian
    volumes:
      - ./backend:/app
      - ./uploads:/app/uploads
      - ./data:/app/data
    depends_on: [db]
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

  db:
    image: pgvector/pgvector:pg16
    environment:
      POSTGRES_USER: meridian
      POSTGRES_PASSWORD: meridian
      POSTGRES_DB: meridian
    ports: ["5432:5432"]
    volumes:
      - pgdata:/var/lib/postgresql/data

  frontend:
    build: ./frontend
    ports: ["5173:5173"]
    volumes:
      - ./frontend:/app
      - /app/node_modules
    command: npm run dev -- --host

volumes:
  pgdata:
```

### Backend Dockerfile
```dockerfile
FROM python:3.12-slim

WORKDIR /app

# System deps for PyMuPDF + Tesseract
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr libgl1-mesa-glx && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

## 5. CI/CD

### `.github/workflows/ci.yml`
```yaml
name: CI
on: [pull_request]
jobs:
  backend:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: pgvector/pgvector:pg16
        env:
          POSTGRES_USER: test
          POSTGRES_PASSWORD: test
          POSTGRES_DB: meridian_test
        ports: ["5432:5432"]
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.12' }
      - run: pip install -r backend/requirements.txt
      - run: cd backend && python -m pytest tests/ -v
      - run: cd backend && ruff check .
      - run: cd backend && black --check .

  frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20' }
      - run: cd frontend && npm ci
      - run: cd frontend && npm run lint
      - run: cd frontend && npm run build
```

---

## 6. TESTING STRATEGY (Summary)

| Level | Tool | What | Runs |
|-------|------|------|------|
| Unit | pytest | Engine logic, utils | Every PR |
| Integration | pytest + test DB | API endpoints, DB queries | Every PR |
| LLM | pytest (recorded) | Prompt stability (recorded responses) | Manual/nightly |
| Frontend | Vitest | Component rendering, hooks | Every PR |
| E2E | Manual | Full demo walkthrough | Pre-demo |

---

## 7. BRANCH STRATEGY

```
main ← production-ready, auto-deploys
  └── dev ← integration branch
        ├── feat/contract-pipeline
        ├── feat/ghost-po-engine
        ├── feat/voice-pipeline
        ├── feat/vendor-scoring
        └── feat/frontend-dashboard
```

- Feature branches off `dev`
- PR to `dev` requires CI pass
- `dev` → `main` merge for deployment (manual, after demo rehearsal)
- No direct commits to `main`

---

## 8. GITHUB PROJECT BOARD

### Milestones
| Milestone | Deadline | Tickets |
|-----------|----------|---------|
| Phase 1a: Pipeline Foundation | Day 3 | T-101 through T-109 |
| Phase 1b: Risk Scoring | Day 5 | T-110 through T-117 |
| Phase 2a: Core Engines | Day 8 | T-201 through T-207 |
| Phase 2b: Voice + Counterfactuals | Day 10 | T-208 through T-214 |
| Phase 3a: Demo Features | Day 14 | T-301 through T-310 |
| Phase 3b: Hardening | Day 17 | T-311 through T-317 |

### Labels
| Label | Color | Usage |
|-------|-------|-------|
| `backend` | `#0E8A16` | Backend/API tasks |
| `frontend` | `#1D76DB` | Frontend/UI tasks |
| `ai` | `#D93F0B` | LLM/prompt tasks |
| `data` | `#FBCA04` | Dataset/synthetic data |
| `voice` | `#B60205` | Voice pipeline tasks |
| `demo` | `#5319E7` | Demo prep/hardening |
| `P0` | `#D93F0B` | Must build |
| `P1` | `#FBCA04` | Should build |
| `P2` | `#0E8A16` | Stretch goal |
| `bug` | `#D73A4A` | Defect |
| `blocked` | `#B60205` | Waiting on dependency |
