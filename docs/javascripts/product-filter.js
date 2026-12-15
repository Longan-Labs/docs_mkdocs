(() => {
  const query = document.querySelector('#ll-query');
  const count = document.querySelector('#ll-count');
  const groups = document.querySelectorAll('#ll-list section');
  const normalize = text => text.toLowerCase().replace(/[^a-z0-9]+/g, '');
  const entries = Array.from(document.querySelectorAll('#ll-list li'), item => ({
    item, key: normalize(item.textContent)
  }));

  function filter() {
    const term = normalize(query.value);
    let matches = 0;
    for (const { item, key } of entries) {
      item.hidden = !key.includes(term);
      if (!item.hidden) matches++;
    }
    for (const group of groups) group.hidden = !group.querySelector('li:not([hidden])');
    document.querySelector('#ll-featured').hidden = Boolean(term);
    count.textContent = !term ? '' : matches
      ? matches + (matches === 1 ? ' product' : ' products')
      : 'No products found. Try a shorter name or use the site search above.';
  }

  query.addEventListener('input', filter);
  document.querySelector('#ll-filter').hidden = false;
  filter();
})();
