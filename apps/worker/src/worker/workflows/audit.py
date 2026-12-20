import asyncio
from datetime import timedelta

import mistralai.workflows as workflows

from worker.audit_activities import begin_run, complete_review, decompose, finalize_run, run_agent
from worker.audit_schemas import (
    AuditResult,
    AuditRunInput,
    AgentInput,
    AgentOutput,
    BeginRunInput,
    CompleteReviewInput,
    DecomposeInput,
    FinalizeInput,
    ReviewDecision,
)

PROVIDERS = ("mistral", "openai", "anthropic")


@workflows.workflow.define(name="audit_orchestration")
class AuditOrchestration:
    def __init__(self) -> None:
        self.review_decision: ReviewDecision | None = None

    @workflows.workflow.signal(name="review_report")
    async def submit_review(self, decision: ReviewDecision) -> None:
        self.review_decision = decision

    @workflows.workflow.entrypoint
    async def run(self, params: AuditRunInput) -> AuditResult:
        context = await begin_run(
            BeginRunInput(
                run_id=params.run_id,
                template=params.template,
                content=params.content,
                credential_id=params.credential_id,
                dry_run=params.dry_run,
            )
        )
        decomposition = await decompose(DecomposeInput(context=context, dry_run=params.dry_run))
        initial = await asyncio.gather(
            *[
                run_agent(
                    AgentInput(
                        provider=provider,
                        role="analyst",
                        round=1,
                        context=context,
                        previous=[decomposition],
                        dry_run=params.dry_run,
                    )
                )
                for provider in PROVIDERS
            ]
        )
        critic = await run_agent(
            AgentInput(
                provider="mistral",
                role="critic",
                round=1,
                context=context,
                previous=initial,
                dry_run=params.dry_run,
            )
        )
        round_one = await asyncio.gather(
            *[
                run_agent(
                    AgentInput(
                        provider=provider,
                        role="analyst",
                        round=2,
                        context=context,
                        previous=[*initial, critic],
                        dry_run=params.dry_run,
                    )
                )
                for provider in PROVIDERS
            ]
        )
        round_two = await asyncio.gather(
            *[
                run_agent(
                    AgentInput(
                        provider=provider,
                        role="analyst",
                        round=3,
                        context=context,
                        previous=[*round_one, critic],
                        dry_run=params.dry_run,
                    )
                )
                for provider in PROVIDERS
            ]
        )
        outputs: list[AgentOutput] = [decomposition, *initial, critic, *round_one, *round_two]
        result = await finalize_run(
            FinalizeInput(
                run_id=params.run_id,
                context=context,
                outputs=outputs,
                dry_run=params.dry_run,
            )
        )
        if params.dry_run:
            return result

        try:
            await workflows.workflow.wait_condition(
                lambda: self.review_decision is not None,
                timeout=timedelta(hours=24),
            )
            decision = self.review_decision
        except asyncio.TimeoutError:
            decision = None
        if decision is None:
            decision = ReviewDecision(decision="rejected", note="Review timeout")
        await complete_review(CompleteReviewInput(run_id=params.run_id, decision=decision))
        return result
