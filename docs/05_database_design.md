# Meridian — Database Design
## Engineering Handbook · Part 5

---

## 1. ER DIAGRAM

```mermaid
erDiagram
    users ||--o{ voice_sessions : "has"
    projects ||--o{ contracts : "contains"
    projects ||--o{ purchase_orders : "contains"
    projects ||--o{ tenders : "contains"
    vendors ||--o{ contracts : "assigned_to"
    vendors ||--o{ purchase_orders : "fulfills"
    vendors ||--o{ vendor_history : "has"
    vendors ||--o{ vendor_scores : "evaluated_in"
    contracts ||--o{ clauses : "segmented_into"
    contracts ||--o{ risk_signals : "generates"
    clauses ||--o{ risk_signals : "sources"
    purchase_orders ||--o{ invoices : "billed_by"
    purchase_orders ||--o{ ghost_po_scores : "scored"
    tenders ||--o{ vendor_scores : "evaluated_for"
    tenders ||--o{ counterfactuals : "compared_in"
    tenders ||--o{ collusion_signals : "analyzed_in"

    users {
        uuid id PK
        varchar name
        varchar email UK
        varchar role
        timestamp created_at
    }

    projects {
        uuid id PK
        varchar name
        uuid org_id
        timestamp created_at
    }

    contracts {
        uuid id PK
        uuid project_id FK
        uuid vendor_id FK
        varchar filename
        varchar file_path
        varchar status
        float overall_risk_score
        jsonb top_drivers
        timestamp uploaded_at
        text raw_text_ref
    }

    clauses {
        uuid id PK
        uuid contract_id FK
        varchar section_number
        int page
        text text_content
        varchar category
        varchar risk_tier
        text explanation
        varchar confidence
        vector embedding_vector
        varchar llm_model_version
    }

    tenders {
        uuid id PK
        uuid project_id FK
        varchar name
        varchar status
        timestamp created_at
    }

    purchase_orders {
        uuid id PK
        uuid project_id FK
        uuid vendor_id FK
        varchar category
        decimal value
        date order_date
        date expected_delivery_date
        varchar status
    }

    invoices {
        uuid id PK
        uuid po_id FK
        decimal amount
        timestamp submitted_at
        boolean matched
    }

    vendors {
        uuid id PK
        varchar name
        text registration_address
        varchar bank_account_ref
        jsonb contact_info
    }

    vendor_history {
        uuid id PK
        uuid vendor_id FK
        varchar category
        float late_delivery_rate
        int dispute_count
        decimal avg_order_value
        float price_volatility_index
    }

    risk_signals {
        uuid id PK
        varchar source_type
        uuid clause_id FK "nullable"
        uuid vendor_history_id FK "nullable"
        uuid po_id FK "nullable"
        uuid vendor_id FK "nullable"
        uuid contract_id FK "nullable"
        varchar signal_type
        varchar severity
        text description
        timestamp created_at
    }

    ghost_po_scores {
        uuid id PK
        uuid po_id FK
        float risk_score
        jsonb driving_signals
        timestamp computed_at
    }

    vendor_scores {
        uuid id PK
        uuid vendor_id FK
        uuid tender_id FK
        varchar criterion
        float score
        text reasoning
        uuid cited_clause_id FK "nullable"
    }

    counterfactuals {
        uuid id PK
        uuid tender_id FK
        uuid winning_vendor_id FK
        uuid losing_vendor_id FK
        varchar flipping_criterion
        float required_delta
        timestamp generated_at
    }

    collusion_signals {
        uuid id PK
        uuid vendor_a_id FK
        uuid vendor_b_id FK
        varchar signal_type
        float strength
        uuid tender_id FK
    }

    voice_sessions {
        uuid id PK
        uuid user_id FK
        varchar context_type
        uuid context_id "nullable"
        text transcript
        varchar intent
        text response_text
        varchar audio_ref
        jsonb cited_entities
        timestamp started_at
        timestamp ended_at
    }

    audit_logs {
        uuid id PK
        varchar entity_type
        uuid entity_id
        varchar action
        varchar actor
        text reasoning
        jsonb citations
        timestamp created_at
    }

    demo_cache {
        uuid id PK
        varchar cache_key UK
        varchar cache_type
        jsonb response_data
        varchar audio_path
        timestamp generated_at
        timestamp expires_at
    }
```

