# Meridian — Deployment + Final Review

## Engineering Handbook · Parts 14 & 15

---

# PART 14 — DEPLOYMENT (Google Cloud Platform)

## 1. GCP ARCHITECTURE

```mermaid
graph TB
    subgraph "Google Cloud Platform"
        subgraph "Compute"
            CR["Cloud Run (Backend)"]
            CR2["Cloud Run (Frontend)"]
        end

        subgraph "Data"
            CSQL["Cloud SQL (PostgreSQL 16 + pgvector)"]
            GCS["Cloud Storage (uploads + audio)"]
        end

        subgraph "AI & Voice (same project = no cross-vendor hops)"
            GEMINI["Vertex AI / Gemini 2.5 Flash"]
            STT["Cloud Speech-to-Text"]
            TTS["Cloud Text-to-Speech"]
            EMBED["text-embedding-004"]
        end

        subgraph "Ops"
            SM["Secret Manager"]
            AR["Artifact Registry"]
            CL["Cloud Logging"]
            CB["Cloud Build (CI/CD)"]
        end
    end

    CR --> CSQL
    CR --> GCS
    CR --> GEMINI
    CR --> STT
    CR --> TTS
    CR --> EMBED
    CR --> SM
    CR2 --> CR
    CB --> AR --> CR
```

### Why GCP over Railway/Render

| Factor                    | GCP advantage                                                                                                                                    |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Same-cloud as AI APIs** | Gemini, STT, TTS, embeddings are all Google Cloud services — no cross-vendor network hops, lower latency, simpler auth (IAM instead of API keys) |
| **Cloud Run**             | Serverless containers, auto-scaling, 0-to-N, generous free tier (2M requests/month), cold starts <1s for a Python container                      |
| **Cloud SQL + pgvector**  | Managed Postgres 16 with pgvector extension, automatic backups, no manual patching                                                               |
| **IAM-based auth**        | Service account attached to Cloud Run can call STT/TTS/Gemini without managing API keys — Application Default Credentials (ADC) just works       |
| **Hackathon credits**     | Google hackathon sponsors typically provide GCP credits                                                                                          |

---

## 2. INFRASTRUCTURE SETUP

### Prerequisites

```bash
# Install gcloud CLI
curl https://sdk.cloud.google.com | bash
gcloud init

# Set project
export GCP_PROJECT=meridian-hackathon
gcloud config set project $GCP_PROJECT

# Enable required APIs
gcloud services enable \
    run.googleapis.com \
    sqladmin.googleapis.com \
    artifactregistry.googleapis.com \
    secretmanager.googleapis.com \
    speech.googleapis.com \
    texttospeech.googleapis.com \
    aiplatform.googleapis.com \
    cloudbuild.googleapis.com \
    storage.googleapis.com
```

### Cloud SQL (PostgreSQL + pgvector)

```bash
# Create instance (db-f1-micro for hackathon — $7/month)
gcloud sql instances create meridian-db \
    --database-version=POSTGRES_16 \
    --tier=db-f1-micro \
    --region=asia-south1 \
    --storage-size=10GB \
    --storage-auto-increase

# Create database
gcloud sql databases create meridian --instance=meridian-db

# Create user
gcloud sql users create meridian \
    --instance=meridian-db \
    --password=$(openssl rand -hex 16)

# Enable pgvector (connect via Cloud SQL Auth Proxy or console)
# Run in psql after connecting:
# CREATE EXTENSION IF NOT EXISTS vector;

# Note the connection name for Cloud Run
gcloud sql instances describe meridian-db --format='value(connectionName)'
# → meridian-hackathon:asia-south1:meridian-db
```

### Cloud Storage (file uploads + audio cache)

```bash
# Create bucket
gcloud storage buckets create gs://meridian-uploads \
    --location=asia-south1 \
    --uniform-bucket-level-access

# Create bucket for TTS audio cache
gcloud storage buckets create gs://meridian-audio \
    --location=asia-south1 \
    --uniform-bucket-level-access
```

### Artifact Registry (Docker images)

