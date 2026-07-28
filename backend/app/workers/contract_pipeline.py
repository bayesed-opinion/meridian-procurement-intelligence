"""T-104/T-105: background-task entry points for the extraction and
segmentation stages of the contract pipeline. Extraction runs after
POST /contracts/upload returns (FastAPI BackgroundTasks -- see
app/api/contracts.py), and chains directly into segmentation on success --
there's no separate POST /contracts/analyze trigger yet (that's T-115,
still unbuilt), so for now this file *is* the whole pipeline, one stage at
a time, in the same auto-chain style T-104 already established.

Each run_* function opens its own DB session rather than reusing the
request's, since by the time these run the original request has already
returned and its session is closed.

Neither stage advances contract.status past its own name on success
(status stays "extracting" after extraction, "segmenting" after
segmentation) -- there's no next stage to hand off to yet (T-111 is still
unbuilt), so this mirrors exactly what T-104 already did rather than
inventing a new convention. Whoever builds the next stage should pick up
contracts sitting at "segmenting".
"""

import logging
import uuid

from sqlalchemy import select

from app.database import async_session
from app.models.clause import Clause
from app.models.contract import Contract, ContractStatus
from app.utils.clause_segmenter import segment_contract_text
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
