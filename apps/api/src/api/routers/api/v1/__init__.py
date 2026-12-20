from fastapi import Depends, HTTPException
from mistralai_capabilities.apps.caller import serving_token


def require_caller() -> str:
    token = serving_token()
    if not token:
        raise HTTPException(status_code=401, detail="Authentication required")
    return token


segment = "v1"
dependencies = [Depends(require_caller)]
