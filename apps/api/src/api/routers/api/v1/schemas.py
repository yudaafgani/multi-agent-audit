import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class CustomProviderCreate(BaseModel):
    provider: Literal["openai_compatible", "anthropic_compatible"]
    api_key: str = Field(min_length=1, max_length=4096)
    base_url: str = Field(min_length=1, max_length=2000)


class RunCreate(BaseModel):
    template: Literal["general", "code_security", "document_process"]
    content: str = Field(min_length=1, max_length=100000)
    credential: CustomProviderCreate | None = None


class DecisionRequest(BaseModel):
    decision: Literal["approved", "rejected"]
    note: str | None = Field(default=None, max_length=2000)


class RunResponse(BaseModel):
    id: uuid.UUID
    template: str
    content: str
    status: str
    credential_id: uuid.UUID | None
    report: dict[str, Any] | None
    transcript: list[dict[str, Any]] | None
    created_at: datetime
    updated_at: datetime


class MemoryResponse(BaseModel):
    id: uuid.UUID
    run_id: uuid.UUID | None
    kind: str
    content: str
    status: str
    created_at: datetime
    updated_at: datetime


class SkillResponse(BaseModel):
    id: uuid.UUID
    run_id: uuid.UUID | None
    name: str
    description: str
    content: str
    version: int
    status: str
    created_at: datetime
    updated_at: datetime
