(() => {
  const { lang, pages } = document.currentScript.dataset;
  const editions = JSON.parse(pages);
  const key = 'longan.docs.language';
  const supported = code => Object.hasOwn(editions, code);
  function target(href) {
    const url = new URL(href, location.href);
    url.search = location.search;
    url.hash = location.hash;
    return url.href;
  }

  // Explicit language paths are shareable. Only negotiate unprefixed URLs.
  if (lang === 'en' && location.protocol !== 'file:' &&
      new URLSearchParams(location.search).get('lang') !== 'en') {
    let choice;
    try { choice = localStorage.getItem(key); } catch {}
    if (!supported(choice)) {
      choice = (navigator.languages || [navigator.language])
        .map(tag => tag.toLowerCase().split('-')[0]).find(supported);
    }
    if (choice && choice !== 'en') location.replace(target(editions[choice].href));
  }

  function updateLinks() {
    for (const link of document.querySelectorAll('[data-lang-link]')) {
      link.href = target(editions[link.dataset.langLink].href);
    }
  }
  document.addEventListener('DOMContentLoaded', updateLinks);
  window.addEventListener('hashchange', updateLinks);
  document.addEventListener('click', event => {
    const link = event.target.closest('[data-lang-link]');
    if (link) {
      try { localStorage.setItem(key, link.dataset.langLink); } catch {}
      link.href = target(editions[link.dataset.langLink].href);
      if (link.dataset.langLink === 'en') {
        try { if (localStorage.getItem(key) === 'en') return; } catch {}
        const url = new URL(link.href);
        url.searchParams.set('lang', 'en');
        link.href = url.href;
      }
    }
    const menu = document.querySelector('.ll-languages');
    if (menu && !menu.contains(event.target)) menu.open = false;
  });
  document.addEventListener('keydown', event => {
    const menu = document.querySelector('.ll-languages[open]');
    if (menu && event.key === 'Escape') {
      menu.open = false;
      menu.querySelector('summary').focus();
    }
  });
})();
