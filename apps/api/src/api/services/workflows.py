from env.workflows import env
from mistralai.client import Mistral
from mistralai.workflows.client import get_mistral_client
from mistralai.workflows.core.auth import RunAs
from utils.mistral import mistral_app_token


def deployment_client() -> Mistral:
    return get_mistral_client(
        server_url=env.workflows_base_url,
        api_key=mistral_app_token(),
        run_as=RunAs.DEPLOYMENT,
    )