```bash
gcloud artifacts repositories create meridian \
    --repository-format=docker \
    --location=asia-south1
```

### Secret Manager

```bash
# Store secrets
echo -n "$(openssl rand -hex 32)" | \
    gcloud secrets create SECRET_KEY --data-file=-

echo -n "your-gemini-api-key" | \
    gcloud secrets create GEMINI_API_KEY --data-file=-

# Grant Cloud Run access to secrets
gcloud secrets add-iam-policy-binding SECRET_KEY \
    --member="serviceAccount:$(gcloud iam service-accounts list --format='value(email)' --filter='displayName:Compute')" \
    --role="roles/secretmanager.secretAccessor"
```

---

## 3. DOCKER + CLOUD BUILD

### Backend Dockerfile (updated for Cloud Run)

```dockerfile
FROM python:3.12-slim

WORKDIR /app

# System deps for PyMuPDF + Tesseract
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr libgl1-mesa-glx && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Cloud Run sets PORT env var
ENV PORT=8080
EXPOSE 8080

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
```

### cloudbuild.yaml

```yaml
steps:
  # Build backend image
  - name: "gcr.io/cloud-builders/docker"
    args:
      [
        "build",
        "-t",
        "asia-south1-docker.pkg.dev/$PROJECT_ID/meridian/backend:$SHORT_SHA",
        "./backend",
      ]

  # Push to Artifact Registry
  - name: "gcr.io/cloud-builders/docker"
    args:
      [
        "push",
        "asia-south1-docker.pkg.dev/$PROJECT_ID/meridian/backend:$SHORT_SHA",
      ]

  # Deploy to Cloud Run
  - name: "gcr.io/google.com/cloudsdktool/cloud-sdk"
    entrypoint: gcloud
    args:
      - "run"
      - "deploy"
      - "meridian-api"
      - "--image=asia-south1-docker.pkg.dev/$PROJECT_ID/meridian/backend:$SHORT_SHA"
      - "--region=asia-south1"
      - "--platform=managed"
      - "--allow-unauthenticated"
      - '--add-cloudsql-instances=$(gcloud sql instances describe meridian-db --format="value(connectionName)")'
      - "--set-env-vars=APP_ENV=production,DEMO_MODE=true,GCS_UPLOAD_BUCKET=meridian-uploads,GCS_AUDIO_BUCKET=meridian-audio"
      - "--set-secrets=SECRET_KEY=SECRET_KEY:latest,GEMINI_API_KEY=GEMINI_API_KEY:latest"
      - "--memory=1Gi"
      - "--cpu=1"
      - "--min-instances=1"
      - "--max-instances=3"
      - "--timeout=300"

images:
  - "asia-south1-docker.pkg.dev/$PROJECT_ID/meridian/backend:$SHORT_SHA"
```

### Deploy commands (manual)

```bash
# Build and push
cd backend
docker build -t asia-south1-docker.pkg.dev/$GCP_PROJECT/meridian/backend:latest .
docker push asia-south1-docker.pkg.dev/$GCP_PROJECT/meridian/backend:latest

# Deploy backend to Cloud Run
gcloud run deploy meridian-api \
    --image=asia-south1-docker.pkg.dev/$GCP_PROJECT/meridian/backend:latest \
    --region=asia-south1 \
    --platform=managed \
    --allow-unauthenticated \
    --add-cloudsql-instances=$GCP_PROJECT:asia-south1:meridian-db \
    --set-env-vars="APP_ENV=production,DEMO_MODE=true,GCS_UPLOAD_BUCKET=meridian-uploads,GCS_AUDIO_BUCKET=meridian-audio,DATABASE_URL=postgresql+asyncpg://meridian:PASSWORD@/meridian?host=/cloudsql/$GCP_PROJECT:asia-south1:meridian-db" \
    --set-secrets="SECRET_KEY=SECRET_KEY:latest,GEMINI_API_KEY=GEMINI_API_KEY:latest" \
    --memory=1Gi \
    --cpu=1 \
    --min-instances=1 \
    --max-instances=3 \
    --timeout=300

# Deploy frontend (static build via Cloud Run or Firebase Hosting)
cd frontend && npm run build
gcloud run deploy meridian-frontend \
    --source=dist/ \
    --region=asia-south1 \
    --allow-unauthenticated
```

