from __future__ import annotations

import os
import urllib.parse

import httpx

DEFAULT_BASE_URL = "http://localhost:5000"


def _base_url() -> str:
    return os.environ.get("WECHAT_API_BASE_URL", DEFAULT_BASE_URL).rstrip("/")


def _get(path: str, params: dict | None = None) -> dict:
    url = f"{_base_url()}{path}"
    with httpx.Client(timeout=30) as client:
        resp = client.get(url, params=params)
        resp.raise_for_status()
    return resp.json()


def _post(path: str, json_body: dict) -> dict:
    url = f"{_base_url()}{path}"
    with httpx.Client(timeout=30) as client:
        resp = client.post(url, json=json_body)
        resp.raise_for_status()
    return resp.json()


def search_biz(query: str) -> list[dict]:
    data = _get("/api/public/searchbiz", params={"query": query})
    items = (data.get("data") or {}).get("list") or []
    return [
        {
            "fakeid": biz.get("fakeid"),
            "nickname": biz.get("nickname"),
            "round_head_img": biz.get("round_head_img"),
        }
        for biz in items
    ]


def get_articles(fakeid: str, begin: int = 0, count: int = 10, keyword: str | None = None) -> dict:
    params: dict[str, str | int] = {
        "fakeid": fakeid,
        "begin": begin,
        "count": count,
    }
    if keyword:
        params["keyword"] = urllib.parse.quote(keyword)
    return _get("/api/public/articles", params=params)


def get_article_content(url: str) -> dict:
    data = _post("/api/article", {"url": url})
    return {
        "title": data.get("title"),
        "author": data.get("author"),
        "plain_content": data.get("plain_content"),
    }


def search_articles(fakeid: str, query: str, begin: int = 0, count: int = 10) -> dict:
    return _get(
        "/api/public/articles/search",
        params={
            "fakeid": fakeid,
            "query": query,
            "begin": begin,
            "count": count,
        },
    )


def _normalize_list(data: dict, key: str) -> list:
    value = data.get(key, [])
    if isinstance(value, list):
        return value
    return []
