import uuid
from typing import Annotated, Literal

from db import get_session_maker
from db.accessors.audit import add_approval, get_memory, list_memories, set_memory_status
from fastapi import APIRouter, HTTPException, Path, Query

from api.services.audit import memory_response
from api.routers.api.v1.schemas import DecisionRequest, MemoryResponse

router = APIRouter(tags=["memories"])


@router.get("", response_model=list[MemoryResponse])
async def list_memories_route(
    status: Annotated[Literal["pending", "approved", "rejected"] | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[MemoryResponse]:
    async with get_session_maker()() as session:
        memories = await list_memories(session, status=status, limit=limit)
    return [memory_response(memory) for memory in memories]


@router.post("/{memory_id}/review", response_model=MemoryResponse)
async def review_memory(memory_id: Annotated[uuid.UUID, Path()], payload: DecisionRequest) -> MemoryResponse:
    async with get_session_maker()() as session:
        memory = await get_memory(session, memory_id)
        if memory is None:
            raise HTTPException(status_code=404, detail="Memory not found")
        source_run_id = memory.run_id or memory.id
        memory = await set_memory_status(session, memory, payload.decision)
        await add_approval(
            session,
            run_id=source_run_id,
            target_type="memory",
            target_id=str(memory.id),
            decision=payload.decision,
            note=payload.note,
        )
    return memory_response(memory)
