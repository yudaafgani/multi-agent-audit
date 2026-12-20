import uuid
from typing import Any, Literal

from pydantic import BaseModel, Field


class MemoryContext(BaseModel):
    id: uuid.UUID
    kind: str
    content: str


class PastRunContext(BaseModel):
    id: uuid.UUID
    template: str
    report: dict[str, Any] | None


class SkillContext(BaseModel):
    id: uuid.UUID
    name: str
    description: str
    content: str
    version: int


class ContextBundle(BaseModel):
    template: str
    content: str
    credential_id: uuid.UUID | None = None
    memories: list[MemoryContext] = Field(default_factory=list)
    past_runs: list[PastRunContext] = Field(default_factory=list)
    skills: list[SkillContext] = Field(default_factory=list)


class BeginRunInput(BaseModel):
    run_id: uuid.UUID
    template: Literal["general", "code_security", "document_process"]
    content: str = Field(min_length=1, max_length=100000)
    credential_id: uuid.UUID | None = None
    dry_run: bool = False


class AgentOutput(BaseModel):
    role: str
    provider: str
    round: int
    content: str


class DecomposeInput(BaseModel):
    context: ContextBundle
    dry_run: bool = False


class AgentInput(BaseModel):
    provider: str
    role: str
    round: int
    context: ContextBundle
    previous: list[AgentOutput] = Field(default_factory=list)
    dry_run: bool = False


class FinalizeInput(BaseModel):
    run_id: uuid.UUID
    context: ContextBundle
    outputs: list[AgentOutput]
    dry_run: bool = False


class Finding(BaseModel):
    claim: str
    evidence: str
    severity: str
    confidence: float = Field(ge=0, le=1)


class AuditReport(BaseModel):
    summary: str
    findings: list[Finding]
    recommendations: list[str]
    confidence: float = Field(ge=0, le=1)


class AuditResult(BaseModel):
    run_id: uuid.UUID
    report: AuditReport
    memory_proposals: int = 0
    skill_proposals: int = 0


class ReviewDecision(BaseModel):
    decision: Literal["approved", "rejected"]
    note: str | None = None


class CompleteReviewInput(BaseModel):
    run_id: uuid.UUID
    decision: ReviewDecision


class AuditRunInput(BaseModel):
    run_id: uuid.UUID
    template: Literal["general", "code_security", "document_process"]
    content: str = Field(min_length=1, max_length=100000)
    credential_id: uuid.UUID | None = None
    dry_run: bool = False