---

## 4. SECRETS MANAGEMENT

| Secret                      | Storage           | Access method                                                                                         |
| --------------------------- | ----------------- | ----------------------------------------------------------------------------------------------------- |
| `GEMINI_API_KEY`            | Secret Manager    | Injected as env var via `--set-secrets`                                                               |
| `SECRET_KEY`                | Secret Manager    | Injected as env var via `--set-secrets`                                                               |
| `DATABASE_URL`              | Cloud Run env var | Set via `--set-env-vars` (password from Secret Manager)                                               |
| **GCP Service Credentials** | **Not needed**    | Cloud Run uses ADC automatically — the attached service account has IAM roles for STT, TTS, Vertex AI |

### IAM Roles for Cloud Run Service Account

```bash
SA_EMAIL=$(gcloud run services describe meridian-api --region=asia-south1 --format='value(spec.template.spec.serviceAccountName)')

# Grant roles
gcloud projects add-iam-policy-binding $GCP_PROJECT \
    --member="serviceAccount:$SA_EMAIL" \
    --role="roles/cloudsql.client"

gcloud projects add-iam-policy-binding $GCP_PROJECT \
    --member="serviceAccount:$SA_EMAIL" \
    --role="roles/storage.objectAdmin"

gcloud projects add-iam-policy-binding $GCP_PROJECT \
    --member="serviceAccount:$SA_EMAIL" \
    --role="roles/aiplatform.user"

gcloud projects add-iam-policy-binding $GCP_PROJECT \
    --member="serviceAccount:$SA_EMAIL" \
    --role="roles/secretmanager.secretAccessor"
```

> **Key advantage over Railway/Render:** No `GOOGLE_APPLICATION_CREDENTIALS_JSON` env var hack. Cloud Run's attached service account authenticates to STT, TTS, Gemini, and Cloud Storage automatically via ADC. Zero credential files.

### App config (simplified for GCP)

```python
# app/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str
    GEMINI_API_KEY: str
    SECRET_KEY: str
    APP_ENV: str = "production"
    DEMO_MODE: bool = True
    GCS_UPLOAD_BUCKET: str = "meridian-uploads"
    GCS_AUDIO_BUCKET: str = "meridian-audio"
    GEMINI_MODEL: str = "gemini-2.5-flash"
    EMBEDDING_MODEL: str = "models/text-embedding-004"
    STT_PROVIDER: str = "google"  # google | whisper
    CORS_ORIGINS: str = "*"

    # No GOOGLE_APPLICATION_CREDENTIALS needed — ADC handles it
```

---

## 5. CLOUD STORAGE INTEGRATION

Replace local filesystem for uploads and TTS audio with GCS:

```python
# app/utils/storage.py
from google.cloud import storage

_client = storage.Client()

async def upload_contract_file(file_bytes: bytes, contract_id: str, filename: str) -> str:
    """Upload contract PDF to GCS. Returns gs:// URI."""
    bucket = _client.bucket(settings.GCS_UPLOAD_BUCKET)
    blob = bucket.blob(f"contracts/{contract_id}/{filename}")
    blob.upload_from_string(file_bytes, content_type="application/pdf")
    return f"gs://{settings.GCS_UPLOAD_BUCKET}/contracts/{contract_id}/{filename}"

async def upload_audio(audio_bytes: bytes, key: str) -> str:
    """Upload TTS audio to GCS. Returns public URL."""
    bucket = _client.bucket(settings.GCS_AUDIO_BUCKET)
    blob = bucket.blob(f"audio/{key}.mp3")
    blob.upload_from_string(audio_bytes, content_type="audio/mpeg")
    blob.make_public()  # For demo — audio URLs served directly
    return blob.public_url

async def get_contract_file(contract_id: str, filename: str) -> bytes:
    """Download contract PDF from GCS."""
    bucket = _client.bucket(settings.GCS_UPLOAD_BUCKET)
    blob = bucket.blob(f"contracts/{contract_id}/{filename}")
    return blob.download_as_bytes()
```

