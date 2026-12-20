import json
import uuid
from datetime import timedelta
from typing import Any, Literal, TypeVar

import mistralai.workflows as workflows
from pydantic import BaseModel, Field

from worker.audit_schemas import (
    AuditReport,
    AuditResult,
    BeginRunInput,
    CompleteReviewInput,
    ContextBundle,
    DecomposeInput,
    AgentInput,
    AgentOutput,
    FinalizeInput,
    Finding,
    MemoryContext,
    PastRunContext,
    SkillContext,
)

ModelT = TypeVar("ModelT", bound=BaseModel)


class MemoryProposal(BaseModel):
    kind: Literal["fact", "preference", "lesson"]
    content: str = Field(min_length=1, max_length=4000)


class SkillProposal(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=2000)
    content: str = Field(min_length=1, max_length=8000)


class LearningProposal(BaseModel):
    memories: list[MemoryProposal] = Field(default_factory=list, max_length=3)
    skills: list[SkillProposal] = Field(default_factory=list, max_length=2)


def _context_payload(context: ContextBundle) -> dict[str, Any]:
    return {
        "template": context.template,
        "content": context.content,
        "memories": [memory.model_dump(mode="json") for memory in context.memories],
        "past_runs": [run.model_dump(mode="json") for run in context.past_runs],
        "past_skills": [skill.model_dump(mode="json") for skill in context.skills],
    }


def _previous_payload(outputs: list[AgentOutput]) -> list[dict[str, Any]]:
    return [output.model_dump(mode="json") for output in outputs]


def _agent_messages(params: AgentInput) -> list[dict[str, str]]:
    if params.role == "coordinator":
        instruction = (
            "You are the coordinator of a multi-agent audit. Return a short numbered plan with three tasks: "
            "analyze, challenge, and synthesize. Do not answer the user's problem directly."
        )
    elif params.role == "critic":
        instruction = (
            "You are the critic. Challenge unsupported claims, contradictions, and missing evidence in the other "
            "agents' outputs. Return JSON with a challenges array."
        )
    else:
        instruction = (
            f"You are a {params.role} analyst using {params.provider}. Analyze the input and relevant approved "
            "memory, past runs, and skills. Return JSON with a findings array containing claim, evidence, severity, "
            "and confidence."
        )
    return [
        {"role": "system", "content": "You follow the audit rules and never invent evidence."},
        {"role": "system", "content": instruction},
        {
            "role": "user",
            "content": json.dumps(
                {"context": _context_payload(params.context), "previous": _previous_payload(params.previous)},
                ensure_ascii=False,
            ),
        },
    ]


def _auditor_messages(context: ContextBundle, outputs: list[AgentOutput]) -> list[dict[str, str]]:
    instruction = (
        "You are the auditor. Synthesize the agents' outputs into a final report. Return JSON with summary, "
        "findings (claim, evidence, severity, confidence), recommendations, and confidence. Never invent evidence."
    )
    return [
        {"role": "system", "content": instruction},
        {
            "role": "user",
            "content": json.dumps(
                {"context": _context_payload(context), "agents": _previous_payload(outputs)},
                ensure_ascii=False,
            ),
        },
    ]


def _learning_messages(context: ContextBundle, outputs: list[AgentOutput], report: AuditReport) -> list[dict[str, str]]:
    instruction = (
        "You are the memory manager. Extract up to three durable workspace memories and up to two reusable "
        "procedural skills from this audit. Return JSON with memories (kind, content) and skills (name, "
        "description, content). Do not include secrets or unsupported facts."
    )
    return [
        {"role": "system", "content": instruction},
        {
            "role": "user",
            "content": json.dumps(
                {
                    "context": _context_payload(context),
                    "agents": _previous_payload(outputs),
                    "report": report.model_dump(mode="json"),
                },
                ensure_ascii=False,
            ),
        },
    ]


def _parse_model(model: type[ModelT], text: str) -> ModelT:
    candidate = text.strip()
    if candidate.startswith("```"):
        candidate = candidate.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        return model.model_validate_json(candidate)
    except ValueError as error:
        raise workflows.WorkflowError("invalid_model_json") from error