---

## 2. SCHEMA CHANGES FROM BLUEPRINT

| Change | Rationale |
|--------|-----------|
| Added `tenders` table | Referenced by `vendor_scores`, `counterfactuals`, `collusion_signals` but missing from original schema |
| Added `demo_cache` table | Explicit cache storage for pre-computed demo outputs (briefing, negotiation sim) |
| Added `contracts.file_path` | Store uploaded file location |
| Added `contracts.top_drivers` (JSONB) | Cache top 3 risk drivers for fast dashboard reads |
| Changed `risk_signals.source_id` → typed nullable FKs | Replaced polymorphic `source_id` with `clause_id`, `vendor_history_id`, `po_id` for FK enforcement |
| Specified `embedding_vector VECTOR(768)` | text-embedding-004 dimension |
| Renamed `clauses.text` → `clauses.text_content` | `text` is a reserved word in some SQL contexts |

---

## 3. INDEX STRATEGY

```sql
-- Performance-critical queries
CREATE INDEX idx_clauses_contract_id ON clauses(contract_id);
CREATE INDEX idx_clauses_risk_tier ON clauses(risk_tier);
CREATE INDEX idx_risk_signals_vendor_id ON risk_signals(vendor_id);
CREATE INDEX idx_risk_signals_contract_id ON risk_signals(contract_id);
CREATE INDEX idx_risk_signals_source_type ON risk_signals(source_type);
CREATE INDEX idx_ghost_po_scores_po_id ON ghost_po_scores(po_id);
CREATE INDEX idx_ghost_po_scores_risk ON ghost_po_scores(risk_score DESC);
CREATE INDEX idx_vendor_scores_tender ON vendor_scores(tender_id, vendor_id);
CREATE INDEX idx_vendor_scores_clause ON vendor_scores(cited_clause_id) WHERE cited_clause_id IS NOT NULL;
CREATE INDEX idx_audit_logs_entity ON audit_logs(entity_type, entity_id);
CREATE INDEX idx_audit_logs_time ON audit_logs(created_at DESC);
CREATE INDEX idx_voice_sessions_user ON voice_sessions(user_id, started_at DESC);
CREATE INDEX idx_contracts_status ON contracts(status);
CREATE INDEX idx_contracts_project ON contracts(project_id);
CREATE INDEX idx_purchase_orders_vendor ON purchase_orders(vendor_id);
CREATE INDEX idx_collusion_signals_tender ON collusion_signals(tender_id);
CREATE INDEX idx_demo_cache_key ON demo_cache(cache_key);

-- Vector similarity search (IVFFlat for hackathon scale)
CREATE INDEX idx_clauses_embedding ON clauses
    USING ivfflat (embedding_vector vector_cosine_ops)
    WITH (lists = 10);
```

---

## 4. CONSTRAINTS

