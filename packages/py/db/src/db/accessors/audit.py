import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from db.models.audit import AuditApproval, AuditMemory, AuditProviderCredential, AuditRun, AuditSkill


async def create_run(
    session: AsyncSession,
    *,
    run_id: uuid.UUID,
    template: str,
    content: str,
    credential_id: uuid.UUID | None = None,
) -> AuditRun:
    run = AuditRun(id=run_id, template=template, content=content, credential_id=credential_id)
    session.add(run)
    await session.commit()
    await session.refresh(run)
    return run


async def get_run(session: AsyncSession, run_id: uuid.UUID) -> AuditRun | None:
    return await session.get(AuditRun, run_id)


async def list_runs(session: AsyncSession, limit: int = 20) -> list[AuditRun]:
    result = await session.execute(select(AuditRun).order_by(AuditRun.created_at.desc()).limit(limit))
    return list(result.scalars())


async def update_run(session: AsyncSession, run: AuditRun, **changes: object) -> AuditRun:
    for name, value in changes.items():
        setattr(run, name, value)
    run.updated_at = datetime.now(UTC)
    session.add(run)
    await session.commit()
    await session.refresh(run)
    return run


async def list_memories(session: AsyncSession, status: str | None = None, limit: int = 50) -> list[AuditMemory]:
    statement = select(AuditMemory).order_by(AuditMemory.created_at.desc()).limit(limit)
    if status is not None:
        statement = statement.where(AuditMemory.status == status)
    result = await session.execute(statement)
    return list(result.scalars())


async def get_memory(session: AsyncSession, memory_id: uuid.UUID) -> AuditMemory | None:
    return await session.get(AuditMemory, memory_id)


async def create_memory(
    session: AsyncSession,
    *,
    run_id: uuid.UUID,
    kind: str,
    content: str,
    embedding: list[float] | None,
) -> AuditMemory:
    memory = AuditMemory(run_id=run_id, kind=kind, content=content, embedding=embedding, status="pending")
    session.add(memory)
    await session.commit()
    await session.refresh(memory)
    return memory


async def set_memory_status(session: AsyncSession, memory: AuditMemory, status: str) -> AuditMemory:
    memory.status = status
    memory.updated_at = datetime.now(UTC)
    session.add(memory)
    await session.commit()
    await session.refresh(memory)
    return memory


async def similar_memories(session: AsyncSession, embedding: list[float], limit: int = 5) -> list[AuditMemory]:
    statement = (
        select(AuditMemory)
        .where(AuditMemory.status == "approved", AuditMemory.embedding.is_not(None))
        .order_by(AuditMemory.embedding.cosine_distance(embedding))
        .limit(limit)
    )
    result = await session.execute(statement)
    return list(result.scalars())


async def list_skills(session: AsyncSession, status: str | None = None, limit: int = 50) -> list[AuditSkill]:
    statement = select(AuditSkill).order_by(AuditSkill.created_at.desc()).limit(limit)
    if status is not None:
        statement = statement.where(AuditSkill.status == status)
    result = await session.execute(statement)
    return list(result.scalars())


async def get_skill(session: AsyncSession, skill_id: uuid.UUID) -> AuditSkill | None:
    return await session.get(AuditSkill, skill_id)


async def create_skill(
    session: AsyncSession,
    *,
    run_id: uuid.UUID,
    name: str,
    description: str,
    content: str,
) -> AuditSkill:
    skill = AuditSkill(run_id=run_id, name=name, description=description, content=content, status="pending")
    session.add(skill)
    await session.commit()
    await session.refresh(skill)
    return skill


async def set_skill_status(session: AsyncSession, skill: AuditSkill, status: str) -> AuditSkill:
    skill.status = status
    skill.updated_at = datetime.now(UTC)
    session.add(skill)
    await session.commit()
    await session.refresh(skill)
    return skill


async def approved_skills(session: AsyncSession, limit: int = 20) -> list[AuditSkill]:
    result = await session.execute(
        select(AuditSkill).where(AuditSkill.status == "approved").order_by(AuditSkill.updated_at.desc()).limit(limit)
    )
    return list(result.scalars())


async def similar_runs(
    session: AsyncSession,
    embedding: list[float],
    *,
    exclude_id: uuid.UUID,
    limit: int = 3,
) -> list[AuditRun]:
    statement = (
        select(AuditRun)
        .where(
            AuditRun.id != exclude_id,
            AuditRun.status.in_(["awaiting_review", "approved", "rejected"]),
            AuditRun.summary_embedding.is_not(None),
        )
        .order_by(AuditRun.summary_embedding.cosine_distance(embedding))
        .limit(limit)
    )
    result = await session.execute(statement)
    return list(result.scalars())


async def add_approval(
    session: AsyncSession,
    *,
    run_id: uuid.UUID,
    target_type: str,
    target_id: str,
    decision: str,
    note: str | None,
) -> AuditApproval:
    approval = AuditApproval(
        run_id=run_id,
        target_type=target_type,
        target_id=target_id,
        decision=decision,
        note=note,
    )
    session.add(approval)
    await session.commit()
    await session.refresh(approval)
    return approval


async def create_provider_credential(
    session: AsyncSession,
    *,
    run_id: uuid.UUID,
    provider: str,
    base_url: str,
    encrypted_key: str,
) -> AuditProviderCredential:
    credential = AuditProviderCredential(
        run_id=run_id,
        provider=provider,
        base_url=base_url,
        encrypted_key=encrypted_key,
    )
    session.add(credential)
    await session.commit()
    await session.refresh(credential)
    return credential


async def get_provider_credential(
    session: AsyncSession,
    credential_id: uuid.UUID,
) -> AuditProviderCredential | None:
    return await session.get(AuditProviderCredential, credential_id)