async def _provider_chat(
    provider: str,
    messages: list[dict[str, str]],
    *,
    api_key: str | None = None,
    base_url: str | None = None,
) -> str:
    if provider == "mistral":
        from env.audit import env
        from mistralai.workflows.plugins.mistralai import get_mistral_client

        client = get_mistral_client()
        response = await client.chat.complete_async(model=env.mistral_model, messages=messages)
        content = response.choices[0].message.content
        return content if isinstance(content, str) else str(content)

    import httpx
    from env.audit import env

    if provider == "openai":
        api_key = api_key or env.openai_api_key
        if not api_key:
            raise workflows.WorkflowError("openai_api_key_missing", non_retryable=True)
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{(base_url or env.openai_base_url).rstrip('/')}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={"model": env.openai_model, "messages": messages},
            )
        if response.status_code >= 400:
            raise workflows.WorkflowError(
                f"openai_http_{response.status_code}",
                non_retryable=response.status_code not in {429, 500, 502, 503, 504},
            )
        try:
            payload = response.json()
            return payload["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as error:
            raise workflows.WorkflowError("openai_invalid_response", non_retryable=True) from error

    if provider == "anthropic":
        api_key = api_key or env.anthropic_api_key
        if not api_key:
            raise workflows.WorkflowError("anthropic_api_key_missing", non_retryable=True)
        system = "\n".join(message["content"] for message in messages if message["role"] == "system")
        anthropic_messages = [
            {"role": message["role"], "content": message["content"]}
            for message in messages
            if message["role"] != "system"
        ]
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{(base_url or env.anthropic_base_url).rstrip('/')}/messages",
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                },
                json={
                    "model": env.anthropic_model,
                    "max_tokens": 2048,
                    "system": system,
                    "messages": anthropic_messages,
                },
            )
        if response.status_code >= 400:
            raise workflows.WorkflowError(
                f"anthropic_http_{response.status_code}",
                non_retryable=response.status_code not in {429, 500, 502, 503, 504},
            )
        try:
            payload = response.json()
            return payload["content"][0]["text"]
        except (ValueError, KeyError, IndexError, TypeError) as error:
            raise workflows.WorkflowError("anthropic_invalid_response", non_retryable=True) from error

    raise workflows.WorkflowError(f"unsupported_provider_{provider}", non_retryable=True)


