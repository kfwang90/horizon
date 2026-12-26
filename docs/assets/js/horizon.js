(function () {
  'use strict';

  /** Replace ⭐️ N/10 with a colored badge in h2, h3, and li elements */
  function processScoreBadges() {
    var scoreRe = /⭐️\s*(\d+(?:\.\d+)?)\/10/;
    var targets = document.querySelectorAll('.main-content h2, .main-content h3, .main-content li');
    targets.forEach(function (el) {
      var m = el.innerHTML.match(scoreRe);
      if (!m) return;
      var score = parseFloat(m[1]);
      var tier;
      if (score >= 9) tier = 'high';
      else if (score >= 7) tier = 'good';
      else if (score >= 5) tier = 'mid';
      else tier = 'low';
      el.innerHTML = el.innerHTML.replace(
        scoreRe,
        '<span class="score-badge" data-tier="' + tier + '">' + m[1] + '</span>'
      );
    });
  }

  /** Add semantic classes to tag lines, source lines, and background paragraphs */
  function markSemanticElements() {
    var paragraphs = document.querySelectorAll('.main-content p');
    paragraphs.forEach(function (p) {
      var text = p.textContent.trim();

      // Tag line: starts with Tags or 标签 (bold prefix rendered by Markdown)
      if (/^(Tags|标签)\s*:/.test(text)) {
        p.classList.add('tag-line');
        return;
      }

      // Source line: pattern like "source · site · date"
      if (/^(github|hackernews|hn|rss|reddit|telegram|twitter|x|youtube|openbb|ossinsight|gdelt|google[ _]news)\s*·/i.test(text)) {
        p.classList.add('source-line');
        return;
      }
    });
  }

  var INITIAL_ITEMS = 8;
  var ITEMS_PER_EXPAND = 5;

  /** 各板块的分页状态，用于锚点跳转时先把被折叠的条目展开 */
  var sectionStates = [];

  function isZhPage() {
    return (document.documentElement.lang || '').toLowerCase().indexOf('zh') === 0;
  }

  function uiText() {
    return isZhPage()
      ? {
          toc: '目录',
          more: function (remaining) {
            return '显示更多（还有 ' + remaining + ' 条）';
          },
        }
      : {
          toc: 'Contents',
          more: function (remaining) {
            return 'Show ' + remaining + ' more';
          },
        };
  }

  /** 条目起始标记：Horizon 为每条内容生成的 <p><a id="item-..."></a></p> */
  function isItemStart(el) {
    if (!el || el.tagName !== 'P' || el.children.length !== 1) return false;
    var anchor = el.firstElementChild;
    return anchor.tagName === 'A' && !anchor.hasAttribute('href');
  }

  /** 把顶部的目录列表折叠进 <details>，避免展开全部内容后页面被目录占满 */
  function collapseToc(root, text) {
    var firstHeading = root.querySelector('h2');
    if (!firstHeading) return;

    var nodes = [];
    var node = root.firstElementChild;
    while (node && node !== firstHeading) {
      nodes.push(node);
      node = node.nextElementSibling;
    }

    var listIndexes = [];
    nodes.forEach(function (el, index) {
      if (el.tagName === 'OL') listIndexes.push(index);
    });
    if (!listIndexes.length) return;

    var start = listIndexes[0];
    if (start > 0 && nodes[start - 1].tagName === 'P') start -= 1;
    var tocNodes = nodes.slice(start, listIndexes[listIndexes.length - 1] + 1);

    var details = document.createElement('details');
    details.className = 'hz-toc';
    var summary = document.createElement('summary');
    summary.textContent = text.toc;
    details.appendChild(summary);

    tocNodes[0].parentNode.insertBefore(details, tocNodes[0]);
    tocNodes.forEach(function (el) { details.appendChild(el); });
  }

  /** 每个板块默认显示 8 条，点「显示更多」每次再展开 5 条 */
  function paginateSections(root, text) {
    var sections = [];
    var current = null;
    Array.prototype.forEach.call(root.children, function (el) {
      if (el.tagName === 'H2') {
        current = [];
        sections.push(current);
      } else if (current) {
        current.push(el);
      }
    });

    sections.forEach(function (nodes) {
      var groups = [];
      var group = null;
      nodes.forEach(function (el) {
        if (isItemStart(el)) {
          group = [];
          groups.push(group);
        }
        if (group) group.push(el);
      });
      if (groups.length <= INITIAL_ITEMS) return;

      var wrappers = groups.map(function (groupNodes) {
        var wrapper = document.createElement('div');
        wrapper.className = 'hz-item';
        groupNodes[0].parentNode.insertBefore(wrapper, groupNodes[0]);
        groupNodes.forEach(function (node) { wrapper.appendChild(node); });
        return wrapper;
      });

      var visible = INITIAL_ITEMS;
      var button = document.createElement('button');
      button.type = 'button';
      button.className = 'hz-more';
      button.style.display = 'none';

      function render() {
        var remaining = wrappers.length - visible;
        if (remaining <= 0) {
          button.style.display = 'none';
          return;
        }
        button.style.display = '';
        button.textContent = text.more(remaining);
        var last = wrappers[visible - 1];
        last.parentNode.insertBefore(button, last.nextSibling);
      }

      /** 只展开到 count 条；分页按钮与锚点跳转共用 */
      function show(count) {
        visible = Math.min(Math.max(count, INITIAL_ITEMS), wrappers.length);
        wrappers.forEach(function (wrapper, index) {
          wrapper.classList.toggle('hz-hidden', index >= visible);
        });
        render();
      }

      button.addEventListener('click', function () {
        show(visible + ITEMS_PER_EXPAND);
      });

      show(INITIAL_ITEMS);

      sectionStates.push({
        wrapperIndex: function (node) {
          for (var index = 0; index < wrappers.length; index += 1) {
            if (wrappers[index].contains(node)) return index;
          }
          return -1;
        },
        revealIndex: function (index) {
          if (index < visible) return false;
          show(index + 1);
          return true;
        },
      });
    });
  }

  /**
   * 目录里的链接、以及从首页「近期消息」带 #item-... 打开的链接，都可能指向
   * 被折叠（display:none）的条目：浏览器对这种情况不会滚动，表现为「点了没反应」。
   * 这里先把那一条展开，再滚动并短暂高亮。
   */
  function anchorTarget(hash) {
    if (!hash || hash.charAt(0) !== '#' || hash.length < 2) return null;
    var id = hash.slice(1);
    try {
      id = decodeURIComponent(id);
    } catch (error) {
      return null;
    }
    var target = document.getElementById(id);
    return target && target.tagName === 'A' ? target : null;
  }

  function flash(target) {
    var anchorParagraph = target.parentNode;
    var heading = anchorParagraph && anchorParagraph.nextElementSibling;
    var nodes = [anchorParagraph];
    if (heading && heading.tagName === 'H3') nodes.push(heading);
    nodes.forEach(function (node) {
      if (node && node.classList) node.classList.add('hz-flash');
    });
    window.setTimeout(function () {
      nodes.forEach(function (node) {
        if (node && node.classList) node.classList.remove('hz-flash');
      });
    }, 1600);
  }

  /** 滚动落点：优先用条目标题（锚点段落本身高度为 0，视觉上落在这里更自然） */
  function scrollTargetFor(target) {
    var paragraph = target.parentNode;
    var heading = paragraph && paragraph.nextElementSibling;
    if (heading && heading.tagName === 'H3') return heading;
    var wrapper = target.closest ? target.closest('.hz-item') : null;
    return wrapper || target;
  }

  function scrollToNode(node) {
    if (!node || typeof node.scrollIntoView !== 'function') return;
    node.scrollIntoView({ block: 'start' });
    // 展开条目后按钮位置会再变一次布局，下一帧再校正一遍落点
    if (typeof window.requestAnimationFrame === 'function') {
      window.requestAnimationFrame(function () {
        node.scrollIntoView({ block: 'start' });
      });
    }
  }

  function revealAnchor(target) {
    if (!target) return false;
    var inPaginatedSection = false;
    sectionStates.forEach(function (state) {
      var index = state.wrapperIndex(target);
      if (index < 0) return;
      inPaginatedSection = true;
      state.revealIndex(index);
    });
    // 没被分页的板块也要自己滚（点击已被 preventDefault 接管）
    scrollToNode(scrollTargetFor(target));
    flash(target);
    return inPaginatedSection;
  }

  /**
   * 页内锚点跳转自己接管：目标条目可能刚被展开，交给浏览器默认行为不保险
   * （锚点段落被折叠时没有盒子，浏览器不会滚动）。滚动 + 写入 hash 都在这里做。
   */
  function handleAnchorClick(event) {
    var link = event.target;
    while (link && link.tagName !== 'A') link = link.parentNode;
    if (!link || !link.getAttribute) return;
    var href = link.getAttribute('href') || '';
    var target = anchorTarget(href);
    if (!target) return;
    event.preventDefault();
    revealAnchor(target);
    if (window.history && window.history.pushState) {
      window.history.pushState(null, '', href);
    }
  }

  /** 捕获页内锚点点击，并处理直接改地址栏 / 前进后退带来的 hash 变化 */
  function setupAnchorLinks() {
    document.addEventListener('click', handleAnchorClick);
    window.addEventListener('hashchange', function () {
      revealAnchor(anchorTarget(window.location.hash));
    });
  }

  /**
   * 首页「热门榜单」：把最近一周的 post.items 按稳定 id 去重后分别排出
   * GitHub Star 最多 / X 点赞最多 / 热门新闻 各 Top 5。
   */
  var HIGHLIGHTS_LIMIT = 5;
  var GITHUB_SOURCES = { github: true, ossinsight: true };
  var TWITTER_SOURCES = { twitter: true };
  var NEWS_SOURCES = {
    hackernews: true,
    reddit: true,
    rss: true,
    gdelt: true,
    google_news: true,
    telegram: true,
    openbb: true,
  };

  function formatCompactCount(n) {
    if (n >= 1000000) {
      var m = n / 1000000;
      return (m >= 100 || m % 1 === 0 ? m.toFixed(0) : m.toFixed(1)) + 'M';
    }
    if (n >= 1000) {
      var k = n / 1000;
      return (k >= 100 || k % 1 === 0 ? k.toFixed(0) : k.toFixed(1)) + 'k';
    }
    return String(n);
  }

  function toPositiveInt(v) {
    if (typeof v === 'number' && isFinite(v) && v > 0) return Math.floor(v);
    if (typeof v === 'string') {
      var cleaned = v.replace(/,/g, '').trim();
      if (/^\d+$/.test(cleaned)) {
        var parsed = parseInt(cleaned, 10);
        return parsed > 0 ? parsed : 0;
      }
    }
    return 0;
  }

  function numericScore(v) {
    return typeof v === 'number' && isFinite(v) ? v : -1;
  }

  function inferSource(item) {
    if (item && typeof item.source === 'string' && item.source) {
      return item.source.toLowerCase();
    }
    if (item && typeof item.key === 'string' && item.key.indexOf(':') > 0) {
      return item.key.split(':')[0].toLowerCase();
    }
    return '';
  }

  function compareTuples(a, b) {
    for (var i = 0; i < a.length; i += 1) {
      if (a[i] !== b[i]) return b[i] - a[i];
    }
    return 0;
  }

  function safeLocalOrHttpUrl(raw) {
    if (typeof raw !== 'string') return '';
    var trimmed = raw.trim();
    if (!trimmed) return '';
    if (trimmed.charAt(0) === '/' && trimmed.charAt(1) !== '/') return trimmed;
    if (/^https?:\/\//i.test(trimmed)) return trimmed;
    return '';
  }

  function scoreTier(score) {
    if (score >= 9) return 'high';
    if (score >= 7) return 'good';
    if (score >= 5) return 'mid';
    return 'low';
  }

  function renderHighlightsBoard(container, posts, lang) {
    var labels = lang === 'en'
      ? {
          github: 'Top Starred GitHub',
          twitter: 'Most Liked on X',
          news: 'Top News',
          today: 'today',
          emptyAll: 'No highlight items yet.',
          emptyBoard: 'No data yet',
        }
      : {
          github: 'GitHub Star 最多',
          twitter: 'X 点赞最多',
          news: '热门新闻',
          today: '今日',
          emptyAll: '暂无内容',
          emptyBoard: '暂无数据',
        };

    var byKey = { github: {}, twitter: {}, news: {} };
    posts.forEach(function (post) {
      if (!post || !Array.isArray(post.items)) return;
      var postUrl = safeLocalOrHttpUrl(post.url || '');
      var postDate = typeof post.date === 'string' ? post.date : '';
      post.items.forEach(function (item) {
        if (!item || typeof item.title !== 'string') return;
        var source = inferSource(item);
        var metrics = item.metrics && typeof item.metrics === 'object' ? item.metrics : {};
        var key = String(item.key || item.title).trim().toLowerCase();
        var score = numericScore(item.score);
        var anchor = typeof item.anchor === 'string' ? item.anchor : '';
        var href = postUrl && anchor ? postUrl + '#' + anchor : postUrl;

        var record = null;
        var bucket = null;
        if (GITHUB_SOURCES[source]) {
          var starsTotal = toPositiveInt(metrics.stars_total);
          var starsToday = toPositiveInt(metrics.stars_today);
          var starsGained = toPositiveInt(metrics.stars_gained);
          var delta = starsToday || starsGained;
          if (!starsTotal && !delta) return;
          var starText;
          if (starsTotal && delta) {
            starText = '⭐ ' + formatCompactCount(starsTotal) + ' (+' + formatCompactCount(delta) + ')';
          } else if (starsTotal) {
            starText = '⭐ ' + formatCompactCount(starsTotal);
          } else if (starsToday) {
            starText = '⭐ +' + formatCompactCount(starsToday) + ' ' + labels.today;
          } else {
            starText = '⭐ +' + formatCompactCount(starsGained);
          }
          bucket = 'github';
          record = {
            title: item.title,
            href: href,
            date: postDate,
            metricText: starText,
            sortKey: [starsTotal, delta, score],
          };
        } else if (TWITTER_SOURCES[source]) {
          var likes = toPositiveInt(metrics.likes);
          var retweets = toPositiveInt(metrics.retweets);
          var replies = toPositiveInt(metrics.replies);
          if (!likes && !retweets) return;
          var parts = [];
          if (likes) parts.push('❤️ ' + formatCompactCount(likes));
          if (retweets) parts.push('🔁 ' + formatCompactCount(retweets));
          bucket = 'twitter';
          record = {
            title: item.title,
            href: href,
            date: postDate,
            metricText: parts.join(' · '),
            sortKey: [likes, retweets, replies, score],
          };
        } else if (NEWS_SOURCES[source]) {
          var upvotes = toPositiveInt(metrics.upvotes);
          var comments = toPositiveInt(metrics.comments);
          var metricText = '';
          var scoreBadge = null;
          if (upvotes) {
            metricText = '▲ ' + formatCompactCount(upvotes);
            if (comments) metricText += ' · 💬 ' + formatCompactCount(comments);
          } else if (score >= 0) {
            scoreBadge = String(item.score);
          }
          bucket = 'news';
          record = {
            title: item.title,
            href: href,
            date: postDate,
            metricText: metricText,
            scoreBadge: scoreBadge,
            scoreValue: score,
            sortKey: [upvotes > 0 ? 1 : 0, upvotes, score],
          };
        }
        if (!bucket || !record) return;

        var prev = byKey[bucket][key];
        if (!prev || compareTuples(record.sortKey, prev.sortKey) < 0) {
          byKey[bucket][key] = record;
        }
      });
    });

    function sortedList(bucket) {
      return Object.keys(byKey[bucket])
        .map(function (k) { return byKey[bucket][k]; })
        .sort(function (a, b) { return compareTuples(a.sortKey, b.sortKey); })
        .slice(0, HIGHLIGHTS_LIMIT);
    }

    var boards = [
      { id: 'github', title: labels.github, items: sortedList('github') },
      { id: 'twitter', title: labels.twitter, items: sortedList('twitter') },
      { id: 'news', title: labels.news, items: sortedList('news') },
    ];
    var nonEmptyTotal = boards.reduce(function (acc, b) { return acc + b.items.length; }, 0);
    if (!nonEmptyTotal) return;

    var grid = document.createElement('div');
    grid.className = 'hz-highlights-grid';

    boards.forEach(function (board) {
      var card = document.createElement('section');
      card.className = 'hz-highlight-card';
      card.setAttribute('data-board', board.id);

      var heading = document.createElement('h3');
      heading.textContent = board.title;
      card.appendChild(heading);

      if (!board.items.length) {
        var empty = document.createElement('p');
        empty.className = 'hz-highlight-empty';
        empty.textContent = labels.emptyBoard;
        card.appendChild(empty);
      } else {
        var list = document.createElement('ol');
        list.className = 'hz-highlights-list';
        board.items.forEach(function (entry) {
          var li = document.createElement('li');
          if (entry.href) {
            var a = document.createElement('a');
            a.href = entry.href;
            a.textContent = entry.title;
            li.appendChild(a);
          } else {
            var span = document.createElement('span');
            span.textContent = entry.title;
            li.appendChild(span);
          }

          var meta = document.createElement('span');
          meta.className = 'hz-highlight-meta';
          if (entry.metricText) {
            var badge = document.createElement('span');
            badge.className = 'hz-metric-badge';
            badge.textContent = entry.metricText;
            meta.appendChild(badge);
          } else if (entry.scoreBadge) {
            var sBadge = document.createElement('span');
            sBadge.className = 'score-badge';
            sBadge.setAttribute('data-tier', scoreTier(entry.scoreValue));
            sBadge.textContent = entry.scoreBadge;
            meta.appendChild(sBadge);
          }
          if (entry.date) {
            var dateSpan = document.createElement('span');
            dateSpan.className = 'hz-highlight-date';
            dateSpan.textContent = entry.date;
            meta.appendChild(dateSpan);
          }
          li.appendChild(meta);
          list.appendChild(li);
        });
        card.appendChild(list);
      }

      grid.appendChild(card);
    });

    var placeholder = container.querySelector('.hz-highlights-empty');
    if (placeholder) placeholder.parentNode.removeChild(placeholder);
    container.appendChild(grid);
  }

  function setupHighlights() {
    var containers = document.querySelectorAll('[data-hz-highlights]');
    containers.forEach(function (container) {
      var script = container.querySelector('.hz-highlights-data');
      if (!script) return;
      var posts;
      try {
        posts = JSON.parse(script.textContent || '[]');
      } catch (err) {
        return;
      }
      if (!Array.isArray(posts) || !posts.length) return;
      var lang = container.getAttribute('data-lang') === 'en' ? 'en' : 'zh';
      renderHighlightsBoard(container, posts, lang);
    });
  }

  /**
   * 新标签页打开：
   * - 日报正文里的条目标题、「参考链接」都是外链，别把日报顶掉；
   * - 首页「近期消息」「热门榜单」的标题同理，留着列表继续翻。
   */
  function setupOpenInNewTab() {
    var root = document.querySelector('.main-content');
    if (!root) return;
    var selectors = ['.hz-recent-list a[href]', '.hz-highlights-list a[href]'];
    if (root.querySelector('a[id^="item-"]')) selectors.push('a[href^="http"]');
    root.querySelectorAll(selectors.join(', ')).forEach(function (link) {
      link.setAttribute('target', '_blank');
      link.setAttribute('rel', 'noopener');
    });
  }

  /**
   * 只在日报正文（含 Horizon 生成的 item 锚点）上启用目录折叠与分页，
   * 文档页等其他页面不受影响。
   */
  function setupDigestLayout() {
    var root = document.querySelector('.main-content');
    if (!root || !root.querySelector('a[id^="item-"]')) return;
    var text = uiText();
    collapseToc(root, text);
    paginateSections(root, text);
    // 带着 #item-... 打开时，目标条目可能刚被折叠起来
    revealAnchor(anchorTarget(window.location.hash));
  }

  /** Set up EN/中文 language toggle as a page-level control */
  function setupLanguageToggle() {
    // Create toggle buttons
    var toggle = document.createElement('div');
    toggle.className = 'lang-toggle';

    var btnEn = document.createElement('button');
    btnEn.textContent = 'EN';
    btnEn.type = 'button';

    var btnZh = document.createElement('button');
    btnZh.textContent = '中文';
    btnZh.type = 'button';

    toggle.appendChild(btnEn);
    toggle.appendChild(btnZh);

    // Insert at top of body
    document.body.insertBefore(toggle, document.body.firstChild);

    // Read saved preference, default to zh
    var saved = null;
    try { saved = localStorage.getItem('horizon-lang'); } catch (e) { /* noop */ }
    var currentLang = saved === 'en' ? 'en' : 'zh';

    function updateButtons(lang) {
      if (lang === 'en') {
        btnEn.classList.add('active');
        btnZh.classList.remove('active');
      } else {
        btnZh.classList.add('active');
        btnEn.classList.remove('active');
      }
    }

    // Index page: toggle lang-section visibility
    var zhSection = document.getElementById('lang-zh');
    var enSection = document.getElementById('lang-en');

    function showSection(lang) {
      if (!zhSection || !enSection) return;
      if (lang === 'en') {
        enSection.classList.remove('hidden');
        zhSection.classList.add('hidden');
      } else {
        zhSection.classList.remove('hidden');
        enSection.classList.add('hidden');
      }
    }

    // Article page: redirect to the other language version
    function switchArticleLang(lang) {
      var path = window.location.pathname;
      var target = null;
      if (lang === 'en' && /-zh(?:\.html)?$/.test(path.replace(/\/$/, ''))) {
        target = path.replace(/-zh(\.html)?$/, '-en$1').replace(/-zh\/$/, '-en/');
      } else if (lang === 'zh' && /-en(?:\.html)?$/.test(path.replace(/\/$/, ''))) {
        target = path.replace(/-en(\.html)?$/, '-zh$1').replace(/-en\/$/, '-zh/');
      }
      if (target) window.location.href = target;
    }

    function setLang(lang) {
      currentLang = lang;
      updateButtons(lang);
      try { localStorage.setItem('horizon-lang', lang); } catch (e) { /* noop */ }
      if (zhSection && enSection) {
        showSection(lang);
      } else {
        switchArticleLang(lang);
      }
    }

    btnEn.addEventListener('click', function () { setLang('en'); });
    btnZh.addEventListener('click', function () { setLang('zh'); });

    // Initialize
    updateButtons(currentLang);
    if (zhSection && enSection) {
      showSection(currentLang);
    }
  }

  document.addEventListener('DOMContentLoaded', function () {
    processScoreBadges();
    markSemanticElements();
    setupDigestLayout();
    setupHighlights();
    setupAnchorLinks();
    setupOpenInNewTab();
    setupLanguageToggle();
  });
})();
