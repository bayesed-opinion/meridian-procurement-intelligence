"""T-104: background-task entry point for the extraction stage of the contract
pipeline. Runs after POST /contracts/upload returns, via FastAPI BackgroundTasks
-- see app/api/contracts.py.

Opens its own DB session rather than reusing the request's, since by the time
this runs the original request has already returned and its session is closed.
"""

import logging
import uuid

from sqlalchemy import select

from app.database import AsyncSessionLocal
from app.models.contract import Contract
from app.models.enums import ContractStatus
from app.utils.pdf_extractor import PDFExtractionError, extract_text

logger = logging.getLogger(__name__)


async def run_extraction(contract_id: uuid.UUID) -> None:
    async with AsyncSessionLocal() as db:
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