---

## 6. CACHING STRATEGY

| What                    | How                                                  | TTL                       | Invalidation              |
| ----------------------- | ---------------------------------------------------- | ------------------------- | ------------------------- |
| Dashboard briefing      | `demo_cache` table (text + GCS audio URL)            | Until manual refresh      | `demo_reset.py` or manual |
| Negotiation sim results | `demo_cache` table keyed by `(clip_id, contract_id)` | Permanent for demo        | `demo_reset.py`           |
| Contract reports        | Served from DB (scored clauses)                      | Permanent until re-scored | Re-analyze endpoint       |
| Ghost PO watchlist      | `ghost_po_scores` table                              | Until recompute           | `POST /ghostpo/analyze`   |
| Vendor comparison       | `vendor_scores` + `counterfactuals` tables           | Until re-compare          | `POST /vendors/compare`   |
| TTS audio files         | Cloud Storage (`gs://meridian-audio/`)               | Permanent                 | Manual cleanup            |

**No Redis.** DB-backed caching is sufficient for demo scale.

---

## 7. LOGGING + MONITORING

### Logging (Cloud Logging — automatic)

Cloud Run sends stdout/stderr to Cloud Logging automatically. Use structured JSON logs for queryability:

```python
# app/main.py
import json, logging, sys

class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_entry = {
            "severity": record.levelname,
            "message": record.getMessage(),
            "timestamp": self.formatTime(record),
            "component": record.name,
        }
        if hasattr(record, 'extra_fields'):
            log_entry.update(record.extra_fields)
        return json.dumps(log_entry)

handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JSONFormatter())
logging.root.addHandler(handler)
logging.root.setLevel(logging.INFO)

# Usage:
def log_event(event: str, **kwargs):
    record = logging.LogRecord("meridian", logging.INFO, "", 0, event, (), None)
    record.extra_fields = kwargs
    logging.root.handle(record)

log_event("clause_scored", contract_id=cid, risk_tier="high", latency_ms=342)
```

### Health endpoint

```python
@app.get("/health")
async def health(db: AsyncSession = Depends(get_db)):
    try:
        await db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception:
        db_status = "disconnected"

    return {
        "status": "healthy" if db_status == "connected" else "degraded",
        "database": db_status,
        "version": "1.0.0",
        "environment": settings.APP_ENV,
        "demo_mode": settings.DEMO_MODE,
        "timestamp": datetime.utcnow().isoformat()
    }
```

### Monitoring

- Cloud Run built-in metrics: request count, latency p50/p99, error rate, instance count
- Custom uptime check on `/health` via Cloud Monitoring (30s interval)
- Alert policy: email on 3 consecutive health check failures
- Logs Explorer query: `resource.type="cloud_run_revision" AND severity>=ERROR`

---

## 8. OFFLINE DEMO MODE

When `DEMO_MODE=true`:

1. **Dashboard briefing:** Served from `demo_cache`, never regenerated
2. **Contract reports:** Served from pre-scored clauses, no live LLM calls
3. **Ghost PO watchlist:** Served from pre-computed `ghost_po_scores`
4. **Vendor comparison:** Pre-computed scores; only the slider recompute is live (arithmetic)
5. **Negotiation sim:** Cached contradiction result served instantly
6. **Voice queries:** Still live (STT + intent + engine read + TTS) — this is where liveness matters

### Demo Reset (runs against Cloud SQL)

```bash
# Connect to Cloud SQL via proxy
cloud-sql-proxy $GCP_PROJECT:asia-south1:meridian-db &

# Reset demo state (safe to run repeatedly)
python scripts/demo_reset.py --database-url "postgresql+asyncpg://meridian:PASSWORD@localhost:5432/meridian"

# What it does:
# 1. Truncates all tables (CASCADE)
# 2. Seeds vendors, vendor_history, purchase_orders, invoices
# 3. Seeds pre-scored contracts with clauses and risk_signals
# 4. Computes ghost_po_scores
# 5. Computes vendor_scores + counterfactuals
# 6. Generates dashboard briefing text + TTS audio → uploads to GCS
# 7. Pre-caches negotiation sim result
# 8. Verifies all demo endpoints return expected data

# Expected runtime: <30 seconds
```

