"""Daily summary generation — pure programmatic rendering."""

import html
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional
from urllib.parse import quote, urlsplit

from .localization import normalize_language
from ..models import ContentItem, SourceType


_CJK = r"[\u4e00-\u9fff\u3400-\u4dbf]"
_ASCII = r"[A-Za-z0-9]"
_MARKDOWN_SPECIAL = re.compile(r"([\\`*_{}\[\]()<>#!|])")
_MARKDOWN_BLOCK_START = re.compile(r"(?m)^( {0,3})(>|[-+] |\d+[.)] )")
_URL_SAFE_CHARS = ":/?#[]@!$&'*,;=~%+"


def _escape_markdown(value: object) -> str:
    """Render untrusted text literally while retaining its readable content."""
    escaped = html.escape(str(value), quote=True)
    escaped = _MARKDOWN_SPECIAL.sub(r"\\\1", escaped)
    return _MARKDOWN_BLOCK_START.sub(r"\1\\\2", escaped)


def _safe_url(value: object) -> Optional[str]:
    """Return an HTML/Markdown-safe HTTP(S) URL, or None for unsafe URLs."""
    raw = str(value).strip()
    if not raw or any(ord(char) < 32 or ord(char) == 127 for char in raw):
        return None
    try:
        parsed = urlsplit(raw)
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
            return None
        parsed.port
    except (TypeError, ValueError):
        return None
    encoded = quote(raw, safe=_URL_SAFE_CHARS)
    return html.escape(encoded, quote=True)


def _pangu(text: str) -> str:
    """Insert a space between CJK and ASCII letters/digits (Pangu spacing)."""
    text = re.sub(rf"({_CJK})({_ASCII})", r"\1 \2", text)
    text = re.sub(rf"({_ASCII})({_CJK})", r"\1 \2", text)
    return text


HIGHLIGHTS_LIMIT = 5
_GITHUB_SOURCES = {SourceType.GITHUB, SourceType.OSSINSIGHT}
_TWITTER_SOURCES = {SourceType.TWITTER}
_COMMUNITY_SCORE_SOURCES = {SourceType.HACKERNEWS, SourceType.REDDIT}
_NEWS_SOURCES = {
    SourceType.HACKERNEWS,
    SourceType.REDDIT,
    SourceType.RSS,
    SourceType.GDELT,
    SourceType.GOOGLE_NEWS,
    SourceType.TELEGRAM,
    SourceType.OPENBB,
}


def _to_positive_int(value: object) -> Optional[int]:
    """Coerce a positive integer metric, rejecting booleans and invalid values."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value if value > 0 else None
    if isinstance(value, float):
        return int(value) if value > 0 else None
    if isinstance(value, str):
        cleaned = value.replace(",", "").strip()
        if cleaned.isdigit():
            parsed = int(cleaned)
            return parsed if parsed > 0 else None
    return None


def _format_count(value: int) -> str:
    """Format large engagement numbers compactly (e.g. 12400 -> 12.4k)."""
    if value >= 1_000_000:
        scaled = value / 1_000_000
        return f"{scaled:.0f}M" if scaled >= 100 or scaled.is_integer() else f"{scaled:.1f}M"
    if value >= 1_000:
        scaled = value / 1_000
        return f"{scaled:.0f}k" if scaled >= 100 or scaled.is_integer() else f"{scaled:.1f}k"
    return str(value)


def _score_value(score: float | str) -> float:
    """Return a sortable numeric AI score, or -1.0 when missing."""
    if isinstance(score, (int, float)) and not isinstance(score, bool):
        return float(score)
    return -1.0


def extract_item_metrics(item: ContentItem) -> Dict[str, int]:
    """Extract positive engagement metrics from a ContentItem's metadata."""
    meta = item.metadata or {}
    metrics: Dict[str, int] = {}

    if item.source_type in _GITHUB_SOURCES:
        for dest, src in (
            ("stars_total", "stars_total"),
            ("stars_today", "stars_today"),
            ("stars_gained", "stars_gained"),
        ):
            val = _to_positive_int(meta.get(src))
            if val is not None:
                metrics[dest] = val
    elif item.source_type in _TWITTER_SOURCES:
        for dest, src in (
            ("likes", "favorite_count"),
            ("retweets", "retweet_count"),
            ("replies", "reply_count"),
            ("views", "view_count"),
        ):
            val = _to_positive_int(meta.get(src))
            if val is not None:
                metrics[dest] = val
    elif item.source_type in _COMMUNITY_SCORE_SOURCES:
        upvotes = _to_positive_int(meta.get("score"))
        if upvotes is not None:
            metrics["upvotes"] = upvotes
        comments = _to_positive_int(meta.get("descendants")) or _to_positive_int(
            meta.get("comment_count")
        )
        if comments is not None:
            metrics["comments"] = comments
    elif item.source_type == SourceType.YOUTUBE:
        views = _to_positive_int(meta.get("view_count"))
        if views is not None:
            metrics["views"] = views

    return metrics


