---
layout: default
title: Horizon 每日速递
---

<div id="lang-zh" class="lang-section" markdown="1">

## 每日速递 <a class="rss-icon" href="{{ '/feed-zh.xml' | relative_url }}" aria-label="订阅中文"><svg viewBox="0 0 448 512" xmlns="http://www.w3.org/2000/svg"><path fill="currentColor" d="M128.081 415.959c0 35.369-28.672 64.041-64.041 64.041S0 451.328 0 415.959s28.672-64.041 64.041-64.041 64.04 28.673 64.04 64.041zm175.66 47.25c-8.354-154.6-132.185-278.587-286.95-286.95C7.656 175.765 0 183.105 0 192.253v48.069c0 8.415 6.49 15.472 14.887 16.018 111.832 7.284 201.473 96.702 208.772 208.772.547 8.397 7.604 14.887 16.018 14.887h48.069c9.149.001 16.489-7.655 15.995-16.79zm144.249.288C439.596 229.677 251.465 40.445 16.503 32.01 7.473 31.686 0 38.981 0 48.016v48.068c0 8.625 6.835 15.645 15.453 15.999 191.179 7.839 344.627 161.316 352.465 352.465.353 8.618 7.373 15.453 15.999 15.453h48.068c9.034-.001 16.329-7.474 16.005-16.504z"/></svg></a>

<ul>
  {% assign zh_posts = site.posts | where: "lang", "zh" %}
  {% for post in zh_posts limit:7 %}
    <li>
      <a href="{{ post.url | relative_url }}">{{ post.date | date: "%Y-%m-%d" }}</a>
    </li>
  {% else %}
    <li><em>暂无内容</em></li>
  {% endfor %}
</ul>

<h2 id="highlights-zh">热门榜单</h2>

<p class="hz-recent-hint">最近一周条目去重后按热度排行（Top 5），点标题跳到当日速递里的点评。</p>

<div class="hz-highlights" data-hz-highlights data-lang="zh">
<script type="application/json" class="hz-highlights-data">[{% assign hz_hl_first = true %}{% for post in zh_posts limit:7 %}{% if post.items %}{% unless hz_hl_first %},{% endunless %}{% assign hz_hl_first = false %}{"date":{{ post.date | date: "%m-%d" | jsonify }},"url":{{ post.url | relative_url | jsonify }},"items":{{ post.items | jsonify | replace: "</", "<\/" }}}{% endif %}{% endfor %}]</script>
<p class="hz-highlights-empty"><em>暂无内容</em></p>
</div>

<h2 id="recent-zh">近期消息</h2>

<p class="hz-recent-hint">最近一周条目合并去重后的最新 30 条，点标题跳到当日速递里的点评。</p>

<ul class="hz-recent-list">
{% assign hz_seen = "%%" %}
{% assign hz_count = 0 %}
{% for post in zh_posts limit:7 %}
{% for item in post.items %}
{% if hz_count < 30 %}
{% assign hz_id = item.key | default: item.title | strip | downcase %}
{% assign hz_probe = "%%" | append: hz_id | append: "%%" %}
{% unless hz_seen contains hz_probe %}
<li><a href="{{ post.url | relative_url }}#{{ item.anchor }}">{{ item.title | escape }}</a> <span class="hz-recent-meta">{{ post.date | date: "%m-%d" }} · {{ item.section | escape }} · ⭐️ {{ item.score }}/10</span></li>
{% capture hz_seen %}{{ hz_seen }}{{ hz_id }}%%{% endcapture %}
{% assign hz_count = hz_count | plus: 1 %}
{% endunless %}
{% endif %}
{% endfor %}
{% endfor %}
{% if hz_count == 0 %}
<li><em>暂无内容</em></li>
{% endif %}
</ul>

</div>

<div id="lang-en" class="lang-section" markdown="1">

## Daily Digest <a class="rss-icon" href="{{ '/feed-en.xml' | relative_url }}" aria-label="Subscribe English"><svg viewBox="0 0 448 512" xmlns="http://www.w3.org/2000/svg"><path fill="currentColor" d="M128.081 415.959c0 35.369-28.672 64.041-64.041 64.041S0 451.328 0 415.959s28.672-64.041 64.041-64.041 64.04 28.673 64.04 64.041zm175.66 47.25c-8.354-154.6-132.185-278.587-286.95-286.95C7.656 175.765 0 183.105 0 192.253v48.069c0 8.415 6.49 15.472 14.887 16.018 111.832 7.284 201.473 96.702 208.772 208.772.547 8.397 7.604 14.887 16.018 14.887h48.069c9.149.001 16.489-7.655 15.995-16.79zm144.249.288C439.596 229.677 251.465 40.445 16.503 32.01 7.473 31.686 0 38.981 0 48.016v48.068c0 8.625 6.835 15.645 15.453 15.999 191.179 7.839 344.627 161.316 352.465 352.465.353 8.618 7.373 15.453 15.999 15.453h48.068c9.034-.001 16.329-7.474 16.005-16.504z"/></svg></a>

<ul>
  {% assign en_posts = site.posts | where: "lang", "en" %}
  {% for post in en_posts limit:7 %}
    <li>
      <a href="{{ post.url | relative_url }}">{{ post.date | date: "%Y-%m-%d" }}</a>
    </li>
  {% else %}
    <li><em>No posts yet</em></li>
  {% endfor %}
</ul>

<h2 id="highlights-en">Top Highlights</h2>

<p class="hz-recent-hint">Top 5 from the last week, deduplicated and ranked by engagement. Click a title to jump to its write-up.</p>

<div class="hz-highlights" data-hz-highlights data-lang="en">
<script type="application/json" class="hz-highlights-data">[{% assign hz_hl_first = true %}{% for post in en_posts limit:7 %}{% if post.items %}{% unless hz_hl_first %},{% endunless %}{% assign hz_hl_first = false %}{"date":{{ post.date | date: "%m-%d" | jsonify }},"url":{{ post.url | relative_url | jsonify }},"items":{{ post.items | jsonify | replace: "</", "<\/" }}}{% endif %}{% endfor %}]</script>
<p class="hz-highlights-empty"><em>No posts yet</em></p>
</div>

<h2 id="recent-en">Recent items</h2>

<p class="hz-recent-hint">The newest 30 items from the last week, merged and deduplicated. Click a title to jump to its write-up in that day's digest.</p>

<ul class="hz-recent-list">
{% assign hz_seen = "%%" %}
{% assign hz_count = 0 %}
{% for post in en_posts limit:7 %}
{% for item in post.items %}
{% if hz_count < 30 %}
{% assign hz_id = item.key | default: item.title | strip | downcase %}
{% assign hz_probe = "%%" | append: hz_id | append: "%%" %}
{% unless hz_seen contains hz_probe %}
<li><a href="{{ post.url | relative_url }}#{{ item.anchor }}">{{ item.title | escape }}</a> <span class="hz-recent-meta">{{ post.date | date: "%m-%d" }} · {{ item.section | escape }} · ⭐️ {{ item.score }}/10</span></li>
{% capture hz_seen %}{{ hz_seen }}{{ hz_id }}%%{% endcapture %}
{% assign hz_count = hz_count | plus: 1 %}
{% endunless %}
{% endif %}
{% endfor %}
{% endfor %}
{% if hz_count == 0 %}
<li><em>No posts yet</em></li>
{% endif %}
</ul>

</div>