---

## 9. RECOVERY STRATEGY

| Failure            | Detection              | Recovery                                                               |
| ------------------ | ---------------------- | ---------------------------------------------------------------------- |
| Container crash    | Cloud Run auto-restart | New instance in <3s (min-instances=1 keeps warm)                       |
| DB connection lost | Health check fails     | Cloud SQL auto-reconnects; app retries with backoff                    |
| Cold start latency | First request slow     | `--min-instances=1` keeps one instance warm at all times               |
| LLM API down       | 8s timeout triggers    | Serve cached/pre-computed data; show "degraded" in UI                  |
| Audio service down | TTS/STT timeout        | Text-only responses; faster-whisper fallback for STT                   |
| Full outage        | Uptime check alarm     | Run `demo_reset.py` against Cloud SQL, redeploy from Artifact Registry |

### Pre-demo checklist

```bash
# Run before every demo
python scripts/demo_reset.py --verify --database-url $DATABASE_URL
# Checks:
# ✓ Cloud SQL accessible
# ✓ All demo contracts scored
# ✓ Ghost PO scores computed
# ✓ Vendor scores present
# ✓ Dashboard briefing cached
# ✓ Negotiation sim cached
# ✓ TTS audio files accessible on GCS
# ✓ Gemini API responding
# ✓ Google STT/TTS accessible
# ✓ Cloud Run service healthy
```

---

## 10. ENVIRONMENT VARIABLES (GCP)

```bash
# .env.example (for local development with Cloud SQL Proxy)

# Database (local proxy)
DATABASE_URL=postgresql+asyncpg://meridian:PASSWORD@localhost:5432/meridian

# Gemini (API key for local; ADC for Cloud Run)
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-2.5-flash

# App
APP_ENV=development        # development | production | demo
SECRET_KEY=your-jwt-secret
CORS_ORIGINS=http://localhost:5173

# GCP Storage
GCS_UPLOAD_BUCKET=meridian-uploads
GCS_AUDIO_BUCKET=meridian-audio

# Embeddings
EMBEDDING_MODEL=models/text-embedding-004

# Voice
STT_PROVIDER=google         # google | whisper
WHISPER_MODEL_SIZE=base      # for faster-whisper fallback

# Demo mode
DEMO_MODE=false

# NOTE: GOOGLE_APPLICATION_CREDENTIALS not needed on Cloud Run (ADC).
# For local dev, run: gcloud auth application-default login
```

---

## 11. COST ESTIMATE (Hackathon)

| Service                             | Usage estimate             | Monthly cost   |
| ----------------------------------- | -------------------------- | -------------- |
| Cloud Run (1 instance, 1 vCPU, 1GB) | Always-on for demo period  | ~$15           |
| Cloud SQL (db-f1-micro)             | Postgres 16                | ~$7            |
| Cloud Storage                       | <1GB total                 | ~$0.02         |
| Gemini 2.5 Flash                    | ~1000 API calls during dev | ~$1            |
| Cloud STT                           | ~100 minutes audio         | ~$2            |
| Cloud TTS                           | ~50,000 characters         | ~$0.80         |
| **Total**                           |                            | **~$26/month** |

> With Google hackathon credits, this is effectively free.

---

---

# PART 15 — FINAL REVIEW

## Review as Google / OpenAI / Meta / Kaya AI

### Strengths (what judges will notice)

1. **"One brain" narrative is architecturally real** — `risk_signals.clause_id` FK chain is concrete, not marketing
2. **Voice is genuinely useful, not a gimmick** — same data, same citations, different modality
3. **Counterfactual slider is the "lean forward" moment** — deterministic, instant, interactive
4. **Negotiation simulator is the "clip judges rewatch"** — real-time contradiction with source citation
5. **Every AI output is explainable** — no black box scores, every number has a trail
6. **Demo reliability engineered in** — pre-cached paths for scripted beats, live only where it matters

