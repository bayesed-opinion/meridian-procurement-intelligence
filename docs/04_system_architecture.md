# Meridian — System Architecture
## Engineering Handbook · Part 4

---

## 1. ARCHITECTURE REVIEW — FINDINGS

### ✅ Preserved (sound decisions)
- **Monolith over microservices** — correct for 3-week, 3–4 person build
- **Postgres + pgvector** — single DB for relational + vector, eliminates Neo4j/ChromaDB surface area
- **Pre-cached demo paths** — highest-leverage reliability decision
- **Rule-weighted engines** (Ghost PO, Counterfactual, Collusion) — deterministic, explainable, no training data risk
- **Single `/voice/query` endpoint** — one assistant, not five mic buttons

### ⚠️ Issues Found + Fixes

| Issue | Risk | Fix |
|-------|------|-----|
| **Race condition: concurrent contract analysis** | Two uploads for same vendor could write conflicting `risk_signals` | Add `SELECT ... FOR UPDATE` on `contracts` row during analysis. Use DB-level `UNIQUE(contract_id, clause_id)` on `risk_signals` |
| **Missing `tenders` table** | `vendor_scores`, `counterfactuals`, `collusion_signals` reference `tender_id` but no `tenders` table exists | Add `tenders` table (id, project_id, name, status, created_at) |
| **Polymorphic `source_id` on risk_signals** | No FK enforcement possible, query complexity | Add nullable typed FKs: `clause_id`, `vendor_history_id`, `po_id` instead. Keep `source_type` as discriminator |
| **No file storage strategy** | Blueprint says "store raw file" but no storage path defined | Use local filesystem in dev (`/uploads/{contract_id}/`), S3-compatible in prod. Store path in `contracts.file_path` |
| **Background task reliability** | `BackgroundTasks` loses jobs on process restart | Use `BackgroundTasks` for hackathon (simpler), but add `contracts.status` state machine with `failed` state so retries are possible |
| **No WebSocket for progress** | Polling for contract analysis progress wastes requests | Use SSE (Server-Sent Events) via FastAPI's `StreamingResponse` — simpler than WebSocket, sufficient for progress updates |
| **Embedding dimension not specified** | `text-embedding-004` outputs 768-dim vectors; pgvector needs to know | Define `embedding_vector VECTOR(768)` explicitly |

---

## 2. HIGH-LEVEL SYSTEM ARCHITECTURE

```mermaid
graph TB
    subgraph "Client Layer"
        FE["React + Tailwind SPA"]
        MIC["Browser Microphone API"]
    end

    subgraph "API Gateway"
        FASTAPI["FastAPI Monolith"]
        AUTH["JWT Auth Middleware"]
        CORS["CORS Middleware"]
    end

    subgraph "API Routes"
        R_CONTRACTS["/contracts/*"]
        R_GHOSTPO["/ghostpo/*"]
        R_VENDORS["/vendors/*"]
        R_VOICE["/voice/*"]
        R_NEGSIM["/negotiation-sim/*"]
        R_COLLUSION["/collusion/*"]
        R_AUDIT["/audit/*"]
        R_DASHBOARD["/dashboard"]
        R_HEALTH["/health"]
    end

    subgraph "AI Engines"
        RISK["Risk Engine"]
        GHOSTPO["Ghost PO Engine"]
        VENDOR["Vendor Scoring Engine"]
        COUNTER["Counterfactual Engine"]
        COLLUSION["Collusion Engine"]
        NEGSIM["Negotiation Engine"]
    end

    subgraph "Voice Services"
        STT["Google Cloud STT"]
        TTS["Google Cloud TTS"]
        INTENT["Intent Router (LLM)"]
        WHISPER["faster-whisper (fallback)"]
    end

    subgraph "Document Pipeline"
        EXTRACT["PyMuPDF Extractor"]
        OCR["Tesseract OCR"]
        SEGMENT["Clause Segmenter"]
        EMBED["Embedding Generator"]
    end

    subgraph "Data Layer"
        PG["PostgreSQL + pgvector"]
        FS["File Storage (local/S3)"]
        CACHE["Response Cache (DB-backed)"]
    end

    subgraph "External APIs"
        GEMINI["Gemini 2.5 Flash"]
        EMBED_API["text-embedding-004"]
        GSTT["Google Cloud Speech API"]
        GTTS["Google Cloud TTS API"]
    end

    FE --> FASTAPI
    MIC --> FE
    FASTAPI --> AUTH --> CORS

    FASTAPI --> R_CONTRACTS & R_GHOSTPO & R_VENDORS & R_VOICE & R_NEGSIM & R_COLLUSION & R_AUDIT & R_DASHBOARD & R_HEALTH

    R_CONTRACTS --> EXTRACT --> SEGMENT --> RISK
    EXTRACT --> OCR
    RISK --> EMBED
    R_GHOSTPO --> GHOSTPO
    R_VENDORS --> VENDOR --> COUNTER
    R_VOICE --> STT --> INTENT
    INTENT --> RISK & GHOSTPO & VENDOR
    INTENT --> TTS
    R_NEGSIM --> NEGSIM
    R_COLLUSION --> COLLUSION

    RISK & GHOSTPO & VENDOR & COUNTER & COLLUSION & NEGSIM --> PG
    EXTRACT --> FS
    RISK --> GEMINI
    VENDOR --> GEMINI
    NEGSIM --> GEMINI
    INTENT --> GEMINI
    EMBED --> EMBED_API
    STT --> GSTT
    TTS --> GTTS
    STT -.-> WHISPER
```