async def _embed(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    from env.audit import env
    from mistralai.workflows.plugins.mistralai import MistralEmbeddingsParams, mistralai_embeddings

    response = await mistralai_embeddings(MistralEmbeddingsParams(model=env.embed_model, inputs=texts))
    return [list(item.embedding) for item in response.data]


async def _custom_credentials(credential_id: uuid.UUID | None, provider: str) -> tuple[str, str] | None:
    if credential_id is None:
        return None

    from db import get_session_maker
    from db.accessors.audit import get_provider_credential
    from env.audit import env
    from utils.audit_crypto import decrypt_api_key

    async with get_session_maker()() as session:
        credential = await get_provider_credential(session, credential_id)
    if credential is None:
        raise workflows.WorkflowError("credential_not_found", non_retryable=True)
    if credential.provider != provider:
        return None
    kek = env.audit_encryption_key
    if not kek:
        raise workflows.WorkflowError("audit_encryption_key_missing", non_retryable=True)
    return decrypt_api_key(credential.encrypted_key, kek), credential.base_url


@workflows.activity(
    name="audit_begin_run",
    start_to_close_timeout=timedelta(minutes=2),
    retry_policy_max_attempts=2,
    retry_policy_backoff_coefficient=2.0,
)
async def begin_run(params: BeginRunInput) -> ContextBundle:
    if params.dry_run:
        return ContextBundle(
            template=params.template,
            content=params.content,
            credential_id=params.credential_id,
        )

    from db import get_session_maker
    from db.accessors.audit import get_run, similar_memories, similar_runs, approved_skills, update_run

    async with get_session_maker()() as session:
        run = await get_run(session, params.run_id)
        if run is None:
            raise workflows.WorkflowError("audit_run_not_found", non_retryable=True)
        await update_run(session, run, status="running")
        query_embedding = (await _embed([params.content]))[0]
        memories = await similar_memories(session, query_embedding, limit=5)
        past_runs = await similar_runs(session, query_embedding, exclude_id=params.run_id, limit=3)
        skills = await approved_skills(session, limit=20)

    return ContextBundle(
        template=params.template,
        content=params.content,
        credential_id=params.credential_id or run.credential_id,
        memories=[MemoryContext(id=memory.id, kind=memory.kind, content=memory.content) for memory in memories],
        past_runs=[
            PastRunContext(id=run.id, template=run.template, report=run.report) for run in past_runs
        ],
        skills=[
            SkillContext(
                id=skill.id,
                name=skill.name,
                description=skill.description,
                content=skill.content,
                version=skill.version,
            )
            for skill in skills
        ],
    )


@workflows.activity(
    name="audit_decompose",
    start_to_close_timeout=timedelta(minutes=2),
    retry_policy_max_attempts=3,
    retry_policy_backoff_coefficient=2.0,
)
async def decompose(params: DecomposeInput) -> AgentOutput:
    if params.dry_run:
        return AgentOutput(
            role="coordinator",
            provider="mistral",
            round=0,
            content="1. Analyze the input.\n2. Challenge weak claims.\n3. Synthesize the final report.",
        )
    content = await _provider_chat("mistral", _agent_messages(AgentInput(
        provider="mistral",
        role="coordinator",
        round=0,
        context=params.context,
    )))
    return AgentOutput(role="coordinator", provider="mistral", round=0, content=content)


@workflows.activity(
    name="audit_run_agent",
    start_to_close_timeout=timedelta(minutes=3),
    retry_policy_max_attempts=3,
    retry_policy_backoff_coefficient=2.0,
)
async def run_agent(params: AgentInput) -> AgentOutput:
    if params.dry_run:
        if params.role == "critic":
            content = json.dumps({"challenges": [{"claim": "Synthetic challenge", "evidence": "synthetic"}]})
        else:
            content = json.dumps(
                {
                    "findings": [
                        {
                            "claim": f"{params.role} finding from {params.provider}",
                            "evidence": "synthetic",
                            "severity": "info",
                            "confidence": 0.8,
                        }
                    ]
                }
            )
        return AgentOutput(role=params.role, provider=params.provider, round=params.round, content=content)

    custom = await _custom_credentials(params.context.credential_id, params.provider)
    if custom is None:
        content = await _provider_chat(params.provider, _agent_messages(params))
    else:
        api_key, base_url = custom
        content = await _provider_chat(
            params.provider,
            _agent_messages(params),
            api_key=api_key,
            base_url=base_url,
        )
    return AgentOutput(role=params.role, provider=params.provider, round=params.round, content=content)


@workflows.activity(
    name="audit_finalize_run",
    start_to_close_timeout=timedelta(minutes=5),
    retry_policy_max_attempts=2,
    retry_policy_backoff_coefficient=2.0,
)
async def finalize_run(params: FinalizeInput) -> AuditResult:
    if params.dry_run:
        report = AuditReport(
            summary="Synthetic multi-agent audit report",
            findings=[
                Finding(
                    claim="Synthetic finding",
                    evidence="synthetic",
                    severity="info",
                    confidence=0.9,
                )
            ],
            recommendations=["Review the synthetic report"],
            confidence=0.9,
        )
        return AuditResult(run_id=params.run_id, report=report)

    report = _parse_model(AuditReport, await _provider_chat("mistral", _auditor_messages(params.context, params.outputs)))
    learning = _parse_model(
        LearningProposal,
        await _provider_chat("mistral", _learning_messages(params.context, params.outputs, report)),
    )
    texts = [report.summary, *[memory.content for memory in learning.memories]]
    embeddings = await _embed(texts)
    summary_embedding = embeddings[0] if embeddings else None
    memory_embeddings = embeddings[1:]

    from db import get_session_maker
    from db.accessors.audit import create_memory, create_skill, get_run, update_run

    async with get_session_maker()() as session:
        run = await get_run(session, params.run_id)
        if run is None:
            raise workflows.WorkflowError("audit_run_not_found", non_retryable=True)
        await update_run(
            session,
            run,
            status="awaiting_review",
            report=report.model_dump(mode="json"),
            transcript=[output.model_dump(mode="json") for output in params.outputs],
            summary_embedding=summary_embedding,
        )
        for index, memory in enumerate(learning.memories):
            await create_memory(
                session,
                run_id=params.run_id,
                kind=memory.kind,
                content=memory.content,
                embedding=memory_embeddings[index] if index < len(memory_embeddings) else None,
            )
        for skill in learning.skills:
            await create_skill(
                session,
                run_id=params.run_id,
                name=skill.name,
                description=skill.description,
                content=skill.content,
            )

    return AuditResult(
        run_id=params.run_id,
        report=report,
        memory_proposals=len(learning.memories),
        skill_proposals=len(learning.skills),
    )


@workflows.activity(
    name="audit_complete_review",
    start_to_close_timeout=timedelta(minutes=2),
    retry_policy_max_attempts=3,
    retry_policy_backoff_coefficient=2.0,
)
async def complete_review(params: CompleteReviewInput) -> None:
    from db import get_session_maker
    from db.accessors.audit import add_approval, get_run, update_run

    async with get_session_maker()() as session:
        run = await get_run(session, params.run_id)
        if run is None:
            raise workflows.WorkflowError("audit_run_not_found", non_retryable=True)
        await update_run(session, run, status=params.decision.decision)
        await add_approval(
            session,
            run_id=params.run_id,
            target_type="report",
            target_id=str(params.run_id),
            decision=params.decision.decision,
            note=params.decision.note,
        )
