import uuid
from typing import Annotated, Literal

from db import get_session_maker
from db.accessors.audit import add_approval, get_skill, list_skills, set_skill_status
from fastapi import APIRouter, HTTPException, Path, Query

from api.services.audit import skill_response
from api.routers.api.v1.schemas import DecisionRequest, SkillResponse

router = APIRouter(tags=["skills"])


@router.get("", response_model=list[SkillResponse])
async def list_skills_route(
    status: Annotated[Literal["pending", "approved", "rejected", "retired"] | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[SkillResponse]:
    async with get_session_maker()() as session:
        skills = await list_skills(session, status=status, limit=limit)
    return [skill_response(skill) for skill in skills]


@router.post("/{skill_id}/review", response_model=SkillResponse)
async def review_skill(skill_id: Annotated[uuid.UUID, Path()], payload: DecisionRequest) -> SkillResponse:
    async with get_session_maker()() as session:
        skill = await get_skill(session, skill_id)
        if skill is None:
            raise HTTPException(status_code=404, detail="Skill not found")
        source_run_id = skill.run_id or skill.id
        skill = await set_skill_status(session, skill, payload.decision)
        await add_approval(
            session,
            run_id=source_run_id,
            target_type="skill",
            target_id=str(skill.id),
            decision=payload.decision,
            note=payload.note,
        )
    return skill_response(skill)
