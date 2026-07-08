# mcp_wechat-download-api

MCP server wrapping the [wechat-download-api](https://github.com/tmwgsicp/wechat-download-api) REST API, enabling AI agents to search and retrieve WeChat official account articles.

## Tools

| Tool | Description |
|------|-------------|
| `search_wechat_biz` | Search WeChat official accounts by keyword |
| `get_wechat_articles` | Retrieve article list from an account |
| `get_wechat_article_content` | Fetch full content of a single article |
| `search_wechat_articles` | Search articles within a specific account |

## Setup

```bash
# Start the backend API service
cd backend && docker compose up -d

# Install MCP server deps
pip install -e .
```

## MCP Configuration

```json
{
  "mcpServers": {
    "wechat-download-api": {
      "command": "python3",
      "args": ["./server/mcp_server.py"]
    }
  }
}
```

## Requirements

- Python >= 3.10
- Docker (for backend service)
