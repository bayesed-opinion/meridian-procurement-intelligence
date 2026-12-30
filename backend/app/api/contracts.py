"""T-103: POST /contracts/upload."""

import re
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
from app.models.contract import Contract, ContractStatus
from app.models.project import Project
from app.models.vendor import Vendor
from app.schemas.contracts import (
    ClauseProgressItem,
    ClauseReport,
    ContractReportResponse,
    ContractStatusProgress,
    ContractStatusResponse,
    ContractSummary,
    ContractUploadResponse,
    TopDriver,
)
from app.utils.uploads import MAX_CONTRACT_BYTES, read_limited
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


@router.get("", response_model=list[ContractSummary])
async def list_contracts(db: AsyncSession = Depends(get_db)) -> list[ContractSummary]:
    """Every uploaded contract, most recent first -- there was previously no
    way to revisit a contract after leaving its report page; this is what a
    "past reports" list is built from."""
    result = await db.execute(
        select(Contract, Vendor.name)
        .outerjoin(Vendor, Contract.vendor_id == Vendor.id)
        .order_by(Contract.uploaded_at.desc())
    )
    return [
        ContractSummary(
            contract_id=contract.id,
            filename=contract.filename,
            status=contract.status,
            overall_risk_score=contract.overall_risk_score,
            vendor_name=vendor_name,
            uploaded_at=contract.uploaded_at,
        )
        for contract, vendor_name in result.all()
    ]


@router.post("/upload", response_model=ContractUploadResponse, status_code=201)
async def upload_contract(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
) -> ContractUploadResponse:
    content = await read_limited(file, MAX_CONTRACT_BYTES)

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


# section_number is either "<1-2 digit number>.<1-2 digit number>" (e.g. "3.1",
# "10.2") or "<single uppercase letter>.<1-2 digits>" (e.g. "A.1") -- see
# clause_segmenter.py's CLAUSE_HEADER_RE. Sorting by section_number as a plain
# string breaks reading order at any two-digit boundary ("10.1" would sort
# before "2.1"), so this parses it into a proper natural-sort key instead.
_SECTION_NUMBER_RE = re.compile(r"^([A-Z]|\d{1,2})\.(\d{1,2})$")


def _clause_sort_key(page: int, section_number: str | None) -> tuple:
    """Natural reading order: by page, then by parsed section number
    (numeric sections before lettered ones, both compared numerically).
    Clauses with a missing or unparseable section_number sort last on
    their page rather than raising or sorting arbitrarily."""
    if not section_number:
        return (page, 1, 0)
    match = _SECTION_NUMBER_RE.match(section_number)
    if not match:
        return (page, 1, 0)
    first, second = match.group(1), match.group(2)
    if first.isdigit():
        return (page, 0, int(first) * 100 + int(second))
    # Letter-led sections (e.g. "A.1") sort after same-page numeric ones --
    # ord('A')=65, so 10000+ puts every letter section well past the
    # numeric range (max int(first)=99 -> key ~9999) without colliding.
    return (page, 0, 10000 + ord(first) * 100 + int(second))


@router.get("/{contract_id}/status", response_model=ContractStatusResponse)
async def get_contract_status(
    contract_id: uuid.UUID, db: AsyncSession = Depends(get_db)
) -> ContractStatusResponse:
    contract = await _get_contract_or_404(db, contract_id)

    clauses = (
        await db.execute(select(Clause).where(Clause.contract_id == contract_id))
    ).scalars().all()
    clauses = sorted(clauses, key=lambda c: _clause_sort_key(c.page, c.section_number))

    progress = None
    if clauses:
        scored_clauses = sum(1 for c in clauses if c.category is not None)
        total_clauses = len(clauses)
        if contract.status == ContractStatus.scoring:
            current_stage = f"Scoring risk for clause {scored_clauses}/{total_clauses}"
        elif contract.status == ContractStatus.scored:
            current_stage = "Risk analysis & embeddings complete"
        else:
            current_stage = contract.status.value

        scored_items = [
            ClauseProgressItem(
                id=c.id,
                section_number=c.section_number,
                page=c.page,
                category=c.category,
                risk_tier=c.risk_tier.value if c.risk_tier else "unscored",
                preview=(c.text_content[:120] + "...") if c.text_content else None,
            )
            for c in clauses
            if c.category is not None
        ]

        activities = [
            "PyMuPDF: Ingested document stream",
            f"Segmentation: Identified {total_clauses} clauses across pages",
        ]
        if scored_clauses > 0:
            activities.append(f"Gemini 2.5 Flash: Scored {scored_clauses}/{total_clauses} clauses")
        if contract.status == ContractStatus.scored:
            activities.append(f"Rollup: Computed overall risk score {contract.overall_risk_score}/100")
            activities.append("Embeddings: text-embedding-004 generated vector representations")

        progress = ContractStatusProgress(
            total_clauses=total_clauses,
            scored_clauses=scored_clauses,
            current_stage=current_stage,
            current_clause_title=f"Clause {scored_clauses + 1}" if scored_clauses < total_clauses else "Completed",
            scored_items=scored_items,
            activities=activities,
        )

    return ContractStatusResponse(
        contract_id=contract.id,
        filename=contract.filename,
        status=contract.status,
        stage=contract.status,
        progress=progress,
    )


@router.post("/{contract_id}/cancel", response_model=ContractStatusResponse)
async def cancel_contract(
    contract_id: uuid.UUID, db: AsyncSession = Depends(get_db)
) -> ContractStatusResponse:
    """Manually abandon a contract stuck mid-pipeline. There's no way to
    actually kill an in-flight BackgroundTasks coroutine from here (FastAPI
    doesn't expose one), so this just marks the row `error` -- any pipeline
    stage still running will finish its current unit of work and, on its
    next status write, either overwrite this (harmless, it was going to
    finish anyway) or find the contract already terminal. Good enough for
    "I don't want to wait for this one anymore, let me upload something
    else" without pretending to guarantee the background work actually stops.
    """
    contract = await _get_contract_or_404(db, contract_id)
    if contract.status in (ContractStatus.scored, ContractStatus.error):
        raise HTTPException(status_code=400, detail=f"Contract is already {contract.status.value}")
    contract.status = ContractStatus.error
    await db.commit()
    return ContractStatusResponse(
        contract_id=contract.id, filename=contract.filename,
        status=contract.status, stage=contract.status, progress=None,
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
    clauses = sorted(clauses, key=lambda c: _clause_sort_key(c.page, c.section_number))

    # top_drivers may be stored as plain strings (seed data) or as dicts
    # (from risk_engine.get_top_drivers()). Handle both.
    top_drivers = []
    for d in (contract.top_drivers or []):
        if isinstance(d, dict):
            top_drivers.append(TopDriver(**d))
        elif isinstance(d, str):
            top_drivers.append(TopDriver(
                clause_id=uuid.UUID(int=0),
                category=None,
                risk_tier="high",
                summary=d,
            ))

    return ContractReportResponse(
        contract_id=contract.id,
        filename=contract.filename,
        status=contract.status,
        overall_risk_score=contract.overall_risk_score,
        top_drivers=top_drivers,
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