```sql
-- Enums
CREATE TYPE contract_status AS ENUM ('uploading', 'processing', 'extracting', 'segmenting', 'scoring', 'scored', 'error');
CREATE TYPE risk_tier AS ENUM ('low', 'medium', 'high', 'unscored');
CREATE TYPE confidence_level AS ENUM ('low', 'medium', 'high');
CREATE TYPE risk_source_type AS ENUM ('clause', 'vendor_history', 'po');
CREATE TYPE severity_level AS ENUM ('low', 'medium', 'high', 'critical');
CREATE TYPE actor_type AS ENUM ('user', 'ai');
CREATE TYPE voice_context AS ENUM ('dashboard', 'contract', 'vendor', 'negotiation_sim', 'ghostpo', 'audit');

-- Check constraints
ALTER TABLE clauses ADD CONSTRAINT chk_clause_page CHECK (page > 0);
ALTER TABLE vendor_scores ADD CONSTRAINT chk_score_range CHECK (score >= 0 AND score <= 2);
ALTER TABLE ghost_po_scores ADD CONSTRAINT chk_risk_range CHECK (risk_score >= 0 AND risk_score <= 100);
ALTER TABLE contracts ADD CONSTRAINT chk_overall_risk CHECK (overall_risk_score >= 0 AND overall_risk_score <= 100);
ALTER TABLE collusion_signals ADD CONSTRAINT chk_strength CHECK (strength >= 0 AND strength <= 1);
ALTER TABLE counterfactuals ADD CONSTRAINT chk_different_vendors CHECK (winning_vendor_id != losing_vendor_id);

-- Unique constraints
ALTER TABLE risk_signals ADD CONSTRAINT uq_risk_signal UNIQUE (source_type, clause_id, vendor_history_id, po_id);
ALTER TABLE vendor_scores ADD CONSTRAINT uq_vendor_criterion UNIQUE (vendor_id, tender_id, criterion);
ALTER TABLE ghost_po_scores ADD CONSTRAINT uq_ghost_po UNIQUE (po_id, computed_at);
```

---

## 5. AUDIT STRATEGY

Every engine writes to `audit_logs` immediately after completing its operation:

| Engine | entity_type | action | What's logged |
|--------|-------------|--------|---------------|
| Risk Engine | `contract` | `risk_scored` | Overall score, clause count, high-risk count |
| Risk Engine | `clause` | `clause_classified` | Risk tier, category, confidence |
| Ghost PO Engine | `purchase_order` | `ghost_po_scored` | Risk score, driving signals |
| Vendor Engine | `vendor` | `vendor_scored` | Per-criterion scores, cited clauses |
| Counterfactual | `tender` | `counterfactual_generated` | Flipping criterion, delta |
| Collusion | `tender` | `collusion_analyzed` | Cluster count, edge count |
| Voice Pipeline | `voice_session` | `voice_query_processed` | Intent, transcript, citations |
| Negotiation Sim | `contract` | `contradiction_detected` | Claim, clause, contradiction details |

**Implementation pattern:**
```python
async def log_audit(db, entity_type: str, entity_id: uuid, action: str,
                    actor: str, reasoning: str, citations: list):
    audit = AuditLog(
        entity_type=entity_type, entity_id=entity_id,
        action=action, actor=actor,
        reasoning=reasoning, citations=citations,
        created_at=datetime.utcnow()
    )
    db.add(audit)
    await db.flush()  # Don't commit separately — let the engine's transaction handle it
```

---

## 6. EMBEDDING STRATEGY

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Model | text-embedding-004 | Native Gemini pairing, 768 dimensions |
| When to embed | At ingestion time (post-segmentation) | Never re-embed at query time |
| Storage | `clauses.embedding_vector VECTOR(768)` in pgvector | Single DB, no separate vector store |
| Index type | IVFFlat (lists=10) | Sufficient for <10K clauses; HNSW adds build-time complexity for no demo benefit |
| Distance metric | Cosine similarity | Standard for text embeddings |
| Query pattern | `ORDER BY embedding_vector <=> query_vector LIMIT 5` | Top-5 retrieval for voice Q&A and negotiation sim |

**Embedding pipeline:**
```python
async def embed_clause(clause_text: str) -> list[float]:
    response = await embedding_client.embed_content(
        model="models/text-embedding-004",
        content=clause_text,
        task_type="RETRIEVAL_DOCUMENT"
    )
    return response.embedding  # 768-dim vector

async def search_similar_clauses(query: str, contract_id: uuid, limit: int = 5):
    query_embedding = await embed_clause(query)  # task_type="RETRIEVAL_QUERY"
    return await db.execute(
        select(Clause)
        .where(Clause.contract_id == contract_id)
        .order_by(Clause.embedding_vector.cosine_distance(query_embedding))
        .limit(limit)
    )
```
