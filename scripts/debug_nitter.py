import asyncio
import json
import os
from datetime import datetime, timezone

import httpx

from src.models import HighlightsConfig, TwitterConfig
from src.services.highlights import ExclusionSet, HighlightsFetcher


async def main():
    cfg = json.load(open("data/config.github.json", encoding="utf-8"))
    highlights_cfg = HighlightsConfig(**cfg.get("highlights", {}))
    tw_cfg = TwitterConfig(**cfg.get("sources", {}).get("twitter", {}))
    os.environ.pop("APIFY_TOKEN", None)
    now = datetime.now(timezone.utc)
    async with httpx.AsyncClient(timeout=30.0) as client:
        fetcher = HighlightsFetcher(highlights_cfg, twitter_config=tw_cfg)
        entries = await fetcher.fetch_top_twitter(
            client, ExclusionSet(), date=now.strftime("%Y-%m-%d"), now=now
        )
    out = {
        "now": now.isoformat(),
        "count": len(entries),
        "entries": [
            {
                "title": e.title,
                "url": e.url,
                "author": e.author,
                "date": e.date,
                "metric_text": e.metric_text,
                "metrics": e.metrics,
            }
            for e in entries
        ],
    }
    with open("nitter-debug.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)


asyncio.run(main())
