from typing import Annotated

from env._base import BaseEnv
from env._mistral_secrets import WorkspaceSecret


class Env(BaseEnv):
    mistral_model: str = "mistral-large-latest"
    openai_model: str = "gpt-4o-mini"
    anthropic_model: str = "claude-3-5-haiku-latest"
    embed_model: str = "mistral-embed"
    openai_api_key: Annotated[str | None, WorkspaceSecret()] = None
    anthropic_api_key: Annotated[str | None, WorkspaceSecret()] = None
    openai_base_url: str = "https://api.openai.com/v1"
    anthropic_base_url: str = "https://api.anthropic.com/v1"
    audit_encryption_key: Annotated[str | None, WorkspaceSecret()] = None
    allowed_base_urls: str = "https://api.openai.com/v1,https://api.anthropic.com/v1,https://api.mistral.ai"


env = Env()
