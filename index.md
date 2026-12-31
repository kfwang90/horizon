---
layout: default
title: Horizon 每日速递
---

<div id="lang-zh" class="lang-section" markdown="1">

{% assign zh_posts = site.posts | where: "lang", "zh" %}
{% assign hz_hl = site.data.highlights %}

<h2 id="highlights-zh">热门榜单</h2>

<div class="hz-highlights" data-hz-highlights>
{% assign hz_hl_has_data = false %}
{% if hz_hl.github.size > 0 or hz_hl.twitter.size > 0 or hz_hl.news.size > 0 %}
{% assign hz_hl_has_data = true %}
{% endif %}
{% if hz_hl_has_data %}
<div class="hz-highlights-grid">
<section class="hz-highlight-card" data-board="github">
<h3>GitHub 累计 Star 最多</h3>
{% if hz_hl.github.size > 0 %}
<ol class="hz-highlights-list">
{% for entry in hz_hl.github limit:50 %}
<li{% if forloop.index > 5 %} class="hz-hidden"{% endif %}><a href="{{ entry.url | escape }}">{{ entry.title | escape }}</a> <span class="hz-highlight-meta">{% if entry.metric_text %}<span class="hz-metric-badge">{{ entry.metric_text | escape }}</span>{% endif %}{% if entry.date %}<span class="hz-highlight-date">{{ entry.date | escape }}</span>{% endif %}</span></li>
{% endfor %}
</ol>
{% else %}
<p class="hz-highlight-empty">暂无数据</p>
{% endif %}
</section>
<section class="hz-highlight-card" data-board="twitter">
<h3>X 点赞最多</h3>
{% if hz_hl.twitter.size > 0 %}
<ol class="hz-highlights-list">
{% for entry in hz_hl.twitter limit:50 %}
<li{% if forloop.index > 5 %} class="hz-hidden"{% endif %}><a href="{{ entry.url | escape }}">{{ entry.title | escape }}</a> <span class="hz-highlight-meta">{% if entry.metric_text %}<span class="hz-metric-badge">{{ entry.metric_text | escape }}</span>{% endif %}{% if entry.date %}<span class="hz-highlight-date">{{ entry.date | escape }}</span>{% endif %}</span></li>
{% endfor %}
</ol>
{% else %}
<p class="hz-highlight-empty">暂无数据</p>
{% endif %}
</section>
<section class="hz-highlight-card" data-board="news">
<h3>热门新闻</h3>
{% if hz_hl.news.size > 0 %}
<ol class="hz-highlights-list">
{% for entry in hz_hl.news limit:50 %}
<li{% if forloop.index > 5 %} class="hz-hidden"{% endif %}><a href="{{ entry.url | escape }}">{{ entry.title | escape }}</a> <span class="hz-highlight-meta">{% if entry.metric_text %}<span class="hz-metric-badge">{{ entry.metric_text | escape }}</span>{% endif %}{% if entry.date %}<span class="hz-highlight-date">{{ entry.date | escape }}</span>{% endif %}</span></li>
{% endfor %}
</ol>
{% else %}
<p class="hz-highlight-empty">暂无数据</p>
{% endif %}
</section>
</div>
{% else %}
<p class="hz-highlights-empty"><em>暂无内容</em></p>
{% endif %}
</div>

<h2 id="recent-zh">近期消息</h2>

{% assign zh_latest = zh_posts | first %}
{% assign zh_recent = zh_latest.items %}
<div class="hz-highlights hz-recent" data-hz-recent>
{% if zh_recent.size > 0 %}
{% assign zh_groups = zh_recent | group_by: "source" %}
<div class="hz-highlights-grid hz-recent-grid">
{% for group in zh_groups %}
<section class="hz-highlight-card hz-recent-card" data-source="{{ group.name | escape }}">
<h3>{% include recent-source-label.html source=group.name %}</h3>
{% if group.items.size > 0 %}
<ol class="hz-highlights-list hz-recent-list">
{% for item in group.items limit:50 %}
<li{% if forloop.index > 5 %} class="hz-hidden"{% endif %}><a href="{{ zh_latest.url | relative_url }}#{{ item.anchor }}">{{ item.title | escape }}</a> <span class="hz-highlight-meta"><span class="hz-highlight-date">{{ zh_latest.date | date: "%m-%d" }}</span><span>{{ item.section | escape }}</span><span>⭐️ {{ item.score }}/10</span></span></li>
{% endfor %}
</ol>
{% else %}
<p class="hz-highlight-empty">暂无数据</p>
{% endif %}
</section>
{% endfor %}
</div>
{% else %}
<p class="hz-highlights-empty"><em>暂无内容</em></p>
{% endif %}
</div>

