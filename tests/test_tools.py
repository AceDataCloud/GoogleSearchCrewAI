"""Check the typed search request, response and transport failures without API access."""

import json
from unittest.mock import patch

import httpx
import pytest
from crewai.tools.tool_failure import ToolFailure
from pydantic import ValidationError

from google_search_crewai import AceGoogleSearchTool
from google_search_crewai.tools import ServiceHTTPError


def test_search_sends_one_request_with_localization():
    expected = {
        "organic": [
            {
                "title": "Tool docs",
                "link": "https://example.org/docs",
                "snippet": "Example",
            }
        ]
    }
    tool = AceGoogleSearchTool(api_key="fixture-secret")
    with patch(
        "httpx.Client.post", return_value=httpx.Response(200, json=expected)
    ) as post:
        result = tool.run(query="CrewAI", country="US", language="en", number=5, page=2)
    assert json.loads(result) == expected
    post.assert_called_once()
    assert post.call_args.args[0] == "https://api.acedata.cloud/serp/google"
    assert post.call_args.kwargs["json"] == {
        "type": "search",
        "query": "CrewAI",
        "number": 5,
        "page": 2,
        "country": "US",
        "language": "en",
    }
    assert "fixture-secret" not in str(tool.model_dump())
    assert "api_key" not in tool.args_schema.model_fields


@pytest.mark.parametrize(
    "invalid",
    [
        {"query": " "},
        {"query": "CrewAI", "page": 0},
        {"query": "CrewAI", "number": 101},
        {"query": "CrewAI", "api_key": "injected"},
    ],
)
def test_invalid_search_fails_before_http(invalid):
    tool = AceGoogleSearchTool(api_key="fixture-secret")
    with patch("httpx.Client.post") as post, pytest.raises(ValueError) as error:
        tool.run(**invalid)
    assert isinstance(error.value.__cause__ or error.value, ValidationError)
    post.assert_not_called()


def test_service_failure_and_429_are_distinct():
    tool = AceGoogleSearchTool(api_key="fixture-secret")
    with patch(
        "httpx.Client.post", return_value=httpx.Response(200, json={"success": False})
    ) as post:
        failure = tool.run(query="CrewAI")
    post.assert_called_once()
    assert isinstance(failure, ToolFailure) and not failure.retryable
    with (
        patch(
            "httpx.Client.post",
            return_value=httpx.Response(429, json={"error": "rate limit"}),
        ) as post,
        pytest.raises(ServiceHTTPError, match="429"),
    ):
        tool.run(query="CrewAI")
    post.assert_called_once()
