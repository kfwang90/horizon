"""Independent fetcher for the Top Highlights section.

Queries global top-starred GitHub repositories, most-liked X posts, and top
Hacker News stories separately from the main daily digest, excluding any item
already present in Recent Items so the two sections never overlap.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set
from urllib.parse import parse_qsl, quote, urlencode, urlsplit, urlunsplit

import httpx

from ..ai.summarizer import (
    LABELS,
    SummaryHighlightGroup,
    SummaryHighlightItem,
    _format_count,
    _safe_url,
    _to_positive_int,
)
from ..models import ContentItem, HighlightsConfig, SourceType, TwitterConfig
from ..scrapers.twitter import TwitterScraper

logger = logging.getLogger(__name__)

_GITHUB_SEARCH_URL = "https://api.github.com/search/repositories"
_HN_BASE_URL = "https://hacker-news.firebaseio.com/v0"
_FX_PROFILE_STATUSES_URL = "https://api.fxtwitter.com/2/profile/{handle}/statuses"
_TRACKING_PARAMS = {
    "_ga",
    "dclid",
    "fbclid",
    "gclid",
    "igshid",
    "li_fat_id",
    "mc_cid",
    "mc_eid",
    "msclkid",
    "ttclid",
    "twclid",
    "vero_id",
}
_GITHUB_REPO_PATH_RE = re.compile(r"^/([^/]+/[^/]+?)(?:\.git)?/?$")
_TWEET_STATUS_RE = re.compile(r"/status/(\d+)")


def _normalize_url(raw: str) -> str:
    """Normalize an HTTP(S) URL for cross-section deduplication."""
    if not raw:
        return ""
    try:
        parsed = urlsplit(str(raw).strip())
    except ValueError:
        return ""
    scheme = parsed.scheme.lower()
    if scheme not in {"http", "https"} or not parsed.netloc:
        return ""
    host = (parsed.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    if host == "twitter.com":
        host = "x.com"
    path = parsed.path.rstrip("/") or "/"
    query_items = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=True)
        if not k.lower().startswith("utm_") and k.lower() not in _TRACKING_PARAMS
    ]
    query_items.sort()
    query = urlencode(query_items)
    return urlunsplit((scheme, host, path, query, ""))


def _extract_github_repo(url: str, metadata: Dict[str, Any]) -> Optional[str]:
    repo = metadata.get("repo")
    if isinstance(repo, str) and "/" in repo:
        return repo.strip().lower()
    try:
        parsed = urlsplit(url)
    except ValueError:
        return None
    if (parsed.hostname or "").lower().removeprefix("www.") != "github.com":
        return None
    match = _GITHUB_REPO_PATH_RE.match(parsed.path)
    return match.group(1).lower() if match else None


def _extract_tweet_id(url: str, metadata: Dict[str, Any]) -> Optional[str]:
    tweet_id = metadata.get("tweet_id")
    if tweet_id is not None and str(tweet_id).strip():
        return str(tweet_id).strip().removeprefix("tweet-")
    match = _TWEET_STATUS_RE.search(url)
    return match.group(1) if match else None


@dataclass(frozen=True)
class ExclusionSet:
    """Stable identities of items already shown in Recent Items."""

    urls: Set[str] = field(default_factory=set)
    keys: Set[str] = field(default_factory=set)
    github_repos: Set[str] = field(default_factory=set)
    tweet_ids: Set[str] = field(default_factory=set)

    @classmethod
    def from_items(cls, items: Iterable[ContentItem]) -> "ExclusionSet":
        urls: Set[str] = set()
        keys: Set[str] = set()
        github_repos: Set[str] = set()
        tweet_ids: Set[str] = set()
        for item in items:
            if item.id:
                keys.add(item.id.strip().lower())
            raw_url = str(item.url)
            norm = _normalize_url(raw_url)
            if norm:
                urls.add(norm)
            meta = item.metadata or {}
            discussion = meta.get("discussion_url")
            if isinstance(discussion, str):
                norm_disc = _normalize_url(discussion)
                if norm_disc:
                    urls.add(norm_disc)
            if item.source_type in {SourceType.GITHUB, SourceType.OSSINSIGHT}:
                repo = _extract_github_repo(raw_url, meta)
                if repo:
                    github_repos.add(repo)
            if item.source_type == SourceType.TWITTER:
                tid = _extract_tweet_id(raw_url, meta)
                if tid:
                    tweet_ids.add(tid)
        return cls(
            urls=urls,
            keys=keys,
            github_repos=github_repos,
            tweet_ids=tweet_ids,
        )

    def matches_url(self, url: str) -> bool:
        norm = _normalize_url(url)
        return bool(norm and norm in self.urls)


@dataclass(frozen=True)
class HighlightEntry:
    """One independently queried Top Highlights entry."""

    key: str
    title: str
    url: str
    source: str
    metric_text: str
    metric_kind: str
    metric_value: float
    date: str = ""
    author: str = ""
    summary: str = ""
    metrics: Dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "key": self.key,
            "title": self.title,
            "url": self.url,
            "source": self.source,
            "metric_text": self.metric_text,
            "date": self.date,
        }
        if self.author:
            payload["author"] = self.author
        if self.summary:
            payload["summary"] = self.summary
        if self.metrics:
            payload["metrics"] = self.metrics
        return payload


@dataclass(frozen=True)
class HighlightsResult:
    """Results across the three independent highlight boards."""

    date: str
    updated_at: str
    github: List[HighlightEntry] = field(default_factory=list)
    twitter: List[HighlightEntry] = field(default_factory=list)
    news: List[HighlightEntry] = field(default_factory=list)

    @property
    def is_empty(self) -> bool:
        return not (self.github or self.twitter or self.news)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "date": self.date,
            "updated_at": self.updated_at,
            "github": [entry.to_dict() for entry in self.github],
            "twitter": [entry.to_dict() for entry in self.twitter],
            "news": [entry.to_dict() for entry in self.news],
        }

    def to_summary_groups(self, language: str) -> List[SummaryHighlightGroup]:
        labels = LABELS.get(language, LABELS["en"])
        groups: List[SummaryHighlightGroup] = []
        for board_id, title_key, entries in (
            ("github", "highlights_github", self.github),
            ("twitter", "highlights_twitter", self.twitter),
            ("news", "highlights_news", self.news),
        ):
            if not entries:
                continue
            groups.append(
                SummaryHighlightGroup(
                    id=board_id,
                    title=labels[title_key],
                    items=[
                        SummaryHighlightItem(
                            item_view=None,
                            title=entry.title,
                            url=entry.url,
                            metric_text=entry.metric_text,
                            metric_kind=entry.metric_kind,
                            metric_value=entry.metric_value,
                        )
                        for entry in entries
                    ],
                )
            )
        return groups


def _truncate_text(text: str, limit: int = 160) -> str:
    cleaned = " ".join((text or "").split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 1].rstrip() + "…"


class HighlightsFetcher:
    """Fetches independent Top Highlights boards without reusing digest items."""

    def __init__(
        self,
        config: HighlightsConfig,
        twitter_config: Optional[TwitterConfig] = None,
    ):
        self.config = config
        self.twitter_config = twitter_config

    async def fetch(
        self,
        *,
        exclude_items: Optional[Iterable[ContentItem]] = None,
        date: Optional[str] = None,
        http_client: Optional[httpx.AsyncClient] = None,
    ) -> HighlightsResult:
        """Fetch all enabled highlight boards concurrently."""
        now = datetime.now(timezone.utc)
        run_date = date or now.strftime("%Y-%m-%d")
        if not self.config.enabled:
            return HighlightsResult(date=run_date, updated_at=now.isoformat())

        exclusions = (
            ExclusionSet.from_items(exclude_items)
            if self.config.exclude_recent and exclude_items
            else ExclusionSet()
        )

        owns_client = http_client is None
        client = http_client or httpx.AsyncClient(
            timeout=30.0,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
                )
            },
        )
        try:
            github_res, twitter_res, news_res = await asyncio.gather(
                self.fetch_top_github(client, exclusions, date=run_date),
                self.fetch_top_twitter(client, exclusions, date=run_date, now=now),
                self.fetch_top_news(client, exclusions, date=run_date),
                return_exceptions=True,
            )
        finally:
            if owns_client:
                await client.aclose()

        github_entries = github_res if isinstance(github_res, list) else []
        twitter_entries = twitter_res if isinstance(twitter_res, list) else []
        news_entries = news_res if isinstance(news_res, list) else []

        if isinstance(github_res, BaseException):
            logger.warning("Highlights GitHub fetch failed: %s", github_res)
        if isinstance(twitter_res, BaseException):
            logger.warning("Highlights Twitter fetch failed: %s", twitter_res)
        if isinstance(news_res, BaseException):
            logger.warning("Highlights news fetch failed: %s", news_res)

        return HighlightsResult(
            date=run_date,
            updated_at=now.isoformat(),
            github=github_entries,
            twitter=twitter_entries,
            news=news_entries,
        )

    async def fetch_top_github(
        self,
        client: httpx.AsyncClient,
        exclusions: ExclusionSet,
        *,
        date: str = "",
    ) -> List[HighlightEntry]:
        """Query GitHub repositories sorted by cumulative stargazers_count."""
        headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "Horizon-Aggregator",
        }
        token = os.getenv("GITHUB_TOKEN")
        if token:
            headers["Authorization"] = f"token {token}"

        per_page = min(max(self.config.limit * 5, 25), 100)
        try:
            response = await client.get(
                _GITHUB_SEARCH_URL,
                headers=headers,
                params={
                    "q": self.config.github_query,
                    "sort": "stars",
                    "order": "desc",
                    "per_page": str(per_page),
                },
            )
            response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("Highlights GitHub query failed: %s", exc)
            return []

        entries: List[HighlightEntry] = []
        seen_repos: Set[str] = set()
        for repo in payload.get("items") or []:
            if not isinstance(repo, dict):
                continue
            full_name = str(repo.get("full_name") or "").strip()
            if "/" not in full_name:
                continue
            repo_key = full_name.lower()
            if repo_key in seen_repos or repo_key in exclusions.github_repos:
                continue
            raw_url = str(repo.get("html_url") or f"https://github.com/{full_name}")
            if not _safe_url(raw_url) or exclusions.matches_url(raw_url):
                continue
            stars = _to_positive_int(repo.get("stargazers_count")) or 0
            if stars <= 0:
                continue
            forks = _to_positive_int(repo.get("forks_count"))
            seen_repos.add(repo_key)
            metrics: Dict[str, int] = {"stars_total": stars}
            if forks is not None:
                metrics["forks_total"] = forks
            entries.append(
                HighlightEntry(
                    key=f"github:highlights:{full_name}",
                    title=full_name,
                    url=raw_url,
                    source="github",
                    author=full_name.split("/")[0],
                    summary=_truncate_text(repo.get("description") or ""),
                    date=date,
                    metric_text=f"\u2b50 {_format_count(stars)}",
                    metric_kind="stars",
                    metric_value=float(stars),
                    metrics=metrics,
                )
            )
            if len(entries) >= self.config.limit:
                break

        return entries

    async def fetch_top_twitter(
        self,
        client: httpx.AsyncClient,
        exclusions: ExclusionSet,
        *,
        date: str = "",
        now: Optional[datetime] = None,
    ) -> List[HighlightEntry]:
        """Query top-liked X posts independently via Apify search_sort='Top'."""
        tw_cfg = self.twitter_config
        if not tw_cfg or not tw_cfg.enabled:
            return []
        if tw_cfg.mode != "apify":
            logger.info(
                "Highlights X query skipped (mode=%s; keyword search requires Apify).",
                tw_cfg.mode,
            )
            return []

        ref_now = now or datetime.now(timezone.utc)
        since = ref_now - timedelta(hours=self.config.twitter_lookback_hours)
        token = os.environ.get(tw_cfg.apify_token_env)
        if not token:
            logger.warning(
                "Apify token not found in env var '%s'; falling back to public X profile timelines.",
                tw_cfg.apify_token_env,
            )
            return await self._fetch_top_twitter_fxembed(
                client, exclusions, date=date, now=ref_now
            )

        scraper = TwitterScraper(tw_cfg, client)
        payload = {
            "source_mode": "search",
            "search_query": self.config.twitter_query,
            "search_sort": "Top",
            # The Scweet actor requires max_items >= 100. Asking for fewer is
            # rejected (or silently returns nothing), which used to leave the
            # X board empty for the default limit of 5.
            "max_items": max(100, self.config.limit * 6),
            "since": since.strftime("%Y-%m-%d"),
            "until": ref_now.strftime("%Y-%m-%d"),
        }
        run_id, dataset_id = await scraper._start_run_with_payload(token, payload)
        if not run_id or not dataset_id:
            return await self._twitter_fallback(
                client, exclusions, date=date, now=ref_now
            )
        if not await scraper._wait_for_run(token, run_id):
            return await self._twitter_fallback(
                client, exclusions, date=date, now=ref_now
            )
        rows = await scraper._fetch_dataset(token, dataset_id)

        candidates: List[tuple[tuple[int, int, int], HighlightEntry]] = []
        seen_ids: Set[str] = set()
        for raw in rows:
            if not isinstance(raw, dict) or raw.get("noResults"):
                continue
            item = scraper._parse_item(raw, since)
            if item is None:
                continue
            raw_url = str(item.url)
            if not _safe_url(raw_url):
                continue
            tweet_id = _extract_tweet_id(raw_url, item.metadata)
            if (
                item.id.lower() in exclusions.keys
                or (tweet_id and tweet_id in exclusions.tweet_ids)
                or exclusions.matches_url(raw_url)
            ):
                continue
            dedup_id = tweet_id or _normalize_url(raw_url)
            if not dedup_id or dedup_id in seen_ids:
                continue
            likes = _to_positive_int(item.metadata.get("favorite_count")) or 0
            retweets = _to_positive_int(item.metadata.get("retweet_count")) or 0
            replies = _to_positive_int(item.metadata.get("reply_count")) or 0
            if not (likes or retweets):
                continue
            seen_ids.add(dedup_id)

            parts = []
            metrics: Dict[str, int] = {}
            if likes:
                parts.append(f"\u2764\ufe0f {_format_count(likes)}")
                metrics["likes"] = likes
            if retweets:
                parts.append(f"\U0001f501 {_format_count(retweets)}")
                metrics["retweets"] = retweets
            if replies:
                metrics["replies"] = replies

            entry_date = item.published_at.strftime("%m-%d") if item.published_at else date
            candidates.append(
                (
                    (likes, retweets, replies),
                    HighlightEntry(
                        key=f"twitter:highlights:{dedup_id}",
                        title=item.title,
                        url=raw_url,
                        source="twitter",
                        author=item.author or "",
                        summary=_truncate_text(item.content or ""),
                        date=entry_date,
                        metric_text=" \u00b7 ".join(parts),
                        metric_kind="likes",
                        metric_value=float(likes or retweets),
                        metrics=metrics,
                    ),
                )
            )

        candidates.sort(key=lambda pair: pair[0], reverse=True)
        entries = [entry for _, entry in candidates[: self.config.limit]]
        if not entries:
            return await self._twitter_fallback(
                client, exclusions, date=date, now=ref_now
            )
        return entries

    async def _twitter_fallback(
        self,
        client: httpx.AsyncClient,
        exclusions: ExclusionSet,
        *,
        date: str,
        now: datetime,
    ) -> List[HighlightEntry]:
        entries = await self._fetch_top_twitter_fxembed(
            client, exclusions, date=date, now=now
        )
        if entries:
            logger.warning(
                "Highlights X query used the public FxTwitter profile fallback (%d posts).",
                len(entries),
            )
        else:
            logger.warning("Highlights X query returned no posts, including fallback.")
        return entries

    async def _fetch_top_twitter_fxembed(
        self,
        client: httpx.AsyncClient,
        exclusions: ExclusionSet,
        *,
        date: str,
        now: datetime,
    ) -> List[HighlightEntry]:
        """Fallback: rank recent posts from configured/public tech accounts by likes.

        Used when the Apify token is missing or rejected. FxTwitter exposes
        public profile timelines without credentials; replies/retweets are
        included as returned by X, then deduplicated and ranked by likes.
        """
        raw_handles: List[str] = []
        if self.twitter_config:
            raw_handles.extend(self.twitter_config.users)
        raw_handles.extend(self.config.twitter_fallback_users)
        handles: List[str] = []
        seen_handles: Set[str] = set()
        for raw in raw_handles:
            handle = str(raw).strip().lstrip("@")
            if not handle or handle.lower() in seen_handles:
                continue
            seen_handles.add(handle.lower())
            handles.append(handle)
        if not handles:
            return []

        since = now - timedelta(hours=self.config.twitter_lookback_hours)
        since_ts = int(since.timestamp())

        async def _get_timeline(handle: str) -> List[dict]:
            try:
                response = await client.get(
                    _FX_PROFILE_STATUSES_URL.format(handle=quote(handle, safe="")),
                    params={"count": "50", "since": str(since_ts)},
                )
                if response.status_code == 204:
                    return []
                response.raise_for_status()
                payload = response.json()
            except (httpx.HTTPError, ValueError):
                return []
            rows = payload.get("results") if isinstance(payload, dict) else None
            return rows if isinstance(rows, list) else []

        batches = await asyncio.gather(
            *(_get_timeline(handle) for handle in handles),
            return_exceptions=True,
        )
        rows: List[Any] = []
        for batch in batches:
            if isinstance(batch, list):
                rows.extend(batch)

        candidates: List[tuple[tuple[int, int, int], HighlightEntry]] = []
        seen_ids: Set[str] = set()
        for raw in rows:
            if not isinstance(raw, dict):
                continue
            text = " ".join(str(raw.get("text") or "").split())
            if not text:
                continue
            author_data = raw.get("author") if isinstance(raw.get("author"), dict) else {}
            screen_name = str(
                author_data.get("screen_name")
                or raw.get("handle")
                or "unknown"
            ).lstrip("@")
            tweet_id = str(raw.get("id") or "").strip().removeprefix("tweet-")
            raw_url = str(raw.get("url") or "")
            if not tweet_id:
                match = _TWEET_STATUS_RE.search(raw_url)
                tweet_id = match.group(1) if match else ""
            if not tweet_id:
                continue
            if not raw_url:
                raw_url = f"https://x.com/{screen_name}/status/{tweet_id}"
            if not _safe_url(raw_url):
                continue

            published_at: Optional[datetime] = None
            created_ts = raw.get("created_timestamp")
            if isinstance(created_ts, (int, float)):
                ts = float(created_ts)
            elif isinstance(created_ts, str) and created_ts.strip().replace(".", "", 1).isdigit():
                ts = float(created_ts.strip())
            else:
                ts = None
            if ts is not None:
                if ts >= 1e12:
                    ts /= 1000.0
                try:
                    published_at = datetime.fromtimestamp(ts, tz=timezone.utc)
                except (OverflowError, OSError, ValueError):
                    published_at = None
            if published_at is None:
                raw_created = str(raw.get("created_at") or "").strip()
                try:
                    published_at = datetime.strptime(
                        raw_created, "%a %b %d %H:%M:%S %z %Y"
                    )
                except ValueError:
                    continue
            if published_at.tzinfo is None:
                published_at = published_at.replace(tzinfo=timezone.utc)
            if published_at < since:
                continue

            if (
                f"twitter:tweet:{tweet_id}".lower() in exclusions.keys
                or tweet_id in exclusions.tweet_ids
                or tweet_id in seen_ids
                or exclusions.matches_url(raw_url)
            ):
                continue
            seen_ids.add(tweet_id)

            likes = _to_positive_int(raw.get("likes")) or 0
            reposts = (
                _to_positive_int(raw.get("reposts") or raw.get("retweets")) or 0
            )
            replies = _to_positive_int(raw.get("replies")) or 0
            if not (likes or reposts):
                continue

            parts = []
            metrics: Dict[str, int] = {}
            if likes:
                parts.append(f"\u2764\ufe0f {_format_count(likes)}")
                metrics["likes"] = likes
            if reposts:
                parts.append(f"\U0001f501 {_format_count(reposts)}")
                metrics["retweets"] = reposts
            if replies:
                metrics["replies"] = replies

            title_body = text[:50]
            if len(text) > 50:
                title_body += "..."
            entry_date = published_at.strftime("%m-%d") or date
            candidates.append(
                (
                    (likes, reposts, replies),
                    HighlightEntry(
                        key=f"twitter:highlights:{tweet_id}",
                        title=f"@{screen_name}: {title_body}",
                        url=raw_url,
                        source="twitter",
                        author=str(author_data.get("name") or screen_name),
                        summary=_truncate_text(text),
                        date=entry_date,
                        metric_text=" \u00b7 ".join(parts),
                        metric_kind="likes",
                        metric_value=float(likes or reposts),
                        metrics=metrics,
                    ),
                )
            )

        candidates.sort(key=lambda pair: pair[0], reverse=True)
        return [entry for _, entry in candidates[: self.config.limit]]

    async def fetch_top_news(
        self,
        client: httpx.AsyncClient,
        exclusions: ExclusionSet,
        *,
        date: str = "",
    ) -> List[HighlightEntry]:
        """Query top-upvoted live Hacker News stories independently."""
        try:
            response = await client.get(f"{_HN_BASE_URL}/topstories.json")
            response.raise_for_status()
            story_ids = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("Highlights HN topstories fetch failed: %s", exc)
            return []

        if not isinstance(story_ids, list):
            return []
        selected_ids = story_ids[: self.config.hackernews_top_stories]

        async def _get_story(story_id: Any) -> Optional[dict]:
            try:
                resp = await client.get(f"{_HN_BASE_URL}/item/{story_id}.json")
                resp.raise_for_status()
                data = resp.json()
                return data if isinstance(data, dict) else None
            except (httpx.HTTPError, ValueError):
                return None

        stories = await asyncio.gather(*(_get_story(sid) for sid in selected_ids))
        candidates: List[tuple[tuple[int, int], HighlightEntry]] = []
        seen_urls: Set[str] = set()
        for story in stories:
            if not story or story.get("deleted") or story.get("dead"):
                continue
            if story.get("type", "story") != "story":
                continue
            story_id = story.get("id")
            title = str(story.get("title") or "").strip()
            if not story_id or not title:
                continue
            hn_url = f"https://news.ycombinator.com/item?id={story_id}"
            raw_url = str(story.get("url") or hn_url)
            if not _safe_url(raw_url):
                continue
            item_key = f"hackernews:story:{story_id}"
            if (
                item_key in exclusions.keys
                or exclusions.matches_url(raw_url)
                or exclusions.matches_url(hn_url)
            ):
                continue
            norm = _normalize_url(raw_url)
            if norm in seen_urls:
                continue
            score = _to_positive_int(story.get("score")) or 0
            comments = _to_positive_int(story.get("descendants")) or 0
            if score <= 0:
                continue
            seen_urls.add(norm)

            metric_text = f"\u25b2 {_format_count(score)}"
            metrics: Dict[str, int] = {"upvotes": score}
            if comments:
                metric_text += f" \u00b7 \U0001f4ac {_format_count(comments)}"
                metrics["comments"] = comments
            ts = story.get("time")
            entry_date = (
                datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%m-%d")
                if isinstance(ts, (int, float))
                else date
            )
            candidates.append(
                (
                    (score, comments),
                    HighlightEntry(
                        key=f"hackernews:highlights:{story_id}",
                        title=title,
                        url=raw_url,
                        source="hackernews",
                        author=str(story.get("by") or ""),
                        date=entry_date,
                        metric_text=metric_text,
                        metric_kind="upvotes",
                        metric_value=float(score),
                        metrics=metrics,
                    ),
                )
            )

        candidates.sort(key=lambda pair: pair[0], reverse=True)
        return [entry for _, entry in candidates[: self.config.limit]]


def write_highlights_file(result: HighlightsResult, output_path: Path) -> Path:
    """Persist HighlightsResult as Jekyll data JSON atomically."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = output_path.with_suffix(".json.tmp")
    tmp_path.write_text(
        json.dumps(result.to_dict(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    tmp_path.replace(output_path)
    return output_path