---

## 3. REQUEST LIFECYCLE

```mermaid
sequenceDiagram
    participant U as User (Browser)
    participant F as FastAPI
    participant W as Background Worker
    participant G as Gemini 2.5 Flash
    participant E as text-embedding-004
    participant DB as PostgreSQL

    Note over U,DB: Contract Upload + Analysis Flow

    U->>F: POST /contracts/upload (PDF file)
    F->>DB: INSERT contracts (status: uploading)
    F->>F: Validate file type
    F->>F: Store file to /uploads/{id}/
    F->>DB: UPDATE contracts (status: processing)
    F-->>U: {contract_id, status: processing}
    F->>W: Trigger background analysis

    W->>W: PyMuPDF extract text (OCR fallback)
    W->>DB: UPDATE contracts (stage: extracting → segmenting)
    W->>W: Rule-based clause segmentation
    W->>DB: INSERT clauses (batch)

    loop For each clause
        W->>G: Few-shot risk classification
        G-->>W: {risk_tier, explanation, confidence, category}
        W->>DB: UPDATE clause (risk_tier, explanation)
        W->>E: Generate embedding
        E-->>W: vector[768]
        W->>DB: UPDATE clause (embedding_vector)
    end

    W->>DB: INSERT risk_signals (for high/medium clauses)
    W->>W: Compute rollup score
    W->>DB: UPDATE contracts (overall_risk_score, status: scored)
    W->>DB: INSERT audit_logs

    U->>F: GET /contracts/{id} (polling or SSE)
    F->>DB: SELECT contract + clauses + risk_signals
    F-->>U: {overall_score, clauses[], top_drivers[]}
```

---

## 4. VOICE PIPELINE ARCHITECTURE

```mermaid
sequenceDiagram
    participant U as User (Mic)
    participant FE as Frontend
    participant API as /voice/query
    participant STT as Google STT
    participant LLM as Gemini (Intent)
    participant ENG as Target Engine
    participant TTS as Google TTS
    participant DB as PostgreSQL

    U->>FE: Speaks query
    FE->>FE: Capture audio (MediaRecorder API)
    FE->>API: POST {audio_blob, context_type, context_id}
    API->>STT: Audio → transcript
    STT-->>API: {transcript, partial_results[]}
    API-->>FE: SSE: partial transcript (streaming)

    API->>LLM: Classify intent (transcript + context)
    LLM-->>API: {intent, entities}

    alt intent = find-risk
        API->>ENG: risk_engine.get_report(contract_id)
    else intent = what-needs-attention
        API->>ENG: ghostpo_engine.get_watchlist()
    else intent = compare-vendors
        API->>ENG: vendor_engine.get_comparison(tender_id)
    else intent = explain-clause
        API->>DB: Vector similarity search on clauses
    else intent = summarize
        API->>ENG: risk_engine.get_summary(contract_id)
    end

    ENG-->>API: {data, citations[]}
    API->>LLM: Generate response text (grounded in data + citations)
    LLM-->>API: {response_text, cited_entities[]}
    API->>TTS: Synthesize audio
    TTS-->>API: audio_bytes (streamed)
    API-->>FE: {response_text, audio_url, citations[]}

    FE->>FE: Play audio + highlight cited entities
    API->>DB: INSERT voice_sessions
    API->>DB: INSERT audit_logs
```

---

## 5. GHOST PO REASONING FLOW

```mermaid
flowchart TD
    A["Input: Open PO Record"] --> B["Lookup vendor_id"]
    B --> C["Query vendor_history for vendor"]
    B --> D["Query risk_signals WHERE vendor_id = X"]

    C --> E["Score Components"]
    D --> E

    E --> E1["late_delivery_rate × weight_1"]
    E --> E2["dispute_count × weight_2"]
    E --> E3["price_volatility × weight_3"]
    E --> E4["order_size_deviation × weight_4"]
    E --> E5["contract_risk_boost (from risk_signals) × weight_5"]

    E1 & E2 & E3 & E4 & E5 --> F["Weighted Sum → risk_score (0-100)"]

    F --> G["Build driving_signals JSON"]
    G --> H{"risk_score > threshold?"}
    H -->|Yes| I["Add to watchlist"]
    H -->|No| J["Mark as low-risk"]

    I --> K["Write ghost_po_scores"]
    J --> K
    K --> L["Write audit_logs"]

    style E5 fill:#e74c3c,stroke:#c0392b,color:#fff
```

