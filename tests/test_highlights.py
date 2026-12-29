"""Tests for independent Top Highlights fetching and non-overlap with Recent Items."""

import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path

import httpx

from src.models import ContentItem, HighlightsConfig, SourceType, TwitterConfig
from src.services.highlights import (
    ExclusionSet,
    HighlightsFetcher,
    write_highlights_file,
)


def _recent_item(
    item_id: str,
    source_type: SourceType,
    url: str,
    **metadata,
) -> ContentItem:
    return ContentItem(
        id=item_id,
        source_type=source_type,
        title=item_id,
        url=url,
        content="body",
        published_at=datetime.now(timezone.utc),
        metadata=metadata,
    )


def test_fetch_top_github_orders_by_stars_and_excludes_recent():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/search/repositories"
        assert request.url.params["sort"] == "stars"
        assert request.url.params["order"] == "desc"
        return httpx.Response(
            200,
            json={
                "items": [
                    {
                        "full_name": "freeCodeCamp/freeCodeCamp",
                        "html_url": "https://github.com/freeCodeCamp/freeCodeCamp",
                        "stargazers_count": 412000,
                        "forks_count": 39000,
                        "description": "Learn to code.",
                    },
                    {
                        "full_name": "already/in-recent",
                        "html_url": "https://github.com/already/in-recent",
                        "stargazers_count": 350000,
                        "description": "Should be excluded.",
                    },
                    {
                        "full_name": "sindresorhus/awesome",
                        "html_url": "https://github.com/sindresorhus/awesome",
                        "stargazers_count": 340000,
                        "description": "Awesome lists.",
                    },
                    {
                        "full_name": "public-apis/public-apis",
                        "html_url": "https://github.com/public-apis/public-apis",
                        "stargazers_count": 320000,
                        "description": "Collective list of free APIs.",
                    },
                ]
            },
        )

    recent = [
        _recent_item(
            "github:trending:already/in-recent",
            SourceType.GITHUB,
            "https://github.com/already/in-recent/?utm_source=digest",
            repo="already/in-recent",
        )
    ]

    async def _run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            fetcher = HighlightsFetcher(HighlightsConfig(limit=2))
            return await fetcher.fetch_top_github(
                client, ExclusionSet.from_items(recent), date="2026-12-28"
            )

    entries = asyncio.run(_run())
    assert [e.title for e in entries] == [
        "freeCodeCamp/freeCodeCamp",
        "sindresorhus/awesome",
    ]
    assert entries[0].metric_text == "⭐ 412k"
    assert entries[0].metrics == {"stars_total": 412000, "forks_total": 39000}


def test_highlights_config_defaults_to_50_items():
    config = HighlightsConfig()
    assert config.limit == 50
    assert config.hackernews_top_stories >= 100


def test_fetch_top_twitter_uses_top_sort_and_excludes_recent_across_domains(monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "fake-token")
    now = datetime.now(timezone.utc)
    created_at = now.strftime("%a %b %d %H:%M:%S +0000 %Y")

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/runs") and request.method == "POST":
            body = json.loads(request.content)
            assert body["source_mode"] == "search"
            assert body["search_sort"] == "Top"
            assert body["max_items"] >= 100
            return httpx.Response(200, json={"data": {"id": "run1", "defaultDatasetId": "ds1"}})
        if "/actor-runs/" in request.url.path:
            return httpx.Response(200, json={"data": {"status": "SUCCEEDED"}})
        if "/datasets/" in request.url.path:
            return httpx.Response(
                200,
                json=[
                    {
                        "id_str": "111",
                        "created_at": created_at,
                        "full_text": "Duplicate tweet already in recent",
                        "user": {"screen_name": "alice", "name": "Alice"},
                        "favorite_count": 99999,
                        "retweet_count": 5000,
                        "reply_count": 300,
                        "url": "https://x.com/alice/status/111",
                    },
                    {
                        "id_str": "222",
                        "created_at": created_at,
                        "full_text": "Most liked fresh tweet",
                        "user": {"screen_name": "bob", "name": "Bob"},
                        "favorite_count": 15200,
                        "retweet_count": 1800,
                        "reply_count": 120,
                        "url": "https://x.com/bob/status/222",
                    },
                    {
                        "id_str": "333",
                        "created_at": created_at,
                        "full_text": "Second fresh tweet",
                        "user": {"screen_name": "carol", "name": "Carol"},
                        "favorite_count": 4300,
                        "retweet_count": 200,
                        "reply_count": 20,
                        "url": "https://x.com/carol/status/333",
                    },
                ],
            )
        raise AssertionError(f"Unexpected request: {request.url}")

    recent = [
        _recent_item(
            "twitter:tweet:111",
            SourceType.TWITTER,
            "https://twitter.com/alice/status/111",
            tweet_id="111",
        )
    ]

    async def _run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            fetcher = HighlightsFetcher(
                HighlightsConfig(limit=2),
                twitter_config=TwitterConfig(enabled=True, mode="apify"),
            )
            return await fetcher.fetch_top_twitter(
                client, ExclusionSet.from_items(recent), date="2026-12-28", now=now
            )

    entries = asyncio.run(_run())
    assert [e.url for e in entries] == [
        "https://x.com/bob/status/222",
        "https://x.com/carol/status/333",
    ]
    assert entries[0].metric_text == "❤️ 15.2k · 🔁 1.8k"


