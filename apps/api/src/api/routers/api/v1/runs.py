import uuid
from typing import Annotated, Any

from db import get_session_maker
from db.accessors.audit import create_provider_credential
from db.accessors.audit import create_run as create_run_record
from db.accessors.audit import get_run as get_run_record
from db.accessors.audit import list_runs as list_run_records
from db.accessors.audit import update_run
from env.audit import env as audit_env
from env.workflows import env as workflows_env
from fastapi import APIRouter, HTTPException, Path, Query
from utils.audit_crypto import BaseUrlNotAllowed, CredentialEncryptionError, encrypt_api_key, validate_base_url
from worker.audit_schemas import AuditRunInput

from api.services.audit import run_response
from api.services.workflows import deployment_client
from api.routers.api.v1.schemas import DecisionRequest, RunCreate, RunResponse

router = APIRouter(tags=["runs"])


@router.post("", response_model=RunResponse)
async def create_run(payload: RunCreate) -> RunResponse:
    run_id = uuid.uuid4()
    credential_id = None
    if payload.credential is not None:
        try:
            base_url = validate_base_url(payload.credential.base_url, audit_env.allowed_base_urls)
        except BaseUrlNotAllowed as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        kek = audit_env.audit_encryption_key
        if not kek:
            raise HTTPException(status_code=503, detail="Audit encryption key is not configured")
        try:
            encrypted_key = encrypt_api_key(payload.credential.api_key, kek)
        except CredentialEncryptionError as error:
            raise HTTPException(status_code=503, detail="Could not encrypt credential") from error
        async with get_session_maker()() as session:
            credential = await create_provider_credential(
                session,
                run_id=run_id,
                provider=payload.credential.provider,
                base_url=base_url,
                encrypted_key=encrypted_key,
            )
        credential_id = credential.id
    async with get_session_maker()() as session:
        run = await create_run_record(
            session,
            run_id=run_id,
            template=payload.template,
            content=payload.content,
            credential_id=credential_id,
        )
    try:
        client = deployment_client()
        options: dict[str, Any] = {
            "workflow_identifier": "audit_orchestration",
            "execution_id": str(run_id),
            "input": AuditRunInput(
                run_id=run_id,
                template=payload.template,
                content=payload.content,
                credential_id=credential_id,
            ).model_dump(mode="json"),
            "wait_for_result": False,
        }
        if workflows_env.deployment_name:
            options["deployment_name"] = workflows_env.deployment_name
        await client.workflows.execute_workflow_async(**options)
    except Exception as error:
        async with get_session_maker()() as session:
            run = await get_run_record(session, run_id)
            if run is not None:
                await update_run(session, run, status="failed")
        raise HTTPException(status_code=502, detail="Could not start audit workflow") from error
    return run_response(run)


@router.get("", response_model=list[RunResponse])
async def list_runs(limit: Annotated[int, Query(ge=1, le=100)] = 20) -> list[RunResponse]:
    async with get_session_maker()() as session:
        runs = await list_run_records(session, limit=limit)
    return [run_response(run) for run in runs]


@router.get("/{run_id}", response_model=RunResponse)
async def get_run(run_id: Annotated[uuid.UUID, Path()]) -> RunResponse:
    async with get_session_maker()() as session:
        run = await get_run_record(session, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return run_response(run)


@router.post("/{run_id}/review", response_model=RunResponse)
async def review_run(run_id: Annotated[uuid.UUID, Path()], payload: DecisionRequest) -> RunResponse:
    async with get_session_maker()() as session:
        run = await get_run_record(session, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    if run.status != "awaiting_review":
        raise HTTPException(status_code=409, detail="Run is not awaiting review")
    try:
        client = deployment_client()
        await client.workflows.executions.signal_workflow_execution_async(
            execution_id=str(run_id),
            name="review_report",
            input=payload.model_dump(mode="json"),
        )
    except Exception as error:
        raise HTTPException(status_code=409, detail="Could not send review signal") from error
    return run_response(run)
