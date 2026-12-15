(() => {
  const query = document.querySelector('#ll-query');
  const count = document.querySelector('#ll-count');
  const groups = document.querySelectorAll('#ll-list section');
  const normalize = text => text.normalize('NFKD').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '');
  const entries = Array.from(document.querySelectorAll('#ll-list li'), item => ({
    item, key: normalize(item.textContent + ' ' + item.dataset.model)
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
      ? matches + ' ' + (matches === 1 ? count.dataset.one : count.dataset.many)
      : count.dataset.empty;
  }

  query.addEventListener('input', filter);
  document.querySelector('#ll-filter').hidden = false;
  filter();
})();
