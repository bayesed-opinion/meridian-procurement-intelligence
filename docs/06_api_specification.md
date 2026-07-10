# Meridian — API Specification
## Engineering Handbook · Part 6

---

## Base Configuration

- **Base URL:** `http://localhost:8000/api/v1`
- **Auth:** `Authorization: Bearer <jwt_token>` (all endpoints except `/health`)
- **Content-Type:** `application/json` (except `/contracts/upload` which uses `multipart/form-data`)
- **Error format:** `{"error": {"code": "ERROR_CODE", "message": "Human-readable message", "details": {}}}`

---

## 1. Health Check

### `GET /health`

| Field | Value |
|-------|-------|
| **Purpose** | Liveness + readiness probe |
| **Auth** | None |
| **Latency** | <50ms |

**Response 200:**
```json
{
  "status": "healthy",
  "database": "connected",
  "version": "1.0.0",
  "timestamp": "2026-07-15T10:00:00Z"
}
```

---

## 2. Contracts

### `POST /contracts/upload`

| Field | Value |
|-------|-------|
| **Purpose** | Upload a raw contract PDF, create DB record, trigger analysis |
| **Auth** | Bearer JWT |
| **Content-Type** | `multipart/form-data` |
| **Latency** | <500ms (async pipeline triggered) |
| **Background Tasks** | Triggers extraction → segmentation → scoring → embedding pipeline |
| **DB Writes** | INSERT `contracts` (status: processing) |
| **AI** | None (pipeline runs async) |

**Request:**
```
file: (binary PDF, max 20MB)
project_id: uuid
vendor_id: uuid
```

**Response 201:**
```json
{
  "contract_id": "uuid",
  "status": "processing",
  "message": "Contract uploaded. Analysis pipeline started."
}
```

**Errors:**
| Code | Status | Description |
|------|--------|-------------|
| `INVALID_FILE_TYPE` | 400 | Not a PDF |
| `FILE_TOO_LARGE` | 413 | Exceeds 20MB |
| `PROJECT_NOT_FOUND` | 404 | Invalid project_id |

**Validation:** File must be PDF. Max 20MB. project_id and vendor_id must exist.

---

### `GET /contracts/{contract_id}`

| Field | Value |
|-------|-------|
| **Purpose** | Fetch complete risk report for a scored contract |
| **Auth** | Bearer JWT |
| **Latency** | <200ms |
| **DB Reads** | `contracts`, `clauses`, `risk_signals` |
| **AI** | None |

**Response 200:**
```json
{
  "contract_id": "uuid",
  "filename": "vendor_agreement_2026.pdf",
  "status": "scored",
  "overall_risk_score": 72,
  "top_drivers": [
    {"clause_id": "uuid", "category": "liability", "risk_tier": "high", "summary": "Uncapped liability exposure"}
  ],
  "clauses": [
    {
      "clause_id": "uuid",
      "section_number": "4.2",
      "page": 3,
      "text": "Payment shall be made within...",
      "category": "payment_terms",
      "risk_tier": "medium",
      "explanation": "Payment terms are aggressive at net-15...",
      "confidence": "high"
    }
  ],
  "scored_at": "2026-07-15T10:05:00Z"
}
```

**Errors:**
| Code | Status | Description |
|------|--------|-------------|
| `CONTRACT_NOT_FOUND` | 404 | Invalid contract_id |
| `STILL_PROCESSING` | 202 | Analysis not yet complete (returns current stage) |

---

### `GET /contracts/{contract_id}/status`

| Field | Value |
|-------|-------|
| **Purpose** | Poll or SSE for analysis progress |
| **Auth** | Bearer JWT |
| **Latency** | <100ms |

**Response 200:**
```json
{
  "contract_id": "uuid",
  "status": "scoring",
  "stage": "scoring",
  "progress": {
    "total_clauses": 24,
    "scored_clauses": 18,
    "current_stage": "Scoring risk for clause 19/24"
  }
}
```

---

## 3. Ghost PO

### `POST /ghostpo/analyze`

