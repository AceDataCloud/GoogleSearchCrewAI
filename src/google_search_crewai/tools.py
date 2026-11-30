"""A CrewAI tool for Ace Data Cloud Google web search."""

from __future__ import annotations

import json
import os
from typing import Any

import httpx
from crewai.tools import BaseTool, EnvVar
from crewai.tools.tool_failure import ToolFailure, ToolFailureReason
from pydantic import BaseModel, ConfigDict, Field, PrivateAttr

API_BASE = "https://api.acedata.cloud"


class ServiceHTTPError(RuntimeError):
    """Preserve HTTP meaning without exposing response bodies or request headers."""

    def __init__(self, status_code: int) -> None:
        self.status_code = status_code
        super().__init__(
            f"Service HTTP {status_code}; inspect the request using its task/trace ID. Do not include your Token."
        )


class GoogleSearchInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(
        min_length=1,
        max_length=2048,
        pattern=r"\S",
        description="Google web search query.",
    )
    number: int = Field(
        default=10, ge=1, le=100, description="Maximum results to request."
    )
    page: int = Field(
        default=1, ge=1, le=100, description="Results page, starting at one."
    )
    country: str | None = Field(
        default=None, description="Optional country filter, such as US."
    )
    language: str | None = Field(
        default=None, description="Optional language filter, such as en."
    )


class AceGoogleSearchTool(BaseTool):
    """Search Google through Ace Data Cloud with source URLs and snippets."""

    name: str = "Google Search by Ace Data Cloud"
    description: str = "Search Google and return web result URLs and snippets. Each invocation uses search credits."
    args_schema: type[BaseModel] = GoogleSearchInput
    _api_key: str = PrivateAttr()
    env_vars: list[EnvVar] = Field(
        default_factory=lambda: [
            EnvVar(
                name="ACEDATACLOUD_API_KEY",
                description="Raw Ace API-consumer Token with Google Search access",
                required=True,
            )
        ]
    )

    def __init__(self, api_key: str | None = None, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        token = api_key or os.environ.get("ACEDATACLOUD_API_KEY", "")
        if (
            not token
            or token != token.strip()
            or token.lower().startswith(("bearer ", "platform-"))
        ):
            raise ValueError(
                "Set ACEDATACLOUD_API_KEY to the raw API-consumer Token, without Bearer, spaces or platform management credentials"
            )
        self._api_key = token

    def _request(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            with httpx.Client(timeout=45, follow_redirects=False) as client:
                response = client.post(
                    API_BASE + path,
                    headers={
                        "Authorization": f"Bearer {self._api_key}",
                        "Accept": "application/json",
                    },
                    json=payload,
                )
                if response.status_code >= 300:
                    raise ServiceHTTPError(response.status_code)
                try:
                    body = response.json()
                except ValueError:
                    raise ValueError(
                        "Invalid service JSON; check request history before submitting again"
                    ) from None
        except httpx.TimeoutException:
            raise TimeoutError(
                "Request timed out; submission outcome may be unknown. Inspect request history before any resubmission."
            ) from None
        except httpx.TransportError:
            raise ConnectionError(
                "Service connection failed; inspect request history before any resubmission."
            ) from None
        if not isinstance(body, dict):
            raise ValueError(
                "Invalid service response shape; check request history before submitting again"
            )
        return body

    def _run(self, **parameters: Any) -> str | ToolFailure:
        inputs = GoogleSearchInput.model_validate(parameters).model_dump(
            exclude_none=True
        )
        body = self._request("/serp/google", {"type": "search", **inputs})
        if body.get("success") is False or body.get("error"):
            return ToolFailure(
                message="Google Search did not return results. Inspect request history before resubmitting.",
                reason=ToolFailureReason.TOOL_REPORTED,
                code="search_failed",
                retryable=False,
            )
        return json.dumps(body)
