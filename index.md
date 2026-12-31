---
layout: default
title: Horizon 每日速递
---

<div id="lang-zh" class="lang-section" markdown="1">

{% assign zh_posts = site.posts | where: "lang", "zh" %}
{% assign hz_hl = site.data.highlights %}

<h2 id="highlights-zh">热门榜单 <a class="rss-icon" href="{{ '/feed-zh.xml' | relative_url }}" aria-label="订阅中文"><svg viewBox="0 0 448 512" xmlns="http://www.w3.org/2000/svg"><path fill="currentColor" d="M128.081 415.959c0 35.369-28.672 64.041-64.041 64.041S0 451.328 0 415.959s28.672-64.041 64.041-64.041 64.04 28.673 64.04 64.041zm175.66 47.25c-8.354-154.6-132.185-278.587-286.95-286.95C7.656 175.765 0 183.105 0 192.253v48.069c0 8.415 6.49 15.472 14.887 16.018 111.832 7.284 201.473 96.702 208.772 208.772.547 8.397 7.604 14.887 16.018 14.887h48.069c9.149.001 16.489-7.655 15.995-16.79zm144.249.288C439.596 229.677 251.465 40.445 16.503 32.01 7.473 31.686 0 38.981 0 48.016v48.068c0 8.625 6.835 15.645 15.453 15.999 191.179 7.839 344.627 161.316 352.465 352.465.353 8.618 7.373 15.453 15.999 15.453h48.068c9.034-.001 16.329-7.474 16.005-16.504z"/></svg></a></h2>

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

<h2 id="highlights-en">Top Highlights <a class="rss-icon" href="{{ '/feed-en.xml' | relative_url }}" aria-label="Subscribe English"><svg viewBox="0 0 448 512" xmlns="http://www.w3.org/2000/svg"><path fill="currentColor" d="M128.081 415.959c0 35.369-28.672 64.041-64.041 64.041S0 451.328 0 415.959s28.672-64.041 64.041-64.041 64.04 28.673 64.04 64.041zm175.66 47.25c-8.354-154.6-132.185-278.587-286.95-286.95C7.656 175.765 0 183.105 0 192.253v48.069c0 8.415 6.49 15.472 14.887 16.018 111.832 7.284 201.473 96.702 208.772 208.772.547 8.397 7.604 14.887 16.018 14.887h48.069c9.149.001 16.489-7.655 15.995-16.79zm144.249.288C439.596 229.677 251.465 40.445 16.503 32.01 7.473 31.686 0 38.981 0 48.016v48.068c0 8.625 6.835 15.645 15.453 15.999 191.179 7.839 344.627 161.316 352.465 352.465.353 8.618 7.373 15.453 15.999 15.453h48.068c9.034-.001 16.329-7.474 16.005-16.504z"/></svg></a></h2>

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
