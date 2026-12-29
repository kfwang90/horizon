import asyncio
import json
import os
from datetime import datetime, timedelta, timezone

import httpx

from src.models import HighlightsConfig, TwitterConfig
from src.services.highlights import (
    _PUBLIC_TWITTER_USER_AGENT,
    _parse_nitter_profile_html,
    HighlightsFetcher,
)


async def main():
    cfg = json.load(open("data/config.github.json", encoding="utf-8"))
    highlights_cfg = HighlightsConfig(**cfg.get("highlights", {}))
    tw_cfg = TwitterConfig(**cfg.get("sources", {}).get("twitter", {}))
    now = datetime.now(timezone.utc)
    fetcher = HighlightsFetcher(highlights_cfg, twitter_config=tw_cfg)
    handles = fetcher._public_twitter_handles()
    all_rows = []
    per_handle = {}
    async with httpx.AsyncClient(timeout=30.0) as client:
        for handle in handles:
            resp = await client.get(
                f"https://nitter.cf/{handle}",
                headers={"User-Agent": _PUBLIC_TWITTER_USER_AGENT},
                timeout=20.0,
            )
            rows = _parse_nitter_profile_html(resp.text) if resp.status_code == 200 else []
            all_rows.extend(rows)
            per_handle[handle] = {
                "rows": len(rows),
                "72h": sum(1 for r in rows if r["published_at"] >= now - timedelta(hours=72) and (r["likes"] or r["retweets"])),
                "7d": sum(1 for r in rows if r["published_at"] >= now - timedelta(days=7) and (r["likes"] or r["retweets"])),
                "14d": sum(1 for r in rows if r["published_at"] >= now - timedelta(days=14) and (r["likes"] or r["retweets"])),
            }
    # unique ids across window
    def unique(hours):
        seen = set()
        for r in all_rows:
            if r["published_at"] >= now - timedelta(hours=hours) and (r["likes"] or r["retweets"]):
                seen.add(r["tweet_id"])
        return len(seen)
    out = {
        "now": now.isoformat(),
        "per_handle": per_handle,
        "unique": {h: unique(h) for h in (72, 168, 336, 720)},
    }
    with open("nitter-debug.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)


asyncio.run(main())
