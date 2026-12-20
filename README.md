# multi-agent-audit

Mistral Studio app for multi-model audits with persistent workspace memory and procedural skills.

## Capabilities

- Mistral, OpenAI, and Anthropic agents discuss each problem in durable workflow rounds.
- A critic challenges unsupported claims before the auditor writes the final report.
- Runs, transcripts, reports, memories, skills, and approvals are stored in Postgres.
- Approved workspace memories and past runs are retrieved with embeddings on the next run.
- Memory and skill proposals stay pending until a person approves them in the app.

## Local development

```bash
bun run install-all
mistral dev --no-open
```

Set `MISTRAL_API_KEY` in `.env` for local development. Do not commit `.env` or API keys.

## Workspace secrets

Create these secrets in Studio Secrets Manager and bind them to the worker environment:

- `mistral_api_key` → `MISTRAL_API_KEY`
- `openai_api_key` → `OPENAI_API_KEY`
- `anthropic_api_key` → `ANTHROPIC_API_KEY`

Model IDs and provider base URLs have defaults in `packages/py/env/src/env/audit.py` and can be overridden with environment variables declared in `.env.example`.

## Checks

```bash
bun run check
bunx nx run worker:semgrep
```
