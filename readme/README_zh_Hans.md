# 在 CrewAI 中使用 Google Search

在源码目录运行 `python -m pip install .`。从 [Ace Data Cloud 应用控制台](https://platform.acedata.cloud/console/applications) 复制应用 API Key 后，设置 `ACEDATACLOUD_API_KEY`。如果密钥限制 API，请允许 `/serp/google`。

将 `AceGoogleSearchTool()` 加入 Agent 的 `tools` 列表，或直接运行 `search.run(query="CrewAI tools documentation", number=5)`。每次调用执行一次按量搜索，返回来源链接和摘要。`country`、`language` 和 `page` 可用于选择地区、语言和分页。

[安装和完整示例](../README.md) · [API 指南](https://platform.acedata.cloud/documents/serp-google)
