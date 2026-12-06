const search=document.querySelector('.local-search');const items=[...document.querySelectorAll('.searchable-item')];const noResults=document.querySelector('.no-results');const count=document.getElementById('archive-count');let activeYear='all';function applyFilters(){const query=(search?.value||'').trim().toLocaleLowerCase('ro');let shown=0;for(const item of items){const norm=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLocaleLowerCase('ro');const matchesText=!query||norm((item.dataset.search||'')+' '+item.textContent).includes(norm(query));const time=item.querySelector('time');const matchesYear=activeYear==='all'||time?.getAttribute('datetime')?.startsWith(activeYear);const visible=matchesText&&matchesYear;item.classList.toggle('is-hidden',!visible);if(visible)shown++}if(noResults)noResults.hidden=shown!==0;if(count)count.textContent=shown+' articole'}search?.addEventListener('input',applyFilters);document.querySelectorAll('[data-year]').forEach(button=>button.addEventListener('click',()=>{document.querySelectorAll('[data-year]').forEach(item=>item.classList.remove('active'));button.classList.add('active');activeYear=button.dataset.year;applyFilters()}));const params=new URLSearchParams(location.search);if(search&&params.get('q')){search.value=params.get('q');applyFilters()}

const menuToggle = document.querySelector('.menu-toggle');
if (menuToggle) {
  const menu = document.getElementById(menuToggle.getAttribute('aria-controls'));
  const mobile = matchMedia('(max-width: 46rem)');
  const isOpen = () => mobile.matches && menuToggle.getAttribute('aria-expanded') === 'true';
  const setOpen = open => menuToggle.setAttribute('aria-expanded', String(open));

  menuToggle.hidden = false;
  menuToggle.addEventListener('click', () => setOpen(!isOpen()));
  mobile.addEventListener('change', () => setOpen(false));
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && isOpen()) {
      setOpen(false);
      menuToggle.focus();
    }
  });
  document.addEventListener('click', event => {
    if (isOpen() && !menu.contains(event.target) && !menuToggle.contains(event.target)) {
      if (menu.contains(document.activeElement)) menuToggle.focus();
      setOpen(false);
    }
  });
}