> The red node (`contract_risk_boost`) is the Part 4 connective tissue — this is where a flagged contract clause directly elevates a PO's risk score.

---

## 6. VENDOR SCORING + COUNTERFACTUAL FLOW

```mermaid
flowchart TD
    A["Input: tender_id + vendor_ids[]"] --> B["For each vendor"]

    B --> C["For each rubric criterion"]
    C --> D["LLM grades vendor (0-2) with few-shot prompt"]
    D --> E["Include clause citations where relevant"]
    E --> F["Write vendor_scores (vendor_id, criterion, score, reasoning, cited_clause_id)"]

    F --> G["Compute weighted total per vendor"]
    G --> H["Rank vendors"]

    H --> I["Counterfactual Engine"]
    I --> I1["For each criterion of runner-up"]
    I1 --> I2["Solve: min delta to flip ranking"]
    I2 --> I3["Write counterfactuals (flipping_criterion, required_delta)"]

    I3 --> J["Return: ranking[] + counterfactual explanation"]
    J --> K["Write audit_logs"]

    subgraph "Client-Side Slider"
        S1["User adjusts criterion weight/score"] --> S2["Recompute ranking (arithmetic only)"]
        S2 --> S3["Animate vendor card re-order"]
    end
```

---

## 7. NEGOTIATION SIMULATOR FLOW

```mermaid
sequenceDiagram
    participant U as User
    participant FE as Frontend
    participant API as /negotiation-sim/run
    participant STT as Google STT
    participant LLM as Gemini
    participant DB as PostgreSQL (pgvector)
    participant TTS as Google TTS

    U->>FE: Click "Start Simulation"
    FE->>FE: Play scripted vendor audio clip
    FE->>FE: Show waveform animation

    FE->>API: POST {audio_clip_id, contract_id}

    Note over API: Check cache first
    alt Cached result exists
        API->>DB: Fetch cached result
        DB-->>API: {transcript, contradictions[]}
    else Not cached
        API->>STT: Vendor audio → transcript
        STT-->>API: "We agreed to 30 days net payment"

        API->>LLM: Extract factual claims from transcript
        LLM-->>API: [{claim: "30 days", type: "payment_term"}]

        API->>DB: Vector similarity search on contract clauses
        DB-->>API: Top-3 matching clauses

        API->>LLM: Contradiction check (claim vs clause)
        LLM-->>API: {contradiction: true, explanation: "Clause 4.2 specifies 15 days"}
    end

    API->>DB: Write voice_sessions + audit_logs
    API-->>FE: {transcript, contradictions[], clause_citations[]}

    FE->>FE: Stream transcript text
    FE->>FE: Slide in contradiction alert card (red)
    FE->>TTS: Synthesize explanation
    TTS-->>FE: Audio
    FE->>FE: Play TTS explanation + highlight cited clause
```

---

## 8. DATA FLOW SUMMARY

| Data | Written by | Read by | Storage |
|------|-----------|---------|---------|
| Raw contract file | Upload endpoint | Extraction pipeline | Filesystem |
| Extracted text | Extraction pipeline | Segmentation | `contracts.raw_text_ref` |
| Clauses + embeddings | Segmentation + Embedding gen | Risk engine, Voice Q&A, Negotiation sim | `clauses` (pgvector) |
| Risk signals | Risk engine | Ghost PO, Vendor scoring, Voice | `risk_signals` |
| Ghost PO scores | Ghost PO engine | Dashboard, Voice briefing | `ghost_po_scores` |
| Vendor scores | Vendor scoring engine | Counterfactual engine, Voice | `vendor_scores` |
| Counterfactuals | Counterfactual engine | Frontend slider, Voice | `counterfactuals` |
| Collusion signals | Collusion engine | D3 graph UI | `collusion_signals` |
| Voice sessions | Voice pipeline | Audit trail | `voice_sessions` |
| Audit logs | Every engine | Audit trail screen | `audit_logs` |
| Cached briefing | Briefing generator | Dashboard | `demo_cache` table |

---

## 9. DEPLOYMENT ARCHITECTURE

```mermaid
graph LR
    subgraph "Single Container (Docker)"
        APP["FastAPI + Uvicorn"]
        WORKER["Background Workers"]
    end

    subgraph "Managed Services"
        PG["PostgreSQL (Railway/Render addon)"]
    end

    subgraph "External APIs"
        GCP["Google Cloud (STT + TTS)"]
        GEMINI["Gemini API"]
    end

    subgraph "File Storage"
        LOCAL["Container filesystem (demo)"]
    end

    APP --> PG
    WORKER --> PG
    APP --> GCP
    APP --> GEMINI
    WORKER --> GEMINI
    APP --> LOCAL
```

**Key deployment decisions:**
- Single Docker container with `uvicorn` running the FastAPI app
- Background workers run in-process via `BackgroundTasks` (not Celery — reduces infra)
- Postgres provided as managed addon by deployment platform
- File storage is container-local for demo (acceptable — files are seeded by `demo_reset.py`)
- All secrets via environment variables (see Part 12)