LABELS = {
    "en": {
        "header": "Horizon Daily",
        "source": "Source",
        "background": "Background",
        "discussion": "Discussion",
        "references": "References",
        "tags": "Tags",
        "highlights": "Top Highlights",
        "highlights_github": "Top Starred GitHub",
        "highlights_twitter": "Most Liked on X",
        "highlights_news": "Top News",
        "today": "today",
        "selected_items": "Showing {selected} of {total} fetched items.",
        "empty_analyzed": "Analyzed {total} items, but none met the importance threshold.",
        "empty_body": (
            "No significant developments today. This might indicate:\n"
            "- A quiet day in your tracked sources\n"
            "- The AI score threshold is too high\n"
            "- Your information sources need expansion\n\n"
            "Consider:\n"
            "1. Lowering the configured profile threshold\n"
            "2. Adding more diverse information sources\n"
            "3. Checking if the AI model is working correctly\n"
        ),
    },
    "zh": {
        "header": "Horizon 每日速递",
        "source": "来源",
        "background": "背景",
        "discussion": "社区讨论",
        "references": "参考链接",
        "tags": "标签",
        "highlights": "热门榜单",
        "highlights_github": "GitHub Star 最多",
        "highlights_twitter": "X 点赞最多",
        "highlights_news": "热门新闻",
        "today": "今日",
        "selected_items": "今日抓取 {total} 条内容，收录 {selected} 条。",
        "empty_analyzed": "已分析 {total} 条内容，但没有达到重要性阈值的条目。",
        "empty_body": (
            "今日暂无重要动态，可能原因：\n"
            "- 今天关注的信息源较平静\n"
            "- AI 评分阈值设置过高\n"
            "- 信息源种类有待扩充\n\n"
            "建议：\n"
            "1. 降低当前 Profile 的过滤阈值\n"
            "2. 添加更多多样化的信息源\n"
            "3. 检查 AI 模型是否正常工作\n"
        ),
    },
}


@dataclass(frozen=True)
class SummaryItemView:
    item: ContentItem
    index: int
    global_index: int
    group_count: int
    title: str
    score: float | str
    anchor_id: str


@dataclass(frozen=True)
class SummaryHighlightItem:
    item_view: Optional[SummaryItemView] = None
    metric_text: str = ""
    metric_kind: str = "score"
    metric_value: float = 0.0
    title: Optional[str] = None
    url: Optional[str] = None


@dataclass(frozen=True)
class SummaryHighlightGroup:
    id: str
    title: str
    items: List[SummaryHighlightItem]


@dataclass(frozen=True)
class SummaryGroupView:
    profile_id: str
    name: str
    items: List[SummaryItemView]


@dataclass(frozen=True)
class DailySummaryView:
    groups: List[SummaryGroupView]
    item_count: int
    highlights: List[SummaryHighlightGroup] = field(default_factory=list)


