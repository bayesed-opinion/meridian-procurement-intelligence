"""T-103: POST /contracts/upload."""

import uuid
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.constants import DEMO_ORG_ID, DEMO_PROJECT_ID
from app.database import get_db
from app.models.clause import Clause
from app.models.contract import Contract
from app.models.contract import ContractStatus
from app.models.project import Project
from app.schemas.contracts import (
    ClauseReport,
    ContractReportResponse,
    ContractStatusProgress,
    ContractStatusResponse,
    ContractUploadResponse,
    TopDriver,
)
from app.workers.contract_pipeline import run_extraction

router = APIRouter()

PDF_MAGIC_BYTES = b"%PDF-"


def _is_valid_pdf(filename: str, content: bytes) -> bool:
    """Reject anything that isn't a real PDF -- checking the extension alone
    would let a renamed .txt file through, since the client-supplied
    Content-Type header can't be trusted either.
    """
    if not filename.lower().endswith(".pdf"):
        return False
    return content.startswith(PDF_MAGIC_BYTES)


def _store_pdf(contract_id: uuid.UUID, content: bytes) -> str:
    """Write to disk under the contract's own id, not the client-supplied
    filename -- an attacker-controlled filename risks path traversal
    (`../../etc/passwd`) or two uploads silently overwriting each other if
    two people both upload `contract.pdf`.
    """
    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)

    file_path = upload_dir / f"{contract_id}.pdf"
    file_path.write_bytes(content)
    return str(file_path)


async def _get_or_create_demo_project(db: AsyncSession) -> uuid.UUID:
    """There's no auth/project-selection UI yet (T-109 is a hardcoded demo
    session), and T-116's seed script hasn't run yet either -- so this is
    currently the only thing that would ever create the demo `projects` row.
    Get-or-create keeps this endpoint usable standalone, and once T-116 does
    seed a project row under the same DEMO_PROJECT_ID, this just finds it.
    """
    result = await db.execute(select(Project).where(Project.id == DEMO_PROJECT_ID))
    project = result.scalar_one_or_none()
    if project is None:
        project = Project(id=DEMO_PROJECT_ID, name="Meridian Demo Project", org_id=DEMO_ORG_ID)
        db.add(project)
        await db.flush()
    return project.id


async def _create_contract_row(
    db: AsyncSession, contract_id: uuid.UUID, filename: str, file_path: str
) -> Contract:
    # contract_id is passed in (not left to uuid_pk()'s default) so it matches
    # the filename _store_pdf already wrote to disk -- the DB row and the file
    # must share one id, not two independently generated ones.
    project_id = await _get_or_create_demo_project(db)
    contract = Contract(
        id=contract_id,
        project_id=project_id,
        filename=filename,
        file_path=file_path,
        status=ContractStatus.processing,
    )
    db.add(contract)
    await db.commit()
    await db.refresh(contract)
    return contract


@router.post("/upload", response_model=ContractUploadResponse, status_code=201)
async def upload_contract(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
) -> ContractUploadResponse:
    content = await file.read()

    if not _is_valid_pdf(file.filename or "", content):
        raise HTTPException(status_code=400, detail="Invalid file: must be a PDF")

    contract_id = uuid.uuid4()
    file_path = _store_pdf(contract_id, content)
    contract = await _create_contract_row(db, contract_id, file.filename, file_path)

    # T-104: extraction (and, eventually, the rest of the pipeline) runs after
    # this response is sent -- see app/workers/contract_pipeline.py for why
    # this can't run synchronously inside the request.
    background_tasks.add_task(run_extraction, contract.id)

    return ContractUploadResponse(
        contract_id=contract.id,
        filename=contract.filename,
        status=contract.status,
    )


async def _get_contract_or_404(db: AsyncSession, contract_id: uuid.UUID) -> Contract:
    contract = (
        await db.execute(select(Contract).where(Contract.id == contract_id))
    ).scalar_one_or_none()
    if contract is None:
        raise HTTPException(status_code=404, detail="Contract not found")
    return contract


@router.get("/{contract_id}/status", response_model=ContractStatusResponse)
async def get_contract_status(
    contract_id: uuid.UUID, db: AsyncSession = Depends(get_db)
) -> ContractStatusResponse:
    contract = await _get_contract_or_404(db, contract_id)

    clauses = (
        await db.execute(select(Clause).where(Clause.contract_id == contract_id))
    ).scalars().all()

    progress = None
    if clauses:
        # T-115: "scored" here means "successfully classified" (category set),
        # not "attempted" -- a clause that failed classification looks
        # identical to one not yet reached (both have category=None), since
        # nothing on Clause marks "attempted". Fixing that needs a schema
        # change (Hiruthik-only), so this undercounts failures rather than
        # overclaiming progress -- flagged in docs/02_ticket_breakdown.md.
        scored_clauses = sum(1 for c in clauses if c.category is not None)
        total_clauses = len(clauses)
        if contract.status == ContractStatus.scoring:
            current_stage = f"Scoring risk for clause {scored_clauses}/{total_clauses}"
        else:
            current_stage = contract.status.value
        progress = ContractStatusProgress(
            total_clauses=total_clauses,
            scored_clauses=scored_clauses,
            current_stage=current_stage,
        )

    return ContractStatusResponse(
        contract_id=contract.id,
        status=contract.status,
        stage=contract.status,
        progress=progress,
    )


@router.get("/{contract_id}")
async def get_contract_report(contract_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    contract = await _get_contract_or_404(db, contract_id)

    # docs/06_api_specification.md only documents 200 (scored) and 202
    # (still processing) -- status=error is a third, undocumented terminal
    # case. Returning 202 there would claim a permanently-failed contract
    # just needs more time, which it never will; 200 with status="error" in
    # the body is honest about a known, final outcome instead.
    if contract.status not in (ContractStatus.scored, ContractStatus.error):
        return JSONResponse(status_code=202, content={
            "contract_id": str(contract.id),
            "status": contract.status.value,
            "stage": contract.status.value,
        })

    clauses = (
        await db.execute(select(Clause).where(Clause.contract_id == contract_id))
    ).scalars().all()

    return ContractReportResponse(
        contract_id=contract.id,
        filename=contract.filename,
        status=contract.status,
        overall_risk_score=contract.overall_risk_score,
        top_drivers=[TopDriver(**d) for d in (contract.top_drivers or [])],
        clauses=[
            ClauseReport(
                clause_id=c.id,
                section_number=c.section_number,
                page=c.page,
                text=c.text_content,
                category=c.category,
                risk_tier=c.risk_tier.value,
                explanation=c.explanation,
                confidence=c.confidence.value if c.confidence else None,
            )
            for c in clauses
        ],
        scored_at=None,
    )
