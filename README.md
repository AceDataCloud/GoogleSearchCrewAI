# Google Search by Ace Data Cloud for CrewAI

<img src="https://raw.githubusercontent.com/AceDataCloud/GoogleSearchDify/e67e629bdff07e41a3e99f7ac0242bf12b756137/_assets/icon.png" width="64" height="64" alt="Google Search" />

Use a native CrewAI tool to search Google for web results with source URLs and snippets. [简体中文](https://github.com/AceDataCloud/GoogleSearchCrewAI/blob/main/readme/README_zh_Hans.md)

## Install

From the source checkout, install with `python -m pip install .`. When the first PyPI release is available, install `crewai-google-search==0.1.0`.

Copy the raw application API key from the [Applications console](https://platform.acedata.cloud/console/applications) and set `ACEDATACLOUD_API_KEY`. For a restricted key, allow `/serp/google`.

## Find sources

Pass `AceGoogleSearchTool()` in an agent's `tools` list or invoke it directly. The following example makes one billable web search.

```python
from google_search_crewai import AceGoogleSearchTool

search = AceGoogleSearchTool()
result = search.run(query="CrewAI tools documentation", number=5, language="en")
print(result)
```

Use `country` and `language` to localize results and `page` to select a results page. The API returns JSON with search results and source links. Each invocation makes one request.

[Public API guide](https://platform.acedata.cloud/documents/serp-google) · [Usage history](https://platform.acedata.cloud/console/usages) · [Artwork source](https://github.com/AceDataCloud/GoogleSearchDify/blob/e67e629bdff07e41a3e99f7ac0242bf12b756137/_assets/icon.png)
