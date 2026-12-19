'use strict';

(function () {
  const Sec = window.NeuralSec;
  const BOOKMARKS_KEY = 'neurallab_bookmarks_v1';
  const THEME_KEY = 'neurallab_theme_v1';
  const LOCAL_DRAFTS_KEY = 'neurallab_studio_drafts_v1';

  const state = {
    articles: [],
    prompts: [],
    models: [],
    category: 'Tous',
    promptCategory: 'Tous',
    modelFilter: 'Tous',
    search: '',
    sort: 'recent',
    onlySaved: false,
    bookmarks: new Set(),
    activeArticle: null,
  };

  function loadBookmarks() {
    try {
      const raw = localStorage.getItem(BOOKMARKS_KEY);
      if (raw) {
        const arr = JSON.parse(raw);
        if (Array.isArray(arr)) state.bookmarks = new Set(arr.map(String));
      }
    } catch (_) {
      state.bookmarks = new Set();
    }
  }

  function saveBookmarks() {
    try {
      localStorage.setItem(BOOKMARKS_KEY, JSON.stringify(Array.from(state.bookmarks)));
    } catch (_) {}
  }

  function loadLocalDrafts() {
    try {
      const raw = localStorage.getItem(LOCAL_DRAFTS_KEY);
      if (!raw) return [];
      const parsed = JSON.parse(raw);
      return Array.isArray(parsed) ? parsed : [];
    } catch (_) {
      return [];
    }
  }

  function initTheme() {
    const saved = localStorage.getItem(THEME_KEY) || 'dark';
    document.documentElement.setAttribute('data-theme', saved);
    updateThemeButton(saved);

    const btn = document.getElementById('theme-toggle');
    if (btn) {
      btn.addEventListener('click', function () {
        const cur = document.documentElement.getAttribute('data-theme') || 'dark';
        const next = cur === 'dark' ? 'light' : 'dark';
        document.documentElement.setAttribute('data-theme', next);
        localStorage.setItem(THEME_KEY, next);
        updateThemeButton(next);
      });
    }
  }

  function updateThemeButton(theme) {
    const btn = document.getElementById('theme-toggle');
    if (!btn) return;
    btn.textContent = theme === 'dark' ? '☀ Clair' : '☾ Sombre';
  }

  function formatDateFr(iso) {
    if (!iso) return '';
    const parts = String(iso).split('-');
    if (parts.length !== 3) return iso;
    return parts[2] + '/' + parts[1] + '/' + parts[0];
  }

  function renderStats() {
    const elArt = document.getElementById('stat-articles');
    const elPrm = document.getElementById('stat-prompts');
    const elMod = document.getElementById('stat-models');
    if (elArt) elArt.textContent = String(state.articles.length);
    if (elPrm) elPrm.textContent = String(state.prompts.length);
    if (elMod) elMod.textContent = String(state.models.length);
  }

  function renderFeatured() {
    const box = document.getElementById('featured-article');
    if (!box) return;
    Sec.clearEl(box);

    const feat = state.articles.find(function (a) { return a.featured; }) || state.articles[0];
    if (!feat) return;

    const top = Sec.createEl('div', 'featured-kicker');
    top.appendChild(Sec.createEl('span', '', '★ DOSSIER À LA UNE'));
    top.appendChild(Sec.createEl('span', Sec.categoryBadgeClass(feat.category), feat.category));

    const title = Sec.createEl('h2', '', feat.title);
    const summary = Sec.createEl('p', '', feat.summary);

    const foot = Sec.createEl('div', 'card-footer');
    foot.appendChild(Sec.createEl('span', '', formatDateFr(feat.date) + ' · ' + feat.readMinutes + ' min · ' + feat.level));
    const readBtn = Sec.createEl('span', 'badge badge-prompts', 'Lire le dossier →');
    foot.appendChild(readBtn);

    box.appendChild(top);
    box.appendChild(title);
    box.appendChild(summary);
    box.appendChild(foot);

    box.onclick = function () {
      openArticle(feat.id);
    };
  }

  function getFilteredArticles() {
    const q = state.search.trim().toLowerCase();
    let list = state.articles.filter(function (a) {
      if (state.onlySaved && !state.bookmarks.has(a.id)) return false;
      if (state.category !== 'Tous' && a.category !== state.category) return false;
      if (q) {
        const hay = (
          a.title + ' ' + a.summary + ' ' + a.category + ' ' + (a.tags || []).join(' ')
        ).toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    if (state.sort === 'short') {
      list = list.slice().sort(function (a, b) { return (a.readMinutes || 0) - (b.readMinutes || 0); });
    } else if (state.sort === 'level') {
      const rank = { 'Débutant': 1, 'Intermédiaire': 2, 'Avancé': 3 };
      list = list.slice().sort(function (a, b) { return (rank[a.level] || 2) - (rank[b.level] || 2); });
    } else {
      list = list.slice().sort(function (a, b) { return String(b.date || '').localeCompare(String(a.date || '')); });
    }
    return list;
  }

  function renderArticles() {
    const grid = document.getElementById('articles-grid');
    if (!grid) return;
    Sec.clearEl(grid);

    const list = getFilteredArticles();
    if (!list.length) {
      grid.appendChild(
        Sec.createEl('div', 'empty-state', 'Aucun article ne correspond à ce filtre. Essayez un autre mot-clé ou une autre catégorie.')
      );
      return;
    }

    list.forEach(function (art) {
      const card = Sec.createEl('article', 'article-card');
      card.setAttribute('tabindex', '0');
      card.setAttribute('role', 'button');

      const top = Sec.createEl('div', 'card-meta-top');
      top.appendChild(Sec.createEl('span', Sec.categoryBadgeClass(art.category), art.category));
      top.appendChild(Sec.createEl('span', 'card-time', art.readMinutes + ' min · ' + art.level));

      const bodyWrap = Sec.createEl('div', '');
      bodyWrap.appendChild(Sec.createEl('h3', '', art.title));
      bodyWrap.appendChild(Sec.createEl('p', '', art.summary));

      const tagsWrap = Sec.createEl('div', 'card-tags');
      (art.tags || []).slice(0, 4).forEach(function (t) {
        tagsWrap.appendChild(Sec.createEl('span', 'tag-chip', '#' + t));
      });

      const foot = Sec.createEl('div', 'card-footer');
      foot.appendChild(Sec.createEl('span', '', formatDateFr(art.date) + ' · ' + (art.author || 'Neural Lab')));

      const isSaved = state.bookmarks.has(art.id);
      const bmBtn = Sec.createEl('button', 'bookmark-btn' + (isSaved ? ' saved' : ''), isSaved ? '★ Sauvé' : '☆ Lire + tard');
      bmBtn.type = 'button';
      bmBtn.addEventListener('click', function (ev) {
        ev.stopPropagation();
        if (state.bookmarks.has(art.id)) {
          state.bookmarks.delete(art.id);
          Sec.showToast('Retiré de vos favoris');
        } else {
          state.bookmarks.add(art.id);
          Sec.showToast('Article enregistré dans vos favoris');
        }
        saveBookmarks();
        renderArticles();
      });
      foot.appendChild(bmBtn);

      card.appendChild(top);
      card.appendChild(bodyWrap);
      card.appendChild(tagsWrap);
      card.appendChild(foot);

      card.addEventListener('click', function () { openArticle(art.id); });
      card.addEventListener('keydown', function (ev) {
        if (ev.key === 'Enter' || ev.key === ' ') {
          ev.preventDefault();
          openArticle(art.id);
        }
      });

      grid.appendChild(card);
    });
  }

  function renderPrompts() {
    const grid = document.getElementById('prompts-grid');
    if (!grid) return;
    Sec.clearEl(grid);

    const list = state.prompts.filter(function (p) {
      return state.promptCategory === 'Tous' || p.category === state.promptCategory;
    });

    list.forEach(function (p) {
      const card = Sec.createEl('article', 'prompt-card');

      const head = Sec.createEl('div', 'prompt-head');
      head.appendChild(Sec.createEl('h3', '', p.title));
      head.appendChild(Sec.createEl('span', Sec.categoryBadgeClass(p.category), p.category));

      const desc = Sec.createEl('p', 'prompt-desc', p.description);
      const code = Sec.createEl('pre', 'prompt-code', p.prompt);

      const foot = Sec.createEl('div', 'prompt-foot');
      foot.appendChild(Sec.createEl('span', 'tag-chip', 'Modèles : ' + p.model + ' · ' + p.difficulty));

      const copyBtn = Sec.createEl('button', 'btn btn-sm btn-primary', '📋 Copier le prompt');
      copyBtn.type = 'button';
      copyBtn.addEventListener('click', function () {
        Sec.copyTextSafe(p.prompt).then(function () {
          copyBtn.textContent = '✓ Copié !';
          Sec.showToast('Prompt copié dans le presse-papiers');
          setTimeout(function () { copyBtn.textContent = '📋 Copier le prompt'; }, 1800);
        });
      });
      foot.appendChild(copyBtn);

      card.appendChild(head);
      card.appendChild(desc);
      card.appendChild(code);
      card.appendChild(foot);
      grid.appendChild(card);
    });
  }

  function renderModels() {
    const tbody = document.getElementById('models-tbody');
    if (!tbody) return;
    Sec.clearEl(tbody);

    const list = state.models.filter(function (m) {
      if (state.modelFilter === 'Tous') return true;
      if (state.modelFilter === 'Local') return String(m.deployment).toLowerCase().includes('local');
      if (state.modelFilter === 'Cloud') return String(m.deployment).toLowerCase().includes('cloud');
      return true;
    });

    list.forEach(function (m) {
      const tr = document.createElement('tr');

      const tdName = document.createElement('td');
      tdName.appendChild(Sec.createEl('span', 'model-name', m.name));
      tdName.appendChild(Sec.createEl('span', 'model-provider', m.provider));

      const tdDep = document.createElement('td');
      const isLoc = String(m.deployment).toLowerCase().includes('local');
      tdDep.appendChild(Sec.createEl('span', isLoc ? 'badge badge-models' : 'badge badge-prompts', m.deployment));

      tr.appendChild(tdName);
      tr.appendChild(tdDep);
      tr.appendChild(Sec.createEl('td', '', m.context));
      tr.appendChild(Sec.createEl('td', '', m.privacy));
      tr.appendChild(Sec.createEl('td', '', m.cost));
      tr.appendChild(Sec.createEl('td', '', m.strengths));
      tr.appendChild(Sec.createEl('td', '', m.bestFor));
      tbody.appendChild(tr);
    });
  }

  function openArticle(articleId) {
    const art = state.articles.find(function (a) { return a.id === articleId; });
    if (!art) return;
    state.activeArticle = art;

    const backdrop = document.getElementById('reader-backdrop');
    const header = document.getElementById('reader-header');
    const body = document.getElementById('reader-body');
    const bar = document.getElementById('read-progress-bar');
    if (!backdrop || !header || !body) return;

    Sec.clearEl(header);
    Sec.clearEl(body);
    if (bar) bar.style.width = '0%';

    const topRow = Sec.createEl('div', 'reader-top-row');
    topRow.appendChild(Sec.createEl('span', Sec.categoryBadgeClass(art.category), art.category + ' · ' + art.level));

    const actions = Sec.createEl('div', 'nav-actions');
    const fullLink = Sec.createEl('a', 'btn btn-sm', '↗ Page complète');
    fullLink.href = './articles/' + encodeURIComponent(art.id) + '.html';

    const shareBtn = Sec.createEl('button', 'btn btn-sm', '🔗 Lien');
    shareBtn.type = 'button';
    shareBtn.addEventListener('click', function () {
      const shareUrl = location.origin + location.pathname.replace(/index\.html$/, '') + 'articles/' + encodeURIComponent(art.id) + '.html';
      Sec.copyTextSafe(shareUrl).then(function () {
        Sec.showToast('Lien direct SEO de l’article copié');
      });
    });

    const closeBtn = Sec.createEl('button', 'btn btn-sm', '✕ Fermer');
    closeBtn.type = 'button';
    closeBtn.addEventListener('click', closeArticle);

    actions.appendChild(fullLink);
    actions.appendChild(shareBtn);
    actions.appendChild(closeBtn);
    topRow.appendChild(actions);

    header.appendChild(topRow);
    header.appendChild(Sec.createEl('h2', 'reader-title', art.title));

    const meta = Sec.createEl('div', 'reader-meta');
    meta.appendChild(Sec.createEl('span', '', 'Publié le ' + formatDateFr(art.date)));
    meta.appendChild(Sec.createEl('span', '', 'Lecture : ' + art.readMinutes + ' min'));
    meta.appendChild(Sec.createEl('span', '', 'Par ' + (art.author || 'Neural Lab')));
    header.appendChild(meta);

    // Rendu 100% sûr par liste blanche de blocs structurés (zéro innerHTML)
    (art.blocks || []).forEach(function (blk) {
      if (blk.type === 'heading') {
        body.appendChild(Sec.createEl('h3', '', blk.text));
      } else if (blk.type === 'paragraph') {
        body.appendChild(Sec.createEl('p', '', blk.text));
      } else if (blk.type === 'list' && Array.isArray(blk.items)) {
        const ul = Sec.createEl('ul', 'reader-list');
        blk.items.forEach(function (item) {
          ul.appendChild(Sec.createEl('li', '', item));
        });
        body.appendChild(ul);
      } else if (blk.type === 'callout') {
        const variant = blk.variant === 'security' ? 'security' : (blk.variant === 'tip' ? 'tip' : '');
        const box = Sec.createEl('div', 'reader-callout ' + variant);
        box.appendChild(Sec.createEl('strong', '', (variant === 'security' ? '🛡️ ' : '💡 ') + (blk.title || 'Point clé')));
        box.appendChild(Sec.createEl('p', '', blk.text));
        body.appendChild(box);
      } else if (blk.type === 'prompt' || blk.type === 'code') {
        const wrap = Sec.createEl('div', 'reader-prompt-box');
        const pBar = Sec.createEl('div', 'reader-prompt-bar');
        const label = blk.type === 'prompt'
          ? '⚡ PROMPT — ' + (blk.label || 'Prêt à copier') + (blk.model ? ' (' + blk.model + ')' : '')
          : '</> ' + String(blk.language || 'CODE').toUpperCase();
        pBar.appendChild(Sec.createEl('span', '', label));

        const cBtn = Sec.createEl('button', 'btn btn-sm btn-primary', '📋 Copier');
        cBtn.type = 'button';
        cBtn.addEventListener('click', function () {
          Sec.copyTextSafe(blk.text).then(function () {
            cBtn.textContent = '✓ Copié';
            Sec.showToast('Contenu copié');
            setTimeout(function () { cBtn.textContent = '📋 Copier'; }, 1600);
          });
        });
        pBar.appendChild(cBtn);
        wrap.appendChild(pBar);
        wrap.appendChild(Sec.createEl('pre', 'reader-prompt-pre', blk.text));
        body.appendChild(wrap);
      }
    });

    backdrop.classList.remove('hidden');
    backdrop.scrollTop = 0;
    document.body.style.overflow = 'hidden';
    if (location.hash !== '#article-' + art.id) {
      history.replaceState(null, '', '#article-' + art.id);
    }
  }

  function closeArticle() {
    const backdrop = document.getElementById('reader-backdrop');
    if (backdrop) backdrop.classList.add('hidden');
    document.body.style.overflow = '';
    state.activeArticle = null;
    if (location.hash.startsWith('#article-')) {
      history.replaceState(null, '', location.pathname);
    }
  }

  function bindEvents() {
    // Filtres catégories articles
    document.querySelectorAll('[data-cat]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        document.querySelectorAll('[data-cat]').forEach(function (b) { b.classList.remove('active'); });
        btn.classList.add('active');
        state.category = btn.getAttribute('data-cat') || 'Tous';
        state.onlySaved = state.category === '__SAVED__';
        if (state.onlySaved) state.category = 'Tous';
        renderArticles();
      });
    });

    // Recherche temps réel
    const searchInput = document.getElementById('search-input');
    if (searchInput) {
      searchInput.addEventListener('input', function () {
        state.search = searchInput.value;
        renderArticles();
      });
    }

    // Tri
    const sortSel = document.getElementById('sort-select');
    if (sortSel) {
      sortSel.addEventListener('change', function () {
        state.sort = sortSel.value;
        renderArticles();
      });
    }

    // Filtres prompts
    document.querySelectorAll('[data-pcat]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        document.querySelectorAll('[data-pcat]').forEach(function (b) { b.classList.remove('active'); });
        btn.classList.add('active');
        state.promptCategory = btn.getAttribute('data-pcat') || 'Tous';
        renderPrompts();
      });
    });

    // Filtres modèles IA
    document.querySelectorAll('[data-mfilter]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        document.querySelectorAll('[data-mfilter]').forEach(function (b) { b.classList.remove('active'); });
        btn.classList.add('active');
        state.modelFilter = btn.getAttribute('data-mfilter') || 'Tous';
        renderModels();
      });
    });

    // Fermeture modale lecture + barre de progression
    const backdrop = document.getElementById('reader-backdrop');
    if (backdrop) {
      backdrop.addEventListener('click', function (ev) {
        if (ev.target === backdrop) closeArticle();
      });
      backdrop.addEventListener('scroll', function () {
        const bar = document.getElementById('read-progress-bar');
        if (!bar) return;
        const max = backdrop.scrollHeight - backdrop.clientHeight;
        const pct = max > 0 ? Math.min(100, Math.round((backdrop.scrollTop / max) * 100)) : 0;
        bar.style.width = pct + '%';
      });
    }

    document.addEventListener('keydown', function (ev) {
      if (ev.key === 'Escape' && state.activeArticle) closeArticle();
    });
  }

  async function boot() {
    initTheme();
    loadBookmarks();
    bindEvents();

    try {
      const results = await Promise.all([
        fetch('./data/articles.json').then(function (r) { return r.json(); }),
        fetch('./data/prompts.json').then(function (r) { return r.json(); }),
        fetch('./data/models.json').then(function (r) { return r.json(); }),
      ]);
      const drafts = loadLocalDrafts();
      state.articles = drafts.concat(Array.isArray(results[0]) ? results[0] : []);
      state.prompts = Array.isArray(results[1]) ? results[1] : [];
      state.models = Array.isArray(results[2]) ? results[2] : [];

      renderStats();
      renderFeatured();
      renderArticles();
      renderPrompts();
      renderModels();

      // Deep-linking sécurisé (#article-<id>)
      if (location.hash.startsWith('#article-')) {
        const targetId = location.hash.slice('#article-'.length);
        openArticle(targetId);
      }
    } catch (err) {
      Sec.showToast('Erreur de chargement des données locales');
      console.error(err);
    }
  }

  document.addEventListener('DOMContentLoaded', boot);
})();
