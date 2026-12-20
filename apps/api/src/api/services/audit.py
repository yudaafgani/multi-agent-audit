from db.models.audit import AuditMemory, AuditRun, AuditSkill

from api.routers.api.v1.schemas import MemoryResponse, RunResponse, SkillResponse


def run_response(run: AuditRun) -> RunResponse:
    return RunResponse(
        id=run.id,
        template=run.template,
        content=run.content,
        status=run.status,
        credential_id=run.credential_id,
        report=run.report,
        transcript=run.transcript,
        created_at=run.created_at,
        updated_at=run.updated_at,
    )


def memory_response(memory: AuditMemory) -> MemoryResponse:
    return MemoryResponse(
        id=memory.id,
        run_id=memory.run_id,
        kind=memory.kind,
        content=memory.content,
        status=memory.status,
        created_at=memory.created_at,
        updated_at=memory.updated_at,
    )


def skill_response(skill: AuditSkill) -> SkillResponse:
    return SkillResponse(
        id=skill.id,
        run_id=skill.run_id,
        name=skill.name,
        description=skill.description,
        content=skill.content,
        version=skill.version,
        status=skill.status,
        created_at=skill.created_at,
        updated_at=skill.updated_at,
    )
