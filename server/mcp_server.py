from __future__ import annotations

import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from server.wechat_api import (
    get_article_content,
    get_articles,
    search_articles,
    search_biz,
)

SERVER_NAME = "wechat-download-api"
SERVER_VERSION = "0.1.0"

TOOL_SCHEMAS = [
    {
        "name": "search_wechat_biz",
        "description": "Search WeChat official accounts by keyword. Returns matching accounts with fakeid, nickname, and round_head_img.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search keyword for finding WeChat official accounts.",
                }
            },
            "required": ["query"],
        },
    },
    {
        "name": "get_wechat_articles",
        "description": "Retrieve articles from a WeChat official account. Returns a list of articles.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "fakeid": {
                    "type": "string",
                    "description": "The fakeid of the WeChat official account.",
                },
                "begin": {
                    "type": "integer",
                    "description": "Pagination start index (default: 0).",
                    "default": 0,
                },
                "count": {
                    "type": "integer",
                    "description": "Number of articles to retrieve (default: 10).",
                    "default": 10,
                },
                "keyword": {
                    "type": "string",
                    "description": "Optional keyword to filter articles.",
                },
            },
            "required": ["fakeid"],
        },
    },
    {
        "name": "get_wechat_article_content",
        "description": "Retrieve the full content of a WeChat article by URL. Returns title, author, and plain_text content.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "The URL of the WeChat article to retrieve.",
                }
            },
            "required": ["url"],
        },
    },
    {
        "name": "search_wechat_articles",
        "description": "Search articles within a specific WeChat official account by keyword. Returns matching articles.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "fakeid": {
                    "type": "string",
                    "description": "The fakeid of the WeChat official account to search within.",
                },
                "query": {
                    "type": "string",
                    "description": "Search keyword to find matching articles.",
                },
                "begin": {
                    "type": "integer",
                    "description": "Pagination start index (default: 0).",
                    "default": 0,
                },
                "count": {
                    "type": "integer",
                    "description": "Number of results to return (default: 10).",
                    "default": 10,
                },
            },
            "required": ["fakeid", "query"],
        },
    },
]


def _call_tool(tool_name: str, arguments: dict) -> object:
    if tool_name == "search_wechat_biz":
        return search_biz(arguments["query"])

    if tool_name == "get_wechat_articles":
        kwargs: dict = {"fakeid": arguments["fakeid"]}
        if "begin" in arguments:
            kwargs["begin"] = arguments["begin"]
        if "count" in arguments:
            kwargs["count"] = arguments["count"]
        if "keyword" in arguments:
            kwargs["keyword"] = arguments["keyword"]
        return get_articles(**kwargs)

    if tool_name == "get_wechat_article_content":
        return get_article_content(arguments["url"])

    if tool_name == "search_wechat_articles":
        kwargs = {"fakeid": arguments["fakeid"], "query": arguments["query"]}
        if "begin" in arguments:
            kwargs["begin"] = arguments["begin"]
        if "count" in arguments:
            kwargs["count"] = arguments["count"]
        return search_articles(**kwargs)

    raise ValueError(f"Unknown tool: {tool_name}")


def handle_message(message: dict) -> dict | None:
    method = message.get("method")
    request_id = message.get("id")

    if method == "notifications/initialized":
        return None

    if method == "ping":
        return {"jsonrpc": "2.0", "id": request_id, "result": {}}

    if method == "initialize":
        params = message.get("params", {})
        protocol_version = params.get("protocolVersion", "2025-06-18")
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "protocolVersion": protocol_version,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        }

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": request_id, "result": {"tools": TOOL_SCHEMAS}}

    if method == "tools/call":
        params = message.get("params", {})
        tool_name = params.get("name")
        arguments = params.get("arguments", {})
        try:
            result = _call_tool(tool_name, arguments)
            return _tool_response(request_id, result, is_error=False)
        except Exception as exc:
            return _tool_response(
                request_id,
                {"ok": False, "error_code": type(exc).__name__, "message": str(exc)},
                is_error=True,
            )

    return _jsonrpc_error(request_id, -32601, f"Method not found: {method}")


def _tool_response(request_id: object, result: object, *, is_error: bool) -> dict:
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "result": {
            "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}],
            "isError": is_error,
            "structuredContent": result,
        },
    }


def _jsonrpc_error(request_id: object, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def _read_message(stream=None) -> dict | None:
    stream = stream or sys.stdin.buffer
    first_line = stream.readline()
    if not first_line:
        return None

    if first_line in (b"\r\n", b"\n"):
        return _read_message(stream)

    if first_line.lower().startswith(b"content-length:"):
        headers: dict[str, str] = {}
        line = first_line
        while True:
            if line in (b"\r\n", b"\n"):
                break
            key, _, value = line.decode("utf-8").partition(":")
            headers[key.strip().lower()] = value.strip()
            line = stream.readline()
            if not line:
                return None

        length_text = headers.get("content-length")
        if not length_text:
            raise ValueError("Missing Content-Length header")
        body = stream.read(int(length_text))
        if not body:
            return None
        return json.loads(body.decode("utf-8"))

    return json.loads(first_line.decode("utf-8").strip())


def _write_message(message: dict, stream=None) -> None:
    stream = stream or sys.stdout.buffer
    body = json.dumps(message, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    stream.write(body)
    stream.write(b"\n")
    stream.flush()


def main() -> None:
    while True:
        message = _read_message()
        if message is None:
            return
        response = handle_message(message)
        if response is not None:
            _write_message(response)


if __name__ == "__main__":
    main()