| Field | Value |
|-------|-------|
| **Purpose** | Recompute watchlist for a project |
| **Auth** | Bearer JWT |
| **Latency** | <1s |
| **DB Reads** | `purchase_orders`, `risk_signals`, `vendor_history` |
| **DB Writes** | `ghost_po_scores`, `audit_logs` |
| **AI** | None (rule-weighted) |

**Request:**
```json
{ "project_id": "uuid" }
```

**Response 200:**
```json
{
  "watchlist": [
    {
      "po_id": "uuid",
      "risk_score": 82,
      "vendor_name": "BuildCorp Ltd",
      "signals": [
        {"type": "late_delivery", "description": "Vendor has 34% late-delivery rate", "weight": 0.3},
        {"type": "contract_risk", "description": "Clause 4.2 has uncapped liability", "clause_id": "uuid", "weight": 0.25}
      ]
    }
  ],
  "computed_at": "2026-07-15T10:10:00Z"
}
```

### `GET /ghostpo/watchlist`

| Field | Value |
|-------|-------|
| **Purpose** | Fetch cached watchlist |
| **Latency** | <200ms |
| **DB Reads** | `ghost_po_scores` |

**Response 200:** Same format as `/ghostpo/analyze` response, from cache.

---

## 4. Vendors

### `POST /vendors/compare`

| Field | Value |
|-------|-------|
| **Purpose** | Score and rank vendors for a tender |
| **Auth** | Bearer JWT |
| **Latency** | 3–8s (LLM grading per criterion) |
| **DB Writes** | `vendor_scores`, `counterfactuals`, `audit_logs` |
| **AI** | Gemini 2.5 Flash per-criterion grading |

**Request:**
```json
{
  "tender_id": "uuid",
  "vendor_ids": ["uuid", "uuid", "uuid"],
  "criteria_weights": {
    "delivery_reliability": 1.0,
    "pricing": 1.0,
    "quality_history": 1.0,
    "contract_terms": 1.0,
    "financial_stability": 1.0
  }
}
```

**Response 200:**
```json
{
  "ranking": [
    {
      "vendor_id": "uuid",
      "vendor_name": "BuildCorp Ltd",
      "total_score": 7.4,
      "criteria_scores": [
        {"criterion": "delivery_reliability", "score": 1.8, "reasoning": "94% on-time rate", "cited_clause_id": null},
        {"criterion": "contract_terms", "score": 0.6, "reasoning": "Uncapped liability in clause 4.2", "cited_clause_id": "uuid"}
      ]
    }
  ],
  "counterfactual": {
    "winning_vendor_id": "uuid",
    "runner_up_id": "uuid",
    "flipping_criterion": "contract_terms",
    "required_delta": 0.4,
    "explanation": "Vendor B would outrank Vendor A if contract_terms scored 0.4 points higher"
  }
}
```

### `GET /vendors/counterfactual?tender_id={uuid}`

| Field | Value |
|-------|-------|
| **Purpose** | Fetch cached flip-condition |
| **Latency** | <300ms |
| **AI** | None (rule-based arithmetic) |

### `POST /vendors/counterfactual/recompute`

| Field | Value |
|-------|-------|
| **Purpose** | Live slider recompute — accepts modified weights/scores, returns new ranking |
| **Latency** | <300ms |
| **AI** | None (arithmetic) |

**Request:**
```json
{
  "tender_id": "uuid",
  "adjusted_scores": {
    "vendor_id": {"criterion": "delivery_reliability", "new_score": 2.0}
  }
}
```

---

## 5. Voice

### `POST /voice/query`

| Field | Value |
|-------|-------|
| **Purpose** | Universal voice intent router — STT → intent → engine → TTS |
| **Auth** | Bearer JWT |
| **Latency** | 2–5s (streamed) |
| **DB Writes** | `voice_sessions`, `audit_logs` |
| **AI** | STT + intent classification (Gemini) + response generation (Gemini) + TTS |

**Request:**
```
Content-Type: multipart/form-data
audio: (binary, webm/wav)
context_type: "dashboard" | "contract" | "vendor" | "ghostpo" | "negotiation_sim"
context_id: uuid (nullable — not needed for dashboard)
```

