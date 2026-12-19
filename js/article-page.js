'use strict';

(function () {
  const Sec = window.NeuralSec;
  const THEME_KEY = 'neurallab_theme_v1';

  document.addEventListener('DOMContentLoaded', function () {
    const saved = localStorage.getItem(THEME_KEY) || 'dark';
    document.documentElement.setAttribute('data-theme', saved);

    const tBtn = document.getElementById('theme-toggle');
    if (tBtn) {
      tBtn.textContent = saved === 'dark' ? '☀ Clair' : '☾ Sombre';
      tBtn.addEventListener('click', function () {
        const cur = document.documentElement.getAttribute('data-theme') || 'dark';
        const next = cur === 'dark' ? 'light' : 'dark';
        document.documentElement.setAttribute('data-theme', next);
        localStorage.setItem(THEME_KEY, next);
        tBtn.textContent = next === 'dark' ? '☀ Clair' : '☾ Sombre';
      });
    }

    document.querySelectorAll('[data-copy-target]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        const id = btn.getAttribute('data-copy-target');
        const target = id ? document.getElementById(id) : null;
        if (!target) return;
        Sec.copyTextSafe(target.textContent || '').then(function () {
          const prev = btn.textContent;
          btn.textContent = '✓ Copié !';
          Sec.showToast('Copié dans le presse-papiers');
          setTimeout(function () { btn.textContent = prev; }, 1600);
        });
      });
    });

    const shareBtn = document.getElementById('btn-share-article');
    if (shareBtn) {
      shareBtn.addEventListener('click', function () {
        Sec.copyTextSafe(location.href).then(function () {
          Sec.showToast('Lien canonique de l’article copié');
        });
      });
    }

    const bar = document.getElementById('page-read-progress');
    if (bar) {
      window.addEventListener('scroll', function () {
        const doc = document.documentElement;
        const max = doc.scrollHeight - doc.clientHeight;
        const pct = max > 0 ? Math.min(100, Math.round((window.scrollY / max) * 100)) : 0;
        bar.style.width = pct + '%';
      }, { passive: true });
    }
  });
})();
