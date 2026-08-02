"""T-104/T-105/T-111/T-112/T-113/T-114: background-task entry points for the full
extraction -> segmentation -> risk-scoring -> rollup chain. Extraction runs
after POST /contracts/upload returns (FastAPI BackgroundTasks -- see
app/api/contracts.py), and each stage chains directly into the next on
success -- there's no separate POST /contracts/analyze trigger yet (that's
T-115, still unbuilt), so for now this file *is* the whole pipeline, one
stage at a time, in the same auto-chain style T-104 established.

Each run_* function opens its own DB session rather than reusing the
request's, since by the time these run the original request has already
returned and its session is closed.

Every stage before the last one leaves contract.status at its OWN stage's
name on success (extracting -> segmenting -> scoring) and lets the next
stage's function advance it further -- T-112's run_rollup_scoring is the
first stage to break that pattern, since it's the last stage in the chain
today: it advances status to the terminal "scored" rather than stopping at
its own name. Whoever eventually builds T-115's real async orchestration
should treat "scored" (and "error") as the pipeline's terminal states.
"""

import logging
import uuid

from sqlalchemy import select

from app.database import async_session
from app.engines.risk_engine import (
    build_risk_signal_fields,
    compute_overall_score,
    get_top_drivers,
    score_clause,
)
from app.models.clause import Clause, ConfidenceLevel, RiskTier
from app.models.contract import Contract, ContractStatus
from app.models.risk_signal import RiskSignal, RiskSourceType, SeverityLevel
from app.prompts.clause_risk import InvalidClauseRiskOutput
from app.utils.clause_segmenter import segment_contract_text
from app.utils.embedding_client import embed_text
from app.utils.llm_client import LLMCallFailed
from app.utils.pdf_extractor import PDFExtractionError, extract_text

logger = logging.getLogger(__name__)


async def run_extraction(contract_id: uuid.UUID) -> None:
    async with async_session() as db:
        contract = (
            await db.execute(select(Contract).where(Contract.id == contract_id))
        ).scalar_one_or_none()
        if contract is None:
            logger.warning(f"run_extraction: contract_id={contract_id} not found, skipping")
            return

        contract.status = ContractStatus.extracting
        await db.commit()

        try:
            result = extract_text(contract.file_path)
        except PDFExtractionError as exc:
            contract.status = ContractStatus.error
            await db.commit()
            logger.warning(f"run_extraction: contract_id={contract_id} failed reason={exc}")
            return

        contract.raw_text_ref = result.text
        await db.commit()
        logger.info(
            f"run_extraction: contract_id={contract_id} status=extracted "
            f"page_count={result.page_count} ocr_page_count={result.ocr_page_count}"
        )

    await run_segmentation(contract_id)


async def run_segmentation(contract_id: uuid.UUID) -> None:
    async with async_session() as db:
        contract = (
            await db.execute(select(Contract).where(Contract.id == contract_id))
        ).scalar_one_or_none()
        if contract is None:
            logger.warning(f"run_segmentation: contract_id={contract_id} not found, skipping")
            return
        if not contract.raw_text_ref:
            logger.warning(
                f"run_segmentation: contract_id={contract_id} has no extracted text, skipping"
            )
            return

        contract.status = ContractStatus.segmenting
        await db.commit()

        try:
            segments = await segment_contract_text(contract.raw_text_ref)
        except Exception as exc:  # segmentation must not take the pipeline down silently
            contract.status = ContractStatus.error
            await db.commit()
            logger.warning(f"run_segmentation: contract_id={contract_id} failed reason={exc}")
            return

        for seg in segments:
            db.add(Clause(
                id=uuid.uuid4(),
                contract_id=contract_id,
                section_number=seg.section_number,
                page=seg.page,
                text_content=seg.text_content,
            ))
        await db.commit()
        logger.info(
            f"run_segmentation: contract_id={contract_id} status=segmented "
            f"clause_count={len(segments)}"
        )

    await run_risk_scoring(contract_id)


