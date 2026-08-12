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

import asyncio
import logging
import uuid

from sqlalchemy import select, update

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

# Generous but bounded: native extraction is fast, and even an all-OCR
# 40+ page document (real case -- ConcreteWorks in data/sample_contracts)
# shouldn't approach this. extract_text() is synchronous PyMuPDF/Tesseract
# work; run_extraction awaits it via asyncio.to_thread so it can't block
# this process's single event loop (and every other in-flight request)
# for however long OCR takes, and wait_for gives it a hard ceiling instead
# of the unbounded hang a pathological upload could otherwise cause.
EXTRACTION_TIMEOUT_SECONDS = 180


NON_TERMINAL_STATUSES = (
    ContractStatus.extracting,
    ContractStatus.segmenting,
    ContractStatus.scoring,
)


async def reconcile_orphaned_contracts() -> None:
    """Call once from app startup. A contract's pipeline runs as a chain of
    FastAPI BackgroundTasks with no persistence of its own -- if the process
    restarts (deploy, crash, manual kill) while one is mid-flight, nothing
    is left running to ever finish it or hit its own timeout, and it stays
    stuck at whatever non-terminal status it was in forever. Every contract
    still non-terminal at the moment this process starts is, by definition,
    orphaned from a previous process -- there is no in-flight task in *this*
    process that could still complete it -- so marking them all `error`
    immediately is always correct, not a heuristic.
    """
    async with async_session() as db:
        result = await db.execute(
            update(Contract)
            .where(Contract.status.in_(NON_TERMINAL_STATUSES))
            .values(status=ContractStatus.error)
        )
        await db.commit()
        if result.rowcount:
            logger.warning(
                f"reconcile_orphaned_contracts: marked {result.rowcount} contract(s) "
                f"error (orphaned by a previous process's restart)"
            )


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
            result = await asyncio.wait_for(
                asyncio.to_thread(extract_text, contract.file_path),
                timeout=EXTRACTION_TIMEOUT_SECONDS,
            )
        except PDFExtractionError as exc:
            contract.status = ContractStatus.error
            await db.commit()
            logger.warning(f"run_extraction: contract_id={contract_id} failed reason={exc}")
            return
        except asyncio.TimeoutError:
            contract.status = ContractStatus.error
            await db.commit()
            logger.warning(
                f"run_extraction: contract_id={contract_id} failed reason=timeout "
                f"(native+OCR extraction exceeded {EXTRACTION_TIMEOUT_SECONDS}s)"
            )
            return
        except Exception as exc:
            # extract_text() calls pytesseract for any scanned/image page,
            # and pytesseract has its own exception types (e.g. missing the
            # tesseract binary itself) that are neither PDFExtractionError
            # nor a timeout -- those used to propagate straight out of this
            # background task uncaught, which FastAPI's BackgroundTasks
            # runner just logs and discards, leaving contract.status stuck
            # at "extracting" forever with nothing left running to ever
            # notice or recover it. Every other stage in this file already
            # has a catch-all for exactly this reason; this one didn't.
            contract.status = ContractStatus.error
            await db.commit()
            logger.error(
                f"run_extraction: contract_id={contract_id} failed reason=unexpected_error "
                f"{type(exc).__name__}: {exc}"
            )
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
            # Not reachable via the normal auto-chain today (run_extraction
            # already turns an empty-text result into ContractStatus.error
            # before ever calling this), but if it ever is reached, leaving
            # status at whatever it already was (never "segmenting") would
            # be the same silent-stuck-forever bug as the one just fixed
            # below in run_risk_scoring -- mark it explicitly instead.
            contract.status = ContractStatus.error
            await db.commit()
            logger.warning(
                f"run_segmentation: contract_id={contract_id} has no extracted text, "
                f"marking error"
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
            # A document with no clause-like structure at all (segmentation
            # found nothing, regex or LLM fallback) previously left
            # contract.status stuck at "segmenting" forever right here --
            # this function returned without ever advancing it, and nothing
            # later in the chain runs to fix that since there's nothing to
            # score. Terminal "error" status lets the frontend show its
            # already-correct "analysis failed" state instead of polling a
            # contract that will never finish.
            contract.status = ContractStatus.error
            await db.commit()
            logger.warning(
                f"run_risk_scoring: contract_id={contract_id} has no clauses "
                f"(document may not be a contract, or has no recognizable "
                f"clause structure) -- marking error"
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
