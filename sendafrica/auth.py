"""API key resolution: explicit arg > SENDAFRICA_API_KEY env var.

The SDK sends the resolved key via the ``X-API-Key`` header on every request,
with ``Authorization: Bearer`` included as a backward-compatible fallback
for keys issued before the ``SA-`` prefix era.
"""

from __future__ import annotations

import os
from typing import Optional

from .exceptions import AuthenticationError

ENV_VAR_NAME = "SENDAFRICA_API_KEY"


def resolve_api_key(api_key: Optional[str]) -> str:
    if api_key:
        return api_key
    env_key = os.environ.get(ENV_VAR_NAME)
    if env_key:
        return env_key
    raise AuthenticationError(
        f"No API key provided. Pass api_key=... or set the {ENV_VAR_NAME} environment variable."
    )
