'use strict';

(function () {
  const Sec = window.NeuralSec;
  const LOCAL_DRAFTS_KEY = 'neurallab_studio_drafts_v1';
  const THEME_KEY = 'neurallab_theme_v1';

  let baseArticles = [];

  function parseStructuredBody(rawText) {
    const blocks = [];
    const chunks = String(rawText || '').split(/\n\s*\n/);
    chunks.forEach(function (chunk) {
      const trimmed = chunk.trim();
      if (!trimmed) return;
      const lines = trimmed.split('\n').map(function (l) { return l.trim(); }).filter(Boolean);
      if (lines.length === 1 && lines[0].startsWith('## ')) {
        blocks.push({ type: 'heading', text: lines[0].slice(3).trim() });
      } else if (lines.every(function (l) { return l.startsWith('- '); })) {
        blocks.push({
          type: 'list',
          items: lines.map(function (l) { return l.slice(2).trim(); }),
        });
      } else {
        blocks.push({ type: 'paragraph', text: lines.join(' ') });
      }
    });
    return blocks;
  }

  function buildArticleFromForm() {
    const title = document.getElementById('st-title').value.trim();
    const category = document.getElementById('st-cat').value;
    const level = document.getElementById('st-level').value;
    const tags = document.getElementById('st-tags').value
      .split(',')
      .map(function (s) { return s.trim(); })
      .filter(Boolean)
      .slice(0, 6);
    const summary = document.getElementById('st-summary').value.trim();
    const bodyText = document.getElementById('st-body').value;
    const promptText = document.getElementById('st-prompt').value.trim();
    const calloutText = document.getElementById('st-callout').value.trim();

    const blocks = parseStructuredBody(bodyText);
    if (promptText) {
      blocks.push({
        type: 'prompt',
        label: 'Prompt associé',
        model: 'Multi-modèles',
        text: promptText,
      });
    }
    if (calloutText) {
      blocks.push({
        type: 'callout',
        variant: category === 'Cybersécurité' ? 'security' : 'tip',
        title: category === 'Cybersécurité' ? 'Alerte Cybersécurité' : 'Conseil Pro',
        text: calloutText,
      });
    }

    const words = (summary + ' ' + bodyText + ' ' + promptText).split(/\s+/).filter(Boolean).length;
    const readMinutes = Math.max(2, Math.round(words / 180));
    const today = new Date().toISOString().slice(0, 10);

    return {
      id: Sec.sanitizeSlug(title),
      title: title || 'Titre de votre article IA',
      category: category,
      level: level,
      readMinutes: readMinutes,
      date: today,
      author: 'Vincent · Neural Lab',
      featured: false,
      tags: tags.length ? tags : [category],
      summary: summary || 'Votre résumé apparaîtra ici en temps réel.',
      blocks: blocks,
    };
  }

  function renderPreview() {
    const art = buildArticleFromForm();
    const cardHost = document.getElementById('studio-preview-card');
    const bodyHost = document.getElementById('studio-preview-body');
    Sec.clearEl(cardHost);
    Sec.clearEl(bodyHost);

    const card = Sec.createEl('article', 'article-card');
    const top = Sec.createEl('div', 'card-meta-top');
    top.appendChild(Sec.createEl('span', Sec.categoryBadgeClass(art.category), art.category));
    top.appendChild(Sec.createEl('span', 'card-time', art.readMinutes + ' min · ' + art.level));
    card.appendChild(top);
    card.appendChild(Sec.createEl('h3', '', art.title));
    card.appendChild(Sec.createEl('p', '', art.summary));
    const tRow = Sec.createEl('div', 'card-tags');
    art.tags.forEach(function (t) { tRow.appendChild(Sec.createEl('span', 'tag-chip', '#' + t)); });
    card.appendChild(tRow);
    cardHost.appendChild(card);

    const wrap = Sec.createEl('div', 'reader-body');
    art.blocks.forEach(function (blk) {
      if (blk.type === 'heading') wrap.appendChild(Sec.createEl('h3', '', blk.text));
      else if (blk.type === 'paragraph') wrap.appendChild(Sec.createEl('p', '', blk.text));
      else if (blk.type === 'list') {
        const ul = Sec.createEl('ul', 'reader-list');
        blk.items.forEach(function (i) { ul.appendChild(Sec.createEl('li', '', i)); });
        wrap.appendChild(ul);
      } else if (blk.type === 'prompt') {
        const pBox = Sec.createEl('div', 'reader-prompt-box');
        pBox.appendChild(Sec.createEl('div', 'reader-prompt-bar', '⚡ PROMPT PRÊT À COPIER'));
        pBox.appendChild(Sec.createEl('pre', 'reader-prompt-pre', blk.text));
        wrap.appendChild(pBox);
      } else if (blk.type === 'callout') {
        const cBox = Sec.createEl('div', 'reader-callout ' + (blk.variant || ''));
        cBox.appendChild(Sec.createEl('strong', '', blk.title));
        cBox.appendChild(Sec.createEl('p', '', blk.text));
        wrap.appendChild(cBox);
      }
    });
    bodyHost.appendChild(wrap);
  }

  function loadDrafts() {
    try {
      const raw = localStorage.getItem(LOCAL_DRAFTS_KEY);
      const parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed : [];
    } catch (_) {
      return [];
    }
  }

  function saveDraft(art) {
    const drafts = loadDrafts().filter(function (d) { return d.id !== art.id; });
    drafts.unshift(art);
    localStorage.setItem(LOCAL_DRAFTS_KEY, JSON.stringify(drafts));
  }

  function exportCompleteJson() {
    const merged = loadDrafts().concat(baseArticles);
    const blob = new Blob([JSON.stringify(merged, null, 2)], { type: 'application/json;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'articles.json';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    Sec.showToast('articles.json exporté — remplacez data/articles.json puis déployez');
  }

  document.addEventListener('DOMContentLoaded', function () {
    const savedTheme = localStorage.getItem(THEME_KEY) || 'dark';
    document.documentElement.setAttribute('data-theme', savedTheme);

    fetch('./data/articles.json')
      .then(function (r) { return r.json(); })
      .then(function (d) { if (Array.isArray(d)) baseArticles = d; })
      .catch(function () {});

    const form = document.getElementById('studio-form');
    form.addEventListener('input', renderPreview);
    form.addEventListener('change', renderPreview);
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      const art = buildArticleFromForm();
      saveDraft(art);
      Sec.showToast('Article enregistré ! Visible immédiatement sur le Blog.');
    });

    document.getElementById('btn-export-json').addEventListener('click', exportCompleteJson);
    document.getElementById('btn-clear-drafts').addEventListener('click', function () {
      localStorage.removeItem(LOCAL_DRAFTS_KEY);
      Sec.showToast('Brouillons locaux effacés');
    });

    renderPreview();
  });
})();
