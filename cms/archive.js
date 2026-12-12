(() => {
  const jump = document.getElementById('edition');
  if (jump) {
    jump.parentElement.hidden = false;
    jump.addEventListener('change', () => {
      const target = document.getElementById(jump.value);
      if (!target) return;
      location.hash = target.id;
      target.focus({preventScroll: true});
      jump.value = '';
    });
  }

  const query = document.getElementById('archive-query');
  if (!query) return;
  const year = document.getElementById('an');
  const topic = document.getElementById('tema');
  const status = document.getElementById('archive-status');
  const reset = document.getElementById('clear-filters');
  const empty = document.querySelector('.no-results');
  const normalize = value => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const articles = Array.from(document.querySelectorAll('.archive-card'), node => ({
    node, text: normalize(node.textContent)
  }));
  const inputs = {q:query, an:year, tema:topic};

  function update(writeURL) {
    const terms = normalize(query.value.trim()).split(/\s+/);
    let total = 0;
    for (const {node, text} of articles) {
      node.hidden = (year.value && node.dataset.published !== year.value)
        || (topic.value && node.dataset.topic !== topic.value)
        || !terms.every(term => text.includes(term));
      if (!node.hidden) total++;
    }
    status.textContent = total === 1 ? '1 articol' : total + (total % 100 >= 20 || total % 100 === 0 && total ? ' de articole' : ' articole');
    empty.hidden = total !== 0;
    reset.hidden = !(year.value || topic.value || query.value);
    if (!writeURL) return;
    const url = new URL(location.href);
    for (const [key, input] of Object.entries(inputs)) {
      if (input.value) url.searchParams.set(key, input.value);
      else url.searchParams.delete(key);
    }
    history.replaceState(history.state, '', url);
  }

  function restore() {
    const params = new URLSearchParams(location.search);
    for (const [key, input] of Object.entries(inputs)) {
      input.value = params.get(key) || '';
      if (!input.value) input.value = '';
    }
    update(false);
  }
  query.addEventListener('input', () => update(true));
  for (const select of [topic, year]) select.addEventListener('change', () => update(true));
  reset.addEventListener('click', () => {
    query.value = year.value = topic.value = '';
    update(true);
    query.focus();
  });
  window.addEventListener('popstate', restore);
  document.querySelector('.archive-filter').hidden = false;
  restore();
})();
