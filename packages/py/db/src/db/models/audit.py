import uuid
from datetime import UTC, datetime
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import Column, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel


class AuditRun(SQLModel, table=True):
    __tablename__ = "audit_runs"

    id: uuid.UUID = Field(primary_key=True, default_factory=uuid.uuid4)
    template: str = Field(max_length=50)
    content: str = Field(sa_column=Column(Text, nullable=False))
    status: str = Field(default="queued", max_length=32)
    credential_id: uuid.UUID | None = Field(default=None)
    report: dict[str, Any] | None = Field(default=None, sa_column=Column(JSONB, nullable=True))
    transcript: list[dict[str, Any]] | None = Field(default=None, sa_column=Column(JSONB, nullable=True))
    summary_embedding: list[float] | None = Field(default=None, sa_column=Column(Vector(1024), nullable=True))
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class AuditMemory(SQLModel, table=True):
    __tablename__ = "audit_memories"

    id: uuid.UUID = Field(primary_key=True, default_factory=uuid.uuid4)
    run_id: uuid.UUID | None = Field(default=None)
    kind: str = Field(max_length=30)
    content: str = Field(sa_column=Column(Text, nullable=False))
    embedding: list[float] | None = Field(default=None, sa_column=Column(Vector(1024), nullable=True))
    status: str = Field(default="pending", max_length=32)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class AuditSkill(SQLModel, table=True):
    __tablename__ = "audit_skills"

    id: uuid.UUID = Field(primary_key=True, default_factory=uuid.uuid4)
    run_id: uuid.UUID | None = Field(default=None)
    name: str = Field(max_length=100)
    description: str = Field(sa_column=Column(Text, nullable=False))
    content: str = Field(sa_column=Column(Text, nullable=False))
    version: int = Field(default=1)
    status: str = Field(default="pending", max_length=32)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class AuditApproval(SQLModel, table=True):
    __tablename__ = "audit_approvals"

    id: uuid.UUID = Field(primary_key=True, default_factory=uuid.uuid4)
    run_id: uuid.UUID
    target_type: str = Field(max_length=30)
    target_id: str = Field(sa_column=Column(Text, nullable=False))
    decision: str = Field(max_length=20)
    note: str | None = Field(default=None, sa_column=Column(Text, nullable=True))
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class AuditProviderCredential(SQLModel, table=True):
    __tablename__ = "audit_provider_credentials"

    id: uuid.UUID = Field(primary_key=True, default_factory=uuid.uuid4)
    run_id: uuid.UUID
    provider: str = Field(max_length=50)
    base_url: str = Field(sa_column=Column(Text, nullable=False))
    encrypted_key: str = Field(sa_column=Column(Text, nullable=False))
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
