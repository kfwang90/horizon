"""前端资源的约定（回归保护）。

日报详情页的锚点跳转踩过一个坑：条目锚点是 ``<p><a id="item-1"></a></p>``，
如果这条规则写成 ``display: none``，锚点就没有盒子，浏览器滚不到它，
目录里的链接点了「没反应」。所以这里把两处约定固定下来：

* ``horizon.css`` 只把空锚点段落压成 0 高度，不用 ``display: none``；
* ``horizon.js`` 自己接管页内锚点点击（preventDefault + 滚动），
  并给外链/「近期消息」标题加上新标签页打开。
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSS = (ROOT / "docs" / "assets" / "css" / "horizon.css").read_text(encoding="utf-8")
JS = (ROOT / "docs" / "assets" / "js" / "horizon.js").read_text(encoding="utf-8")


def test_empty_anchor_paragraph_keeps_a_box():
    """锚点段落不能 display:none，否则浏览器无法滚动到该锚点。"""
    assert ".post-detail p:has(> a:not([href]):only-child)" in CSS
    rule = CSS.split(".post-detail p:has(> a:not([href]):only-child)", 1)[1].split("}", 1)[0]
    assert "display: none" not in rule
    assert "height: 0" in rule


def test_scroll_targets_leave_room_for_the_sticky_nav():
    assert ".post-detail .hz-item { scroll-margin-top:" in CSS
    assert ".post-detail h3 { scroll-margin-top:" in CSS


def test_anchor_click_is_handled_by_the_page():
    assert "function handleAnchorClick" in JS
    assert "event.preventDefault()" in JS
    assert "window.history.pushState" in JS
    assert "addEventListener('hashchange'" in JS


def test_anchor_jumps_are_instant_not_smooth():
    """主题的 smooth 滚动不应让详情页先显示顶部再滚到目标条目。"""
    assert "html { scroll-behavior: auto; }" in CSS
    assert "scrollIntoView({ block: 'start', behavior: 'instant' })" in JS
    assert "scrollIntoView({ block: 'start' })" not in JS


def test_item_titles_open_in_a_new_tab():
    assert "function setupOpenInNewTab" in JS
    assert "'.hz-recent-list a[href]'" in JS
    assert "'.hz-highlights-list a[href]'" in JS
    assert "'_blank'" in JS
    assert "'noopener'" in JS


def test_x_links_prefer_the_x_app_on_mobile():
    assert "function setupXAppLinks" in JS
    assert "twitter://status?id=" in JS
    assert "function isMobileDevice" in JS
    assert "setupXAppLinks();" in JS
    assert "window.location.href = target.webUrl" in JS
    assert "visibilitychange" in JS


def test_navigation_uses_standalone_article_catalog():
    layout = (ROOT / "docs" / "_layouts" / "default.html").read_text(encoding="utf-8")
    assert '<a href="/articles/">文章目录</a>' in layout
    assert '<a class="btn btn-ghost" href="/articles/">← 返回文章目录</a>' in layout
    assert "unless page.url == '/' or page.date" in layout
    assert '/#posts' not in layout


def test_navigation_matches_the_blog_order():
    layout = (ROOT / "docs" / "_layouts" / "default.html").read_text(encoding="utf-8")
    nav = layout.split('<div class="nav-links" id="navLinks">', 1)[1].split("</div>", 1)[0]
    labels = ["首页", "每日热点", "文章目录", "教学园地", "关于", "联系"]
    positions = [nav.index(f">{label}</a>") for label in labels]
    assert positions == sorted(positions)
    assert "/#tags" not in nav


def test_highlights_section_and_assets():
    index_md = (ROOT / "docs" / "index.md").read_text(encoding="utf-8")
    assert 'id="highlights-zh"' in index_md
    assert 'id="highlights-en"' in index_md
    assert 'id="recent-zh"' in index_md
    assert 'id="recent-en"' in index_md
    assert "## 每日速递" not in index_md
    assert "## Daily Digest" not in index_md
    assert "limit:7" not in index_md
    assert "zh_posts | first" in index_md
    assert "en_posts | first" in index_md
    assert "hz_seen" not in index_md
    assert "site.data.highlights" in index_md
    assert 'class="rss-icon"' not in index_md
    assert ".rss-icon" not in CSS
    assert "hz-highlights-data" not in index_md
    assert "hz_hl and (" not in index_md
    assert ".hz-highlights-grid" in CSS
    assert ".hz-highlight-card" in CSS


def test_highlights_render_50_items_and_paginate_by_5():
    index_md = (ROOT / "docs" / "index.md").read_text(encoding="utf-8")
    assert "limit:5 %}" not in index_md
    assert index_md.count("limit:50 %}") == 8
    assert index_md.count("forloop.index > 5") == 8
    # 近期消息也按渠道分组，复用热门榜单的卡片与分页样式
    assert index_md.count('group_by: "source"') == 2
    assert index_md.count('class="hz-highlights-list hz-recent-list"') == 2
    source_labels = (
        ROOT / "docs" / "_includes" / "recent-source-label.html"
    ).read_text(encoding="utf-8")
    for label in ("GitHub", "X", "YouTube", "Hacker News"):
        assert label in source_labels
    # 热门榜单与「近期消息」下的说明均已移除
    assert "hz-recent-hint" not in index_md
    assert "最近一天的最新 30 条" not in index_md
    assert "独立实时查询" not in index_md
    assert "Fetched independently" not in index_md
    assert "Top 5" not in index_md
    assert "hz-highlights-list li.hz-hidden" in CSS
    assert "function paginateHighlights" in JS
    assert "HIGHLIGHTS_INITIAL = 5" in JS
    assert "HIGHLIGHTS_PER_EXPAND = 5" in JS
    assert "查看更多" in JS
