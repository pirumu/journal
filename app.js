// ============================================
// pirumu::BLOG — Theme + Language Engine
// ============================================

(function () {
  const STORAGE_THEME = 'pirumu-theme';
  const STORAGE_LANG = 'pirumu-lang';

  // ---- Theme ----
  function getPreferredTheme() {
    const stored = localStorage.getItem(STORAGE_THEME);
    if (stored) return stored;
    return window.matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem(STORAGE_THEME, theme);

    const btn = document.getElementById('theme-toggle');
    if (btn) btn.textContent = theme === 'dark' ? 'light' : 'dark';

    // Update giscus theme if present
    const giscusFrame = document.querySelector('iframe.giscus-frame');
    if (giscusFrame) {
      giscusFrame.contentWindow.postMessage(
        { giscus: { setConfig: { theme: theme === 'dark' ? 'dark_dimmed' : 'light' } } },
        'https://giscus.app'
      );
    }
  }

  // ---- Language ----
  function getPreferredLang() {
    const stored = localStorage.getItem(STORAGE_LANG);
    if (stored) return stored;
    const nav = navigator.language || '';
    return nav.startsWith('vi') ? 'vi' : 'en';
  }

  function applyLang(lang) {
    document.documentElement.setAttribute('data-lang', lang);
    document.documentElement.setAttribute('lang', lang);
    localStorage.setItem(STORAGE_LANG, lang);

    const btn = document.getElementById('lang-toggle');
    if (btn) btn.textContent = lang === 'vi' ? 'EN' : 'VI';
  }

  // ---- Init ----
  // Apply theme immediately to prevent flash
  applyTheme(getPreferredTheme());
  applyLang(getPreferredLang());

  document.addEventListener('DOMContentLoaded', function () {
    // Theme toggle
    const themeBtn = document.getElementById('theme-toggle');
    if (themeBtn) {
      applyTheme(getPreferredTheme());
      themeBtn.addEventListener('click', function () {
        const current = document.documentElement.getAttribute('data-theme');
        applyTheme(current === 'dark' ? 'light' : 'dark');
      });
    }

    // Language toggle
    const langBtn = document.getElementById('lang-toggle');
    if (langBtn) {
      applyLang(getPreferredLang());
      langBtn.addEventListener('click', function () {
        const current = document.documentElement.getAttribute('data-lang');
        applyLang(current === 'vi' ? 'en' : 'vi');
      });
    }

    // Listen for system theme changes
    window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', function (e) {
      if (!localStorage.getItem(STORAGE_THEME)) {
        applyTheme(e.matches ? 'dark' : 'light');
      }
    });

    // KaTeX auto-render
    if (typeof renderMathInElement !== 'undefined') {
      renderMathInElement(document.body, {
        delimiters: [
          { left: '$$', right: '$$', display: true },
          { left: '\\[', right: '\\]', display: true },
          { left: '\\(', right: '\\)', display: false },
          { left: '$', right: '$', display: false },
        ],
        throwOnError: false,
      });
    }
  });
})();