def test_fetch_top_twitter_falls_back_to_fx_profile_timelines(monkeypatch):
    monkeypatch.delenv("APIFY_TOKEN", raising=False)
    now = datetime(2026, 12, 29, 6, 0, tzinfo=timezone.utc)
    since_ts = int((now.timestamp())) - 3600

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "api.fxtwitter.com"
        handle = request.url.path.split("/")[3]
        if handle == "empty":
            return httpx.Response(204)
        if handle == "author":
            return httpx.Response(
                200,
                json={
                    "code": 200,
                    "results": [
                        {
                            "id": "222",
                            "url": "https://x.com/author/status/222",
                            "text": "Fresh liked post",
                            "created_timestamp": since_ts,
                            "likes": 5200,
                            "reposts": 120,
                            "replies": 8,
                            "author": {"screen_name": "author", "name": "Author"},
                        },
                        {
                            "id": "111",
                            "url": "https://x.com/author/status/111",
                            "text": "Already in recent",
                            "created_timestamp": since_ts,
                            "likes": 9999,
                            "reposts": 1,
                            "replies": 0,
                            "author": {"screen_name": "author", "name": "Author"},
                        },
                        {
                            "id": "333",
                            "url": "https://x.com/author/status/333",
                            "text": "Older post",
                            "created_timestamp": since_ts - 5 * 24 * 3600,
                            "likes": 99999,
                            "reposts": 1,
                            "replies": 0,
                            "author": {"screen_name": "author", "name": "Author"},
                        },
                    ],
                },
            )
        raise AssertionError(f"Unexpected request: {request.url}")

    recent = [
        _recent_item(
            "twitter:tweet:111",
            SourceType.TWITTER,
            "https://twitter.com/author/status/111",
            tweet_id="111",
        )
    ]

    async def _run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            fetcher = HighlightsFetcher(
                HighlightsConfig(limit=2, twitter_fallback_users=["author", "empty"]),
                twitter_config=TwitterConfig(enabled=True, mode="apify", users=[]),
            )
            return await fetcher.fetch_top_twitter(
                client, ExclusionSet.from_items(recent), date="2026-12-29", now=now
            )

    entries = asyncio.run(_run())
    assert [e.key for e in entries] == ["twitter:highlights:222"]
    assert entries[0].metric_text == "❤️ 5.2k · 🔁 120"
    assert entries[0].title == "@author: Fresh liked post"


def test_fetch_top_news_ranks_hn_by_score_and_excludes_recent():
    stories = {
        1: {"id": 1, "type": "story", "title": "Already in recent", "url": "https://news.example/dup", "score": 900, "descendants": 300, "time": 1766880000},
        2: {"id": 2, "type": "story", "title": "Top fresh story", "url": "https://news.example/top", "score": 750, "descendants": 180, "time": 1766880000},
        3: {"id": 3, "type": "story", "title": "Second fresh story", "url": "https://news.example/second", "score": 410, "descendants": 55, "time": 1766880000},
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/topstories.json"):
            return httpx.Response(200, json=[1, 2, 3])
        story_id = int(request.url.path.rsplit("/", 1)[-1].replace(".json", ""))
        return httpx.Response(200, json=stories[story_id])

    recent = [
        _recent_item(
            "rss:dup",
            SourceType.RSS,
            "https://www.news.example/dup/?utm_medium=rss",
        )
    ]

    async def _run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            fetcher = HighlightsFetcher(HighlightsConfig(limit=2, hackernews_top_stories=10))
            return await fetcher.fetch_top_news(
                client, ExclusionSet.from_items(recent), date="2026-12-28"
            )

    entries = asyncio.run(_run())
    assert [e.title for e in entries] == ["Top fresh story", "Second fresh story"]
    assert entries[0].metric_text == "▲ 750 · 💬 180"


def test_fetch_handles_partial_failure_and_writes_json(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("APIFY_TOKEN", raising=False)

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "api.github.com":
            return httpx.Response(500)
        if request.url.path.endswith("/topstories.json"):
            return httpx.Response(200, json=[42])
        if request.url.path.endswith("/item/42.json"):
            return httpx.Response(
                200,
                json={"id": 42, "type": "story", "title": "Solo story", "url": "https://example.com/42", "score": 300, "descendants": 20, "time": 1766880000},
            )
        return httpx.Response(404)

    async def _run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            fetcher = HighlightsFetcher(
                HighlightsConfig(limit=5),
                twitter_config=TwitterConfig(enabled=True, mode="apify"),
            )
            return await fetcher.fetch(date="2026-12-28", http_client=client)

    result = asyncio.run(_run())
    assert result.github == []
    assert result.twitter == []
    assert len(result.news) == 1

    out = write_highlights_file(result, tmp_path / "_data" / "highlights.json")
    loaded = json.loads(out.read_text(encoding="utf-8"))
    assert loaded["date"] == "2026-12-28"
    assert loaded["news"][0]["title"] == "Solo story"
