import asyncio
import json
import os
from datetime import datetime, timezone

import httpx

from src.models import HighlightsConfig, TwitterConfig
from src.services.highlights import (
    ExclusionSet,
    HighlightsFetcher,
    _PUBLIC_TWITTER_USER_AGENT,
    _parse_nitter_profile_html,
)


async def main():
    cfg = json.load(open("data/config.github.json", encoding="utf-8"))
    highlights_cfg = HighlightsConfig(**cfg.get("highlights", {}))
    tw_cfg = TwitterConfig(**cfg.get("sources", {}).get("twitter", {}))
    os.environ.pop("APIFY_TOKEN", None)
    now = datetime.now(timezone.utc)
    since = now.replace(hour=0, minute=0, second=0, microsecond=0)
    from datetime import timedelta
    since = now - timedelta(hours=highlights_cfg.twitter_lookback_hours)
    fetcher = HighlightsFetcher(highlights_cfg, twitter_config=tw_cfg)
    handles = fetcher._public_twitter_handles()
    per_handle = {}
    async with httpx.AsyncClient(timeout=30.0) as client:
        entries = await fetcher._fetch_top_twitter_nitter(
            client, ExclusionSet(), date=now.strftime("%Y-%m-%d"), now=now
        )
        for handle in handles:
            try:
                resp = await client.get(
                    f"https://nitter.cf/{handle}",
                    headers={"User-Agent": _PUBLIC_TWITTER_USER_AGENT},
                    timeout=20.0,
                )
                rows = _parse_nitter_profile_html(resp.text) if resp.status_code == 200 else []
                info = {
                    "status": resp.status_code,
                    "len": len(resp.text),
                    "rows": len(rows),
                    "recent": sum(1 for r in rows if r["published_at"] >= since),
                    "with_engagement": sum(
                        1 for r in rows
                        if r["published_at"] >= since and (r["likes"] or r["retweets"])
                    ),
                    "dates": [r["published_at"].isoformat() for r in rows[:3]],
                    "sample_title": (rows[0]["text"][:80] if rows else None),
                    "sample_likes": (rows[0]["likes"] if rows else None),
                }
            except Exception as exc:
                info = {"error": repr(exc)}
            per_handle[handle] = info
    out = {
        "now": now.isoformat(),
        "since": since.isoformat(),
        "handles": handles,
        "count": len(entries),
        "per_handle": per_handle,
        "entries": [
            {
                "title": e.title,
                "url": e.url,
                "date": e.date,
                "metric_text": e.metric_text,
            }
            for e in entries[:20]
        ],
    }
    with open("nitter-debug.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)


asyncio.run(main())
