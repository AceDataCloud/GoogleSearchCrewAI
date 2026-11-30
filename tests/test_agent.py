"""A real CrewAI tool cycle, with a local model fixture and mocked Google Search."""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

import httpx
from crewai import LLM, Agent, Crew, Task

from google_search_crewai import AceGoogleSearchTool


def test_agent_returns_google_search_source(monkeypatch):
    monkeypatch.setenv("CREWAI_TELEMETRY_DISABLED", "true")
    monkeypatch.setenv("OTEL_SDK_DISABLED", "true")
    monkeypatch.setenv("CREWAI_TRACING_ENABLED", "false")
    requests = []

    class ModelFixture(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append(body)
            tool_results = [m for m in body["messages"] if m.get("role") == "tool"]
            if tool_results:
                result = json.loads(tool_results[-1]["content"])
                assert result["organic"][0]["link"] == "https://example.org/docs"
                message = {
                    "role": "assistant",
                    "content": "Existing Found source documents.",
                }
                finish_reason = "stop"
            else:
                assert len(body["tools"]) == 1
                name = body["tools"][0]["function"]["name"]
                assert "google_search" in name.lower()
                message = {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [
                        {
                            "id": "read-only",
                            "type": "function",
                            "function": {
                                "name": name,
                                "arguments": json.dumps(
                                    {"query": "CrewAI tool documentation", "number": 1}
                                ),
                            },
                        }
                    ],
                }
                finish_reason = "tool_calls"
            response = json.dumps(
                {
                    "id": "local",
                    "object": "chat.completion",
                    "created": 1,
                    "model": body["model"],
                    "choices": [
                        {"index": 0, "message": message, "finish_reason": finish_reason}
                    ],
                    "usage": {
                        "prompt_tokens": 1,
                        "completion_tokens": 1,
                        "total_tokens": 2,
                    },
                }
            ).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(response)))
            self.end_headers()
            self.wfile.write(response)

    server = ThreadingHTTPServer(("127.0.0.1", 0), ModelFixture)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        llm = LLM(
            model="gpt-4.1-mini",
            custom_openai=True,
            base_url=f"http://127.0.0.1:{server.server_port}/v1",
            api_key="local-fixture",
            max_retries=0,
        )
        tool = AceGoogleSearchTool(api_key="test-key")
        agent = Agent(
            role="Google Search assistant",
            goal="Find the source URL",
            backstory="Preserve source links",
            tools=[tool],
            llm=llm,
            function_calling_llm=llm,
            allow_delegation=False,
            max_iter=3,
            max_retry_limit=0,
        )
        task = Task(
            description="Search for CrewAI tool documentation and report a source",
            expected_output="Source URL",
            agent=agent,
        )
        body = {
            "organic": [
                {
                    "title": "Tool docs",
                    "link": "https://example.org/docs",
                    "snippet": "Example",
                }
            ]
        }
        response = httpx.Response(
            200,
            json=body,
            request=httpx.Request("POST", "https://api.acedata.cloud/serp/google"),
        )
        with patch("httpx.Client.post", return_value=response) as query:
            result = Crew(
                agents=[agent], tasks=[task], memory=False, tracing=False
            ).kickoff()
        assert result.raw == "Existing Found source documents."
        assert query.call_count == 1
        assert query.call_args.args[0] == "https://api.acedata.cloud/serp/google"
        assert query.call_args.kwargs["json"] == {
            "type": "search",
            "query": "CrewAI tool documentation",
            "number": 1,
            "page": 1,
        }
        assert len(requests) == 2
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