class DailySummarizer:
    """Generates daily Markdown summaries from pre-analyzed content items."""

    def __init__(
        self,
        profile_names: Optional[Dict[str, Dict[str, str]]] = None,
        profile_order: Optional[List[str]] = None,
    ):
        self.profile_names = profile_names or {}
        self.profile_order = profile_order or []

    @staticmethod
    def _profile_id(item: ContentItem) -> str:
        if item.processing:
            return item.processing.classification.profile
        return item.profile if isinstance(item.profile, str) else "unclassified"

    def profile_name(self, profile_id: str, language: str) -> str:
        names = self.profile_names.get(profile_id, {})
        return names.get(
            language,
            names.get(
                "default",
                profile_id.replace("-", " ").replace("_", " ").title(),
            ),
        )

    def build_view(
        self,
        items: List[ContentItem],
        language: str,
        highlights: Optional[List[SummaryHighlightGroup]] = None,
    ) -> DailySummaryView:
        grouped_items: Dict[str, List[ContentItem]] = {}
        for item in items:
            grouped_items.setdefault(self._profile_id(item), []).append(item)

        ordered_groups = list(grouped_items.items())
        if self.profile_order:
            order = {
                profile_id: index
                for index, profile_id in enumerate(self.profile_order)
            }
            ordered_groups = sorted(
                ordered_groups,
                key=lambda group: order.get(group[0], len(order)),
            )

        groups = []
        global_index = 1
        for profile_id, profile_items in ordered_groups:
            view_items = []
            for index, item in enumerate(profile_items, start=1):
                artifact = (
                    item.processing.artifacts.get(language)
                    if item.processing
                    else None
                )
                analysis = item.processing.analysis if item.processing else None
                view_items.append(
                    SummaryItemView(
                        item=item,
                        index=index,
                        global_index=global_index,
                        group_count=len(profile_items),
                        title=normalize_language(
                            artifact.title if artifact else item.title, language
                        ),
                        score=(
                            analysis.score
                            if analysis and analysis.score is not None
                            else "?"
                        ),
                        anchor_id=self._item_anchor(profile_id, index),
                    )
                )
                global_index += 1
            groups.append(
                SummaryGroupView(
                    profile_id=profile_id,
                    name=normalize_language(
                        self.profile_name(profile_id, language), language
                    ),
                    items=view_items,
                )
            )
        return DailySummaryView(
            groups=groups,
            item_count=len(items),
            highlights=list(highlights) if highlights else [],
        )

    @staticmethod
    def build_highlights(
        view_items: List[SummaryItemView],
        language: str,
        limit: int = HIGHLIGHTS_LIMIT,
    ) -> List[SummaryHighlightGroup]:
        """Rank items into Top Highlights sub-boards (GitHub, X, Hot News)."""
        labels = LABELS.get(language, LABELS["en"])
        highlights: List[SummaryHighlightGroup] = []

        # 1. Top starred GitHub projects
        gh_candidates = []
        for view_item in view_items:
            if view_item.item.source_type not in _GITHUB_SOURCES:
                continue
            metrics = extract_item_metrics(view_item.item)
            stars_total = metrics.get("stars_total", 0)
            stars_today = metrics.get("stars_today", 0)
            stars_gained = metrics.get("stars_gained", 0)
            if not (stars_total or stars_today or stars_gained):
                continue
            delta = stars_today or stars_gained
            if stars_total and delta:
                metric_text = f"\u2b50 {_format_count(stars_total)} (+{_format_count(delta)})"
            elif stars_total:
                metric_text = f"\u2b50 {_format_count(stars_total)}"
            elif stars_today:
                metric_text = f"\u2b50 +{_format_count(stars_today)} {labels['today']}"
            else:
                metric_text = f"\u2b50 +{_format_count(stars_gained)}"
            sort_key = (stars_total, delta, _score_value(view_item.score))
            gh_candidates.append(
                (
                    sort_key,
                    SummaryHighlightItem(
                        item_view=view_item,
                        metric_text=metric_text,
                        metric_kind="stars",
                        metric_value=float(stars_total or delta),
                    ),
                )
            )
        if gh_candidates:
            gh_candidates.sort(key=lambda entry: entry[0], reverse=True)
            highlights.append(
                SummaryHighlightGroup(
                    id="github",
                    title=labels["highlights_github"],
                    items=[entry[1] for entry in gh_candidates[:limit]],
                )
            )

        # 2. Most liked X / Twitter posts
        tw_candidates = []
        for view_item in view_items:
            if view_item.item.source_type not in _TWITTER_SOURCES:
                continue
            metrics = extract_item_metrics(view_item.item)
            likes = metrics.get("likes", 0)
            retweets = metrics.get("retweets", 0)
            replies = metrics.get("replies", 0)
            if not (likes or retweets):
                continue
            parts = []
            if likes:
                parts.append(f"\u2764\ufe0f {_format_count(likes)}")
            if retweets:
                parts.append(f"\U0001f501 {_format_count(retweets)}")
            sort_key = (likes, retweets, replies, _score_value(view_item.score))
            tw_candidates.append(
                (
                    sort_key,
                    SummaryHighlightItem(
                        item_view=view_item,
                        metric_text=" \u00b7 ".join(parts),
                        metric_kind="likes",
                        metric_value=float(likes or retweets),
                    ),
                )
            )
        if tw_candidates:
            tw_candidates.sort(key=lambda entry: entry[0], reverse=True)
            highlights.append(
                SummaryHighlightGroup(
                    id="twitter",
                    title=labels["highlights_twitter"],
                    items=[entry[1] for entry in tw_candidates[:limit]],
                )
            )

        # 3. Top news / community discussions
        news_candidates = []
        for view_item in view_items:
            if view_item.item.source_type not in _NEWS_SOURCES:
                continue
            metrics = extract_item_metrics(view_item.item)
            upvotes = metrics.get("upvotes", 0)
            comments = metrics.get("comments", 0)
            ai_score = _score_value(view_item.score)
            if upvotes:
                metric_text = f"\u25b2 {_format_count(upvotes)}"
                if comments:
                    metric_text += f" \u00b7 \U0001f4ac {_format_count(comments)}"
                metric_kind = "upvotes"
                metric_value = float(upvotes)
            elif view_item.score != "?":
                metric_text = f"\u2b50\ufe0f {view_item.score}/10"
                metric_kind = "score"
                metric_value = ai_score
            else:
                metric_text = ""
                metric_kind = "score"
                metric_value = 0.0
            sort_key = (1 if upvotes else 0, upvotes, ai_score)
            news_candidates.append(
                (
                    sort_key,
                    SummaryHighlightItem(
                        item_view=view_item,
                        metric_text=metric_text,
                        metric_kind=metric_kind,
                        metric_value=metric_value,
                    ),
                )
            )
        if news_candidates:
            news_candidates.sort(key=lambda entry: entry[0], reverse=True)
            highlights.append(
                SummaryHighlightGroup(
                    id="news",
                    title=labels["highlights_news"],
                    items=[entry[1] for entry in news_candidates[:limit]],
                )
            )

        return highlights

    @staticmethod
    def format_highlights_markdown(
        highlights: List[SummaryHighlightGroup],
        language: str,
        *,
        use_external_urls: bool = False,
        heading_level: int = 2,
    ) -> str:
        """Render highlight boards as Markdown."""
        if not highlights:
            return ""
        labels = LABELS.get(language, LABELS["en"])
        section_title = _escape_markdown(labels["highlights"])
        if language == "zh":
            section_title = _pangu(section_title)

        lines = [f"{'#' * heading_level} {section_title}"]
        sub_heading = "#" * min(heading_level + 1, 6)
        for group in highlights:
            group_title = _escape_markdown(group.title)
            if language == "zh":
                group_title = _pangu(group_title)
            lines.extend(["", f"{sub_heading} {group_title}", ""])
            for idx, entry in enumerate(group.items, start=1):
                view_item = entry.item_view
                raw_title = entry.title if entry.title is not None else (view_item.title if view_item else "")
                title = _escape_markdown(raw_title)
                if language == "zh":
                    title = _pangu(title)
                if use_external_urls or view_item is None:
                    raw_url = entry.url if entry.url is not None else (view_item.item.url if view_item else "")
                    url = _safe_url(raw_url)
                    title_link = f"[{title}]({url})" if url else title
                else:
                    title_link = f"[{title}](#{view_item.anchor_id})"
                suffix = f" \u00b7 {entry.metric_text}" if entry.metric_text else ""
                lines.append(f"{idx}. {title_link}{suffix}")

        return normalize_language("\n".join(lines), language)

    @staticmethod
    def _item_anchor(profile_id: str, index: int) -> str:
        safe_profile_id = re.sub(r"[^a-zA-Z0-9_-]+", "-", profile_id).strip("-")
        return f"item-{safe_profile_id or 'unclassified'}-{index}"

    async def generate_summary(
        self,
        items: List[ContentItem],
        date: str,
        total_fetched: int,
        language: str = "en",
        highlights: Optional[List[SummaryHighlightGroup]] = None,
    ) -> str:
        """Generate daily summary in Markdown format.

        Items are rendered in score-descending order (already sorted by orchestrator).

        Args:
            items: High-scoring content items (already enriched)
            date: Date string (YYYY-MM-DD)
            total_fetched: Total number of items fetched before filtering
            language: Output language, either "en" or "zh"
            highlights: Optional independent Top Highlights boards

        Returns:
            str: Markdown formatted summary
        """
        labels = LABELS.get(language, LABELS["en"])

        if not items:
            return self._generate_empty_summary(date, total_fetched, labels)

        header = (
            f"# {labels['header']} - {date}\n\n"
            f"> {labels['selected_items'].format(total=total_fetched, selected=len(items))}\n\n"
            "---\n\n"
        )

        toc_sections = []
        body_sections = []
        view = self.build_view(items, language, highlights=highlights)
        for group in view.groups:
            profile_name = _escape_markdown(group.name)
            if language == "zh":
                profile_name = _pangu(profile_name)
            toc_entries = [f"**{profile_name}**"]
            for view_item in group.items:
                title = _escape_markdown(view_item.title)
                if language == "zh":
                    title = _pangu(title)
                toc_entries.append(
                    f"{view_item.index}. [{title}](#{view_item.anchor_id}) "
                    f"\u2b50\ufe0f {view_item.score}/10"
                )
            toc_sections.append("\n".join(toc_entries))
            body_sections.append(f"## {profile_name}\n\n")
            body_sections.extend(
                self._format_item(
                    view_item.item,
                    labels,
                    language,
                    view_item.index,
                    heading_level=3,
                    anchor_id=view_item.anchor_id,
                    title_override=view_item.title,
                    score_override=view_item.score,
                )
                for view_item in group.items
            )

        toc = "\n\n".join(toc_sections) + "\n\n---\n\n"
        highlights_md = self.format_highlights_markdown(
            view.highlights, language, use_external_urls=True
        )
        highlights_section = f"{highlights_md}\n\n---\n\n" if highlights_md else ""
        return normalize_language(
            header + toc + highlights_section + "".join(body_sections), language
        )

    def generate_webhook_overview(
        self,
        items: List[ContentItem],
        date: str,
        total_fetched: int,
        language: str = "en",
    ) -> str:
        """Generate a compact overview for multi-message webhook delivery."""
        labels = LABELS.get(language, LABELS["en"])
        if not items:
            return self._generate_empty_summary(date, total_fetched, labels)

        if language == "zh":
            header = (
                f"# {labels['header']} - {date}\n\n"
                f"> 从 {total_fetched} 条内容中筛选出 {len(items)} 条重要资讯。\n\n"
                "下面会按内容逐条发送详情，你可以只看感兴趣的标题。\n\n"
            )
        else:
            header = (
                f"# {labels['header']} - {date}\n\n"
                f"> Selected {len(items)} important items from {total_fetched} fetched items.\n\n"
                "Details will be sent item by item so you can read only the topics you care about.\n\n"
            )

        sections = []
        view = self.build_view(items, language)
        for group in view.groups:
            profile_name = _escape_markdown(group.name)
            if language == "zh":
                profile_name = _pangu(profile_name)
            entries = [f"**{profile_name}**"]
            for view_item in group.items:
                title = _escape_markdown(view_item.title)
                if language == "zh":
                    title = _pangu(title)
                url = _safe_url(view_item.item.url)
                title_link = f"[{title}]({url})" if url else title
                entries.append(
                    f"{view_item.index}. {title_link} "
                    f"\u2b50\ufe0f {view_item.score}/10"
                )
            sections.append("\n".join(entries))

        return normalize_language(header + "\n\n".join(sections), language)

    def generate_webhook_item(
        self,
        item: ContentItem,
        language: str,
        index: int,
        total: int,
        *,
        title: Optional[str] = None,
        score: float | str | None = None,
    ) -> str:
        """Generate one item message for multi-message webhook delivery."""
        labels = LABELS.get(language, LABELS["en"])
        prefix = f"第 {index}/{total} 条\n\n" if language == "zh" else f"Item {index}/{total}\n\n"
        return normalize_language(
            prefix
            + self._format_item(
                item,
                labels,
                language,
                index,
                title_override=title,
                score_override=score,
            ).rstrip("-\n "),
            language,
        )

    def _format_item(
        self,
        item: ContentItem,
        labels: dict,
        language: str,
        index: int,
        *,
        heading_level: int = 2,
        anchor_id: Optional[str] = None,
        title_override: Optional[str] = None,
        score_override: float | str | None = None,
    ) -> str:
        """Format a single ContentItem into Markdown."""
        artifact = item.processing.artifacts.get(language) if item.processing else None
        analysis = item.processing.analysis if item.processing else None
        _title = title_override or (artifact.title if artifact else item.title)
        title = _escape_markdown(_title)
        raw_url = str(item.url)
        url = _safe_url(raw_url)
        score = (
            score_override
            if score_override is not None
            else analysis.score
            if analysis and analysis.score is not None
            else "?"
        )
        meta = item.metadata

        summary = analysis.summary if not artifact and analysis else ""
        primary_block = (
            next((block for block in artifact.blocks if block.primary), None)
            if artifact
            else None
        )

        summary = _escape_markdown(summary)
        primary_content = (
            _escape_markdown(primary_block.content) if primary_block else ""
        )

        if language == "zh":
            title = _pangu(title)
            summary = _pangu(summary)
            primary_content = _pangu(primary_content)

        # Source line with parts joined by " · ", link appended at end
        source_type = item.source_type.value
        source_parts = [_escape_markdown(source_type)]
        if meta.get("subreddit"):
            source_parts.append(_escape_markdown(f"r/{meta['subreddit']}"))
        if meta.get("feed_name"):
            source_parts.append(_escape_markdown(meta["feed_name"]))
        else:
            source_parts.append(_escape_markdown(item.author or "unknown"))
        if item.published_at:
            if language == "zh":
                source_parts.append(
                    f"{item.published_at.month}月{item.published_at.day}日 "
                    f"{item.published_at:%H:%M}"
                )
            else:
                day = item.published_at.strftime("%d").lstrip("0")
                source_parts.append(item.published_at.strftime(f"%b {day}, %H:%M"))
        source_line = " \u00b7 ".join(source_parts)  # ·

        discussion_url = meta.get("discussion_url")
        if discussion_url:
            safe_discussion_url = _safe_url(discussion_url)
            if safe_discussion_url and str(discussion_url) != raw_url:
                source_line += f' · [{labels["discussion"]}]({safe_discussion_url})'

        title_link = f"[{title}]({url})" if url else title

        lines = [
            f'<a id="{anchor_id or f"item-{index}"}"></a>',
            f"{'#' * heading_level} {title_link} \u2b50\ufe0f {score}/10",  # ⭐️
        ]
        if summary.strip():
            lines.extend(["", summary])
        if primary_content.strip():
            lines.extend(["", primary_content])
        lines.extend(["", source_line])

        if artifact:
            for block in artifact.blocks:
                if block.primary:
                    continue
                block_title = _escape_markdown(block.title)
                block_content = _escape_markdown(block.content)
                if language == "zh":
                    block_title = _pangu(block_title)
                    block_content = _pangu(block_content)
                lines.extend(["", f"**「{block_title}」** {block_content}"])

        sources = artifact.sources if artifact else []
        if sources:
            reference_items = []
            for source in sources:
                reference_title = html.escape(source.title, quote=True)
                reference_url = _safe_url(source.url)
                if reference_url:
                    reference_items.append(f'<li><a href="{reference_url}">{reference_title}</a></li>\n')
                else:
                    reference_items.append(f"<li>{reference_title}</li>\n")
            items_html = "".join(reference_items)
            lines += [
                "",
                f'<details><summary>{labels["references"]}</summary>\n<ul>\n{items_html}\n</ul>\n</details>',
            ]

        if analysis and analysis.tags:
            tags_str = ", ".join([f"`#{_escape_markdown(t)}`" for t in analysis.tags])
            lines.append("")
            lines.append(f"**{labels['tags']}**: {tags_str}")

        lines.append("")
        lines.append("---")

        return "\n".join(lines) + "\n\n"

    def _generate_empty_summary(self, date: str, total_fetched: int, labels: dict) -> str:
        """Generate summary when no high-scoring items were found."""
        return (
            f"# {labels['header']} - {date}\n\n"
            f"> {labels['empty_analyzed'].format(total=total_fetched)}\n\n"
            + labels["empty_body"]
        )