async def run_risk_scoring(contract_id: uuid.UUID) -> None:
    async with async_session() as db:
        contract = (
            await db.execute(select(Contract).where(Contract.id == contract_id))
        ).scalar_one_or_none()
        if contract is None:
            logger.warning(f"run_risk_scoring: contract_id={contract_id} not found, skipping")
            return

        clauses = (
            await db.execute(select(Clause).where(Clause.contract_id == contract_id))
        ).scalars().all()
        if not clauses:
            logger.warning(
                f"run_risk_scoring: contract_id={contract_id} has no clauses, skipping"
            )
            return

        contract.status = ContractStatus.scoring
        await db.commit()

        unscored_count = 0
        embed_failed_count = 0
        for clause in clauses:
            try:
                result = await score_clause(
                    clause.text_content,
                    section_number=clause.section_number,
                    page=clause.page,
                )
            except (LLMCallFailed, InvalidClauseRiskOutput) as exc:
                # One clause failing must never take down the rest of the
                # document's scoring -- mark it unscored and move on, same
                # "never silently drop, never guess" rule as every other
                # LLM call in this codebase.
                clause.risk_tier = RiskTier.unscored
                unscored_count += 1
                logger.warning(
                    f"run_risk_scoring: contract_id={contract_id} clause_id={clause.id} "
                    f"failed reason={exc}"
                )
            else:
                clause.category = result.category
                clause.risk_tier = RiskTier(result.risk_tier)
                clause.explanation = result.explanation
                clause.confidence = ConfidenceLevel(result.confidence)
                clause.llm_model_version = result.model_version

                # T-113: write the cross-engine risk_signals row in the same
                # pass, right after the clause that triggers it is scored --
                # no separate stage, since nothing else would ever decide to
                # run this except "a clause was just scored".
                signal_fields = build_risk_signal_fields(
                    result.category, result.risk_tier, result.explanation
                )
                if signal_fields is not None:
                    db.add(RiskSignal(
                        id=uuid.uuid4(),
                        source_type=RiskSourceType.clause,
                        clause_id=clause.id,
                        contract_id=contract_id,
                        vendor_id=contract.vendor_id,
                        signal_type=signal_fields["signal_type"],
                        severity=SeverityLevel(signal_fields["severity"]),
                        description=signal_fields["description"],
                    ))

            # T-114: embedding depends only on clause_text, never on whether
            # classification above succeeded -- runs unconditionally, outside
            # the try/except, so an unscored clause is still searchable.
            try:
                clause.embedding_vector = await embed_text(
                    clause.text_content, task_type="RETRIEVAL_DOCUMENT"
                )
            except LLMCallFailed as exc:
                embed_failed_count += 1
                logger.warning(
                    f"run_risk_scoring: contract_id={contract_id} clause_id={clause.id} "
                    f"embedding failed reason={exc}"
                )

            await db.commit()

        logger.info(
            f"run_risk_scoring: contract_id={contract_id} status=scoring "
            f"clause_count={len(clauses)} unscored_count={unscored_count} "
            f"embed_failed_count={embed_failed_count}"
        )

    await run_rollup_scoring(contract_id)


async def run_rollup_scoring(contract_id: uuid.UUID) -> None:
    """
    T-112: deterministic weighted rollup over the clauses run_risk_scoring
    just wrote. The first stage in this chain that advances contract.status
    past its own name -- there's nothing after rollup yet, so this sets the
    terminal "scored" status rather than leaving it at "scoring".
    """
    async with async_session() as db:
        contract = (
            await db.execute(select(Contract).where(Contract.id == contract_id))
        ).scalar_one_or_none()
        if contract is None:
            logger.warning(f"run_rollup_scoring: contract_id={contract_id} not found, skipping")
            return

        clauses = (
            await db.execute(select(Clause).where(Clause.contract_id == contract_id))
        ).scalars().all()

        contract.overall_risk_score = compute_overall_score(clauses)
        contract.top_drivers = get_top_drivers(clauses)
        contract.status = ContractStatus.scored
        await db.commit()

        logger.info(
            f"run_rollup_scoring: contract_id={contract_id} status=scored "
            f"overall_risk_score={contract.overall_risk_score} "
            f"top_driver_count={len(contract.top_drivers)}"
        )
