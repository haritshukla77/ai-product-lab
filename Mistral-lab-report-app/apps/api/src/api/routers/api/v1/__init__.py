"""The versioned API surface, served only to a signed-in caller.

Every route here acts as the requesting user (the gateway scopes a token to them), so the access
rule refuses requests that carry no caller credential instead of serving them anonymously.
"""

from fastapi import Depends, HTTPException, params
from utils.mistral import MistralNotConfiguredError, caller_credentials


async def require_caller() -> None:
    try:
        credentials = caller_credentials()
    except MistralNotConfiguredError as error:
        raise HTTPException(status_code=503, detail="This app cannot act for a caller right now.") from error
    if credentials is None:
        raise HTTPException(status_code=401, detail="Sign in to use this app.")


dependencies: tuple[params.Depends, ...] = (Depends(require_caller),)