**Response 200:**
```json
{
  "transcript": "Any risky clauses in this contract?",
  "intent": "find-risk",
  "response_text": "This contract has 3 high-risk clauses. The most critical is Clause 4.2...",
  "audio_url": "/media/voice/response_abc123.mp3",
  "citations": [
    {"type": "clause", "id": "uuid", "label": "Clause 4.2", "page": 3}
  ],
  "confidence": "high"
}
```

**Supported intents:**
| Intent | Description | Routes to |
|--------|-------------|-----------|
| `summarize` | "Summarize this contract" | Risk engine summary |
| `find-risk` | "Any risky clauses?" | Risk engine report |
| `compare-vendors` | "Why did vendor B lose?" | Vendor engine comparison |
| `explain-clause` | "Explain clause 4.2" | Clause lookup + pgvector |
| `what-needs-attention` | "What needs attention today?" | Ghost PO watchlist |

---

## 6. Negotiation Simulator

### `POST /negotiation-sim/run`

| Field | Value |
|-------|-------|
| **Purpose** | Run contradiction detection on scripted vendor audio |
| **Auth** | Bearer JWT |
| **Latency** | <4s (pre-cacheable) |
| **DB Reads** | `clauses` (embedding search) |
| **DB Writes** | `voice_sessions`, `audit_logs` |
| **AI** | STT + statement extraction (Gemini) + contradiction check (Gemini) |

**Request:**
```json
{
  "audio_clip_id": "scripted_vendor_call_01",
  "contract_id": "uuid"
}
```

**Response 200:**
```json
{
  "transcript": "We agreed on 30 days net payment terms.",
  "contradictions": [
    {
      "claim": "30 days net payment",
      "actual_clause": {"clause_id": "uuid", "section": "4.2", "text": "Payment within 15 calendar days"},
      "explanation": "Vendor claims 30-day terms but Clause 4.2 specifies 15 days",
      "severity": "high"
    }
  ],
  "cached": false
}
```

---

## 7. Collusion

### `POST /collusion/analyze`

| Field | Value |
|-------|-------|
| **Purpose** | Run collusion detection on bid dataset |
| **Auth** | Bearer JWT |
| **Latency** | 1–3s |
| **AI** | None (rule-weighted + Louvain) |

**Request:**
```json
{ "tender_id": "uuid" }
```

**Response 200:**
```json
{
  "clusters": [
    {"cluster_id": 0, "vendor_ids": ["uuid", "uuid"], "confidence": 0.87},
    {"cluster_id": 1, "vendor_ids": ["uuid", "uuid", "uuid"], "confidence": 0.92}
  ],
  "edges": [
    {"vendor_a_id": "uuid", "vendor_b_id": "uuid", "signal_type": "shared_ip", "strength": 0.95}
  ]
}
```

---

## 8. Dashboard

### `GET /dashboard`

| Field | Value |
|-------|-------|
| **Purpose** | Aggregated summary + cached briefing |
| **Auth** | Bearer JWT |
| **Latency** | <300ms (cached) |
| **DB Reads** | `ghost_po_scores`, `risk_signals`, `contracts`, `demo_cache` |
| **AI** | None if cached |

**Response 200:**
```json
{
  "cards": {
    "contracts_pending": 2,
    "po_watchlist_count": 5,
    "vendor_decisions_pending": 1,
    "high_risk_signals": 8
  },
  "briefing": {
    "text": "Good morning. Three purchase orders need attention today...",
    "audio_url": "/media/briefing/morning_2026-07-15.mp3",
    "generated_at": "2026-07-15T06:00:00Z"
  }
}
```

---

## 9. Audit Trail

### `GET /audit/{entity_type}/{entity_id}`

| Field | Value |
|-------|-------|
| **Purpose** | Full cited history for any entity |
| **Auth** | Bearer JWT |
| **Latency** | <300ms |
| **DB Reads** | `audit_logs` |

**Response 200:**
```json
{
  "events": [
    {
      "id": "uuid",
      "action": "clause_classified",
      "actor": "ai",
      "reasoning": "Classified as high-risk due to uncapped liability language",
      "citations": [{"type": "clause", "id": "uuid", "section": "4.2"}],
      "timestamp": "2026-07-15T10:05:00Z"
    }
  ],
  "total": 12,
  "page": 1
}
```

**Query params:** `?page=1&limit=50&action_filter=clause_classified`