### Weaknesses Identified + Mitigations

| Weakness                            | Risk Level | Mitigation                                                                                                                                                                          |
| ----------------------------------- | ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Clause segmentation brittleness** | High       | Rule-based segmenter may fail on non-standard contract formats. Mitigate: test on 5+ real-world contract PDFs (not just synthetic). Add "manual clause split" override in UI as P2. |
| **LLM classification consistency**  | Medium     | Gemini may classify the same clause differently across runs. Mitigate: temperature=0, strict JSON schema, 3-run stability test before demo.                                         |
| **Voice latency in live Q&A**       | Medium     | STT→intent→engine→TTS chain could exceed 5s on complex queries. Mitigate: timeout at 5s, show partial response, pre-cache common demo questions.                                    |
| **pgvector at hackathon scale**     | Low        | IVFFlat index with lists=10 on <1000 clauses is fine. Not a concern.                                                                                                                |
| **Single-container failure mode**   | Medium     | If the container crashes, everything is down. Mitigate: Railway auto-restart + pre-demo verification script.                                                                        |
| **No real auth testing**            | Low        | JWT is a placeholder. Acceptable for hackathon. Flag for post-hackathon.                                                                                                            |

### High-Impact Improvements (minimal effort)

1. **Add a "Demo Mode" badge** — small chip in the top nav showing "Demo Mode" when `DEMO_MODE=true`. Signals honesty to judges about what's pre-computed vs. live. (1 hour)

2. **Add response timing display** — show "Responded in 1.2s" under voice responses. Judges notice speed. (30 minutes)

3. **Add a "How this score was computed" expandable** on the risk score — shows the exact formula weights. Reinforces explainability. (1 hour)

4. **Add keyboard shortcut overlay** — `?` key shows shortcuts. Makes the demo feel polished. (1 hour)

5. **Pre-record a 30-second backup video** of the negotiation sim. If live demo fails, play the video with "Here's what this looks like" — never show a broken feature. (2 hours including recording)

### What NOT to add

- Don't add real auth flows — waste of demo time
- Don't add real multi-tenancy — schema supports it, enforcement is unnecessary
- Don't add more LLM calls to make things "smarter" — every additional LLM call is a reliability risk
- Don't add WebSocket for voice — SSE is sufficient and simpler
- Don't add a separate vector DB — pgvector works at this scale

---

## ENGINEERING HANDBOOK INDEX

| Doc | Contents                       | Path                                     |
| --- | ------------------------------ | ---------------------------------------- |
| 01  | Dependency Graph + Phase Plan  | `docs/01_dependency_graph_and_phases.md` |
| 02  | Ticket Breakdown (37 tickets)  | `docs/02_ticket_breakdown.md`            |
| 03  | Rehearsal Schedule + Cut-Lines | `docs/03_rehearsal_cutlines_flags.md`    |
| 04  | System Architecture + Diagrams | `docs/04_system_architecture.md`         |
| 05  | Database Design + ER Diagram   | `docs/05_database_design.md`             |
| 06  | API Specification              | `docs/06_api_specification.md`           |
| 07  | UI/UX Design (all screens)     | `docs/07_ui_ux_design.md`                |
| 08  | Design System (CSS tokens)     | `docs/08_design_system.md`               |
| 09  | Voice Experience Design        | `docs/09_voice_experience.md`            |
| 10  | AI Prompt Library (8 prompts)  | `docs/10_prompt_library.md`              |
| 11  | Dataset Design + Generation    | `docs/11_datasets.md`                    |
| 12  | Repo Structure + GitHub Config | `docs/12_repo_structure.md`              |
| 13  | Testing Strategy               | `docs/13_testing_strategy.md`            |
| 14  | Deployment + Operations        | `docs/14_deployment_and_review.md`       |
| 15  | Final Review                   | `docs/14_deployment_and_review.md`       |
