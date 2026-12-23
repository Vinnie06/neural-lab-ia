'use strict';

/**
 * Module de défense XSS / DOM sécurisé pour Neural Lab IA.
 * Aucun usage de innerHTML, document.write, eval ou gestionnaire inline.
 */
window.NeuralSec = (function () {
  function clearEl(el) {
    while (el && el.firstChild) {
      el.removeChild(el.firstChild);
    }
  }

  function createEl(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) {
      node.textContent = String(text);
    }
    return node;
  }

  function sanitizeUrl(raw) {
    if (typeof raw !== 'string') return '#';
    const trimmed = raw.trim();
    if (trimmed.startsWith('#') || trimmed.startsWith('./') || trimmed.startsWith('/')) {
      return trimmed;
    }
    try {
      const parsed = new URL(trimmed);
      if (parsed.protocol === 'https:' || parsed.protocol === 'http:') {
        return parsed.toString();
      }
    } catch (_) {
      return '#';
    }
    return '#';
  }

  function sanitizeSlug(raw) {
    return String(raw || '')
      .toLowerCase()
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-+|-+$/g, '')
      .slice(0, 70) || 'article-' + Date.now();
  }

  function categoryBadgeClass(category) {
    const c = String(category || '').toLowerCase();
    if (c.includes('danger') || c.includes('risque') || c.includes('cyber') || c.includes('sécur')) return 'badge badge-cyber';
    if (c.includes('actualit') || c.includes('agent')) return 'badge badge-agents';
    if (c.includes('nouveaut') || c.includes('modèle') || c.includes('modele')) return 'badge badge-models';
    if (c.includes('prompt')) return 'badge badge-prompts';
    return 'badge badge-tips';
  }

  async function copyTextSafe(text) {
    const str = String(text || '');
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(str);
      return true;
    }
    const ta = document.createElement('textarea');
    ta.value = str;
    ta.setAttribute('readonly', '');
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    const ok = document.execCommand('copy');
    document.body.removeChild(ta);
    return ok;
  }

  function showToast(message) {
    const el = document.getElementById('toast');
    if (!el) return;
    el.textContent = String(message || '');
    el.classList.add('show');
    clearTimeout(el._timer);
    el._timer = setTimeout(function () {
      el.classList.remove('show');
    }, 2800);
  }

  return Object.freeze({
    clearEl: clearEl,
    createEl: createEl,
    sanitizeUrl: sanitizeUrl,
    sanitizeSlug: sanitizeSlug,
    categoryBadgeClass: categoryBadgeClass,
    copyTextSafe: copyTextSafe,
    showToast: showToast,
  });
})();
