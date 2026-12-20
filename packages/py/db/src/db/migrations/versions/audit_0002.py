from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "audit_0002"
down_revision: str | None = "audit_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("audit_runs", sa.Column("credential_id", sa.Uuid(), nullable=True))
    op.create_table(
        "audit_provider_credentials",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("provider", sa.String(length=50), nullable=False),
        sa.Column("base_url", sa.Text(), nullable=False),
        sa.Column("encrypted_key", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_audit_provider_credentials_run_id",
        "audit_provider_credentials",
        ["run_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_audit_provider_credentials_run_id", table_name="audit_provider_credentials")
    op.drop_table("audit_provider_credentials")
    op.drop_column("audit_runs", "credential_id")
