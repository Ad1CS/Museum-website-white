(() => {
  const menu = document.querySelector('.mp-navigation');
  const toggle = document.getElementById('mp-menu-toggle');
  if (!menu || !toggle) return;

  const narrow = matchMedia('(max-width: 1000px)');
  const profile = document.querySelector('.mp-profile');
  const lookup = document.querySelector('.mp-lookup');
  const search = document.getElementById('mp-search');
  const hits = document.getElementById('mp-hits');
  document.querySelectorAll('.submit-row input[name="_continue"]').forEach(button => {
    button.value = 'Сохранить и остаться';
  });
  document.querySelectorAll('.submit-row input[name="_addanother"]').forEach(button => {
    button.value = 'Сохранить и добавить';
  });
  const filter = document.querySelector('#changelist-filter');
  if (filter) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'mp-filter-toggle';
    button.textContent = 'Фильтры';
    button.setAttribute('aria-controls', filter.id);
    button.setAttribute('aria-expanded', 'false');
    filter.hidden = true;
    button.addEventListener('click', () => {
      filter.hidden = !filter.hidden;
      button.setAttribute('aria-expanded', String(!filter.hidden));
    });
    const toolbar = document.querySelector('#toolbar');
    if (toolbar) toolbar.prepend(button);
    else document.querySelector('#changelist').before(button);
  }
  const setMenu = open => {
    document.body.classList.toggle('mp-menu-open', open);
    toggle.setAttribute('aria-expanded', String(open));
  };
  setMenu(!narrow.matches && localStorage.getItem('museum-nav') !== 'closed');
  narrow.addEventListener('change', () => setMenu(!narrow.matches));
  toggle.addEventListener('click', () => {
    const open = !document.body.classList.contains('mp-menu-open');
    setMenu(open);
    if (!narrow.matches) localStorage.setItem('museum-nav', open ? 'open' : 'closed');
    window.dispatchEvent(new Event('resize'));
  });
  document.querySelector('.mp-scrim').addEventListener('click', () => setMenu(false));
  const active = menu.querySelector('[aria-current="page"]');
  if (active) active.scrollIntoView({block: 'nearest'});

  let timer;
  let pending;
  function closeSearch() {
    clearTimeout(timer);
    if (pending) pending.abort();
    hits.hidden = true;
    search.setAttribute('aria-expanded', 'false');
  }

  function addResult(title, url, section) {
    const link = document.createElement('a');
    link.href = url;
    link.textContent = title;
    const type = document.createElement('small');
    type.textContent = section;
    link.appendChild(type);
    hits.appendChild(link);
  }

  function updateSearch() {
    closeSearch();
    const query = search.value.trim().toLowerCase();
    hits.replaceChildren();
    const matches = [...menu.querySelectorAll('.mp-model a:not(.mp-plus)')].filter(link =>
      (link.closest('details').querySelector('summary').innerText + ' ' + link.textContent).toLowerCase().includes(query)
    );
    matches.slice(0, 8).forEach(link => addResult(link.textContent, link.href, 'Раздел'));
    hits.hidden = false;
    search.setAttribute('aria-expanded', 'true');
    const status = document.createElement('p');
    hits.appendChild(status);
    if (query.length < 2) {
      status.textContent = 'Для поиска по записям введите хотя бы два символа.';
      return;
    }
    status.textContent = 'Ищем записи…';
    timer = setTimeout(async () => {
      pending = new AbortController();
      try {
        const response = await fetch(lookup.dataset.url + '?q=' + encodeURIComponent(query), {signal: pending.signal});
        if (!response.ok) throw Error(response.status);
        const data = await response.json();
        if (!status.isConnected) return;
        if (data.results.length || matches.length) status.remove();
        else status.textContent = 'Совпадений нет';
        data.results.forEach(row => addResult(row.label, row.url, row.section));
      } catch (error) {
        if (error.name !== 'AbortError') status.textContent = 'Не удалось загрузить записи.';
      }
    }, 220);
  }
  search.addEventListener('input', updateSearch);
  search.addEventListener('focus', updateSearch);
  lookup.addEventListener('keydown', event => {
    if (hits.hidden) return;
    const links = [search, ...hits.querySelectorAll('a')];
    if (event.key === 'Enter' && event.target === search) links[1]?.click();
    if (event.key !== 'ArrowDown' && event.key !== 'ArrowUp') return;
    event.preventDefault();
    const step = event.key === 'ArrowDown' ? 1 : -1;
    links[(links.indexOf(event.target) + step + links.length) % links.length].focus();
  });
  document.addEventListener('keydown', event => {
    if ((event.ctrlKey || event.metaKey) && (event.code === 'KeyK' || event.key.toLowerCase() === 'k')) {
      event.preventDefault();
      search.focus();
      search.select();
    }
    if (event.key === 'Escape') {
      closeSearch();
      profile.open = false;
      if (narrow.matches) setMenu(false);
    }
  });
  document.addEventListener('click', event => {
    if (!profile.contains(event.target)) profile.open = false;
    if (!lookup.contains(event.target)) closeSearch();
  });
  lookup.addEventListener('focusout', event => {
    if (!lookup.contains(event.relatedTarget)) closeSearch();
  });
})();
