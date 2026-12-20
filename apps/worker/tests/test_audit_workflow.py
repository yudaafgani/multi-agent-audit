import asyncio
import uuid
from datetime import timedelta

import pytest
from mistralai.workflows.testing import create_test_worker

from worker.audit_activities import begin_run, complete_review, decompose, finalize_run, run_agent
from worker.audit_schemas import AuditRunInput
from worker.workflows.audit import AuditOrchestration

pytest_plugins = ["mistralai.workflows.testing.fixtures"]


@pytest.mark.asyncio
async def test_audit_dry_run(temporal_env) -> None:
    async with create_test_worker(
        temporal_env,
        workflows=[AuditOrchestration],
        activities=[begin_run, decompose, run_agent, finalize_run, complete_review],
    ):
        result = await asyncio.wait_for(
            temporal_env.client.execute_workflow(
                "audit_orchestration",
                AuditRunInput(
                    run_id=uuid.uuid4(),
                    template="general",
                    content="synthetic audit input",
                    dry_run=True,
                ).model_dump(mode="json"),
                id="test-audit-dry-run",
                task_queue="test-task-queue",
                execution_timeout=timedelta(seconds=10),
            ),
            timeout=15,
        )

    payload = result.get("result", result) if isinstance(result, dict) else result
    assert payload["report"]["summary"] == "Synthetic multi-agent audit report"