</div>

<div id="lang-en" class="lang-section" markdown="1">

{% assign en_posts = site.posts | where: "lang", "en" %}
{% assign hz_hl = site.data.highlights %}

<h2 id="highlights-en">Top Highlights</h2>

<div class="hz-highlights" data-hz-highlights>
{% assign hz_hl_has_data = false %}
{% if hz_hl.github.size > 0 or hz_hl.twitter.size > 0 or hz_hl.news.size > 0 %}
{% assign hz_hl_has_data = true %}
{% endif %}
{% if hz_hl_has_data %}
<div class="hz-highlights-grid">
<section class="hz-highlight-card" data-board="github">
<h3>Most-Starred GitHub</h3>
{% if hz_hl.github.size > 0 %}
<ol class="hz-highlights-list">
{% for entry in hz_hl.github limit:50 %}
<li{% if forloop.index > 5 %} class="hz-hidden"{% endif %}><a href="{{ entry.url | escape }}">{{ entry.title | escape }}</a> <span class="hz-highlight-meta">{% if entry.metric_text %}<span class="hz-metric-badge">{{ entry.metric_text | escape }}</span>{% endif %}{% if entry.date %}<span class="hz-highlight-date">{{ entry.date | escape }}</span>{% endif %}</span></li>
{% endfor %}
</ol>
{% else %}
<p class="hz-highlight-empty">No data yet</p>
{% endif %}
</section>
<section class="hz-highlight-card" data-board="twitter">
<h3>Most Liked on X</h3>
{% if hz_hl.twitter.size > 0 %}
<ol class="hz-highlights-list">
{% for entry in hz_hl.twitter limit:50 %}
<li{% if forloop.index > 5 %} class="hz-hidden"{% endif %}><a href="{{ entry.url | escape }}">{{ entry.title | escape }}</a> <span class="hz-highlight-meta">{% if entry.metric_text %}<span class="hz-metric-badge">{{ entry.metric_text | escape }}</span>{% endif %}{% if entry.date %}<span class="hz-highlight-date">{{ entry.date | escape }}</span>{% endif %}</span></li>
{% endfor %}
</ol>
{% else %}
<p class="hz-highlight-empty">No data yet</p>
{% endif %}
</section>
<section class="hz-highlight-card" data-board="news">
<h3>Top News</h3>
{% if hz_hl.news.size > 0 %}
<ol class="hz-highlights-list">
{% for entry in hz_hl.news limit:50 %}
<li{% if forloop.index > 5 %} class="hz-hidden"{% endif %}><a href="{{ entry.url | escape }}">{{ entry.title | escape }}</a> <span class="hz-highlight-meta">{% if entry.metric_text %}<span class="hz-metric-badge">{{ entry.metric_text | escape }}</span>{% endif %}{% if entry.date %}<span class="hz-highlight-date">{{ entry.date | escape }}</span>{% endif %}</span></li>
{% endfor %}
</ol>
{% else %}
<p class="hz-highlight-empty">No data yet</p>
{% endif %}
</section>
</div>
{% else %}
<p class="hz-highlights-empty"><em>No posts yet</em></p>
{% endif %}
</div>

<h2 id="recent-en">Recent items</h2>

{% assign en_latest = en_posts | first %}
{% assign en_recent = en_latest.items %}
<div class="hz-highlights hz-recent" data-hz-recent>
{% if en_recent.size > 0 %}
{% assign en_groups = en_recent | group_by: "source" %}
<div class="hz-highlights-grid hz-recent-grid">
{% for group in en_groups %}
<section class="hz-highlight-card hz-recent-card" data-source="{{ group.name | escape }}">
<h3>{% include recent-source-label.html source=group.name %}</h3>
{% if group.items.size > 0 %}
<ol class="hz-highlights-list hz-recent-list">
{% for item in group.items limit:50 %}
<li{% if forloop.index > 5 %} class="hz-hidden"{% endif %}><a href="{{ en_latest.url | relative_url }}#{{ item.anchor }}">{{ item.title | escape }}</a> <span class="hz-highlight-meta"><span class="hz-highlight-date">{{ en_latest.date | date: "%m-%d" }}</span><span>{{ item.section | escape }}</span><span>⭐️ {{ item.score }}/10</span></span></li>
{% endfor %}
</ol>
{% else %}
<p class="hz-highlight-empty">No data yet</p>
{% endif %}
</section>
{% endfor %}
</div>
{% else %}
<p class="hz-highlights-empty"><em>No posts yet</em></p>
{% endif %}
</div>

</div>
