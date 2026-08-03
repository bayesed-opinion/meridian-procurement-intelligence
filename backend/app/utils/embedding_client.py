"""
T-114: text-embedding-004 client -- embedding generation + similarity search.

Embedding happens once, at ingestion time (inside contract_pipeline.py's
per-clause loop, right after risk classification) -- never re-embedded at
query time. Only a live query string gets embedded on demand, by
search_similar_clauses below, which then compares it against vectors
already sitting in Postgres via pgvector. Same reliability contract as
every other LLM-adjacent call in this codebase: 8s timeout, 1 retry, then
the caller decides the fallback (here: leave embedding_vector NULL, never
fabricate a vector).
"""

from __future__ import annotations

import uuid

import google.genai.types as genai_types
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.clause import Clause
from app.utils.llm_client import call_with_retry, get_genai_client

EMBEDDING_MODEL = "text-embedding-004"


async def embed_text(text: str, task_type: str) -> list[float]:
    """
    Embed a single piece of text. task_type must be "RETRIEVAL_DOCUMENT"
    when embedding clause text for storage, or "RETRIEVAL_QUERY" when
    embedding a search query -- text-embedding-004 optimizes the vector
    differently for each side of a search, so these are not interchangeable.

    Raises LLMCallFailed (from the shared retry helper) on failure -- never
    returns a guessed or zero vector.
    """
    client = get_genai_client()

    async def _call():
        response = await client.aio.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=text,
            config=genai_types.EmbedContentConfig(task_type=task_type),
        )
        return response.embeddings[0].values

    return await call_with_retry(_call)


async def search_similar_clauses(
    db: AsyncSession, query: str, contract_id: uuid.UUID, limit: int = 5
) -> list[Clause]:
    """
    T-114: embed `query` live (task_type="RETRIEVAL_QUERY", the query-side
    counterpart to embed_text's "RETRIEVAL_DOCUMENT" storage embeddings),
    then return the `limit` closest clauses in `contract_id` by cosine
    distance. Consumers: voice pipeline, negotiation sim.

    Only touches clauses that actually have an embedding -- a clause whose
    embed_text call failed at ingestion (embedding_vector left NULL) is
    correctly invisible to search rather than sorting arbitrarily.
    """
    query_embedding = await embed_text(query, task_type="RETRIEVAL_QUERY")

    result = await db.execute(
        select(Clause)
        .where(Clause.contract_id == contract_id, Clause.embedding_vector.is_not(None))
        .order_by(Clause.embedding_vector.cosine_distance(query_embedding))
        .limit(limit)
    )
    return result.scalars().all()
