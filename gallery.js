const gallery = document.querySelector('.team-gallery');
if (gallery) {
  const slides = [...gallery.querySelectorAll('.team-slide')];
  const frame = gallery.querySelector('.team-slides');
  const status = gallery.querySelector('#gallery-status');
  const controls = gallery.querySelector('[data-gallery-controls]');
  const toggle = gallery.querySelector('[data-gallery-toggle]');
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  let current = 0;
  let target = 0;
  let revision = 0;
  let loading = false;
  let paused = reducedMotion.matches;
  let inView = false;
  let hovering = false;
  let timer;
  let transition;
  let outgoing;

  function schedule() {
    clearTimeout(timer);
    const focusedControl = gallery.querySelector(':focus-visible:not([data-gallery-toggle])');
    if (!paused && !loading && inView && !hovering && !focusedControl && !document.hidden) {
      timer = setTimeout(() => move(1), 6000);
    }
  }

  function updateToggle() {
    toggle.classList.toggle('is-paused', paused);
    toggle.setAttribute('aria-label', paused ? 'Pornește caruselul' : 'Pune caruselul pe pauză');
    schedule();
  }

  function finishTransition() {
    transition?.cancel();
    if (outgoing) {
      outgoing.hidden = true;
      outgoing.classList.remove('is-outgoing');
    }
    outgoing = null;
    transition = null;
  }

  async function move(step, manual = false) {
    clearTimeout(timer);
    target = (target + step + slides.length) % slides.length;
    const next = target;
    const request = ++revision;
    loading = true;
    const photo = slides[next].querySelector('img');
    photo.loading = 'eager';
    try {
      await photo.decode();
      if (request !== revision || next === current) return;

      finishTransition();
      outgoing = slides[current];
      outgoing.classList.add('is-outgoing');
      outgoing.setAttribute('aria-hidden', 'true');
      const incoming = slides[next];
      incoming.removeAttribute('aria-hidden');
      incoming.hidden = false;
      current = next;

      if (reducedMotion.matches) {
        finishTransition();
      } else {
        transition = incoming.animate([{opacity: 0}, {opacity: 1}], {duration: 340, easing: 'ease-out'});
        transition.onfinish = finishTransition;
      }

      if (manual) status.textContent = incoming.getAttribute('aria-label');
    } catch {
      if (manual && request === revision) status.textContent = 'Fotografia nu a putut fi încărcată.';
    } finally {
      if (request === revision) {
        loading = false;
        schedule();
      }
    }
  }

  controls.hidden = false;
  updateToggle();
  toggle.addEventListener('click', () => {
    paused = !paused;
    updateToggle();
  });
  controls.querySelector('[data-gallery-prev]').addEventListener('click', () => move(-1, true));
  controls.querySelector('[data-gallery-next]').addEventListener('click', () => move(1, true));
  frame.addEventListener('keydown', event => {
    if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
    event.preventDefault();
    move(event.key === 'ArrowRight' ? 1 : -1, true);
  });

  let touchStart;
  frame.addEventListener('touchstart', event => { touchStart = event.touches.length === 1 ? event.changedTouches[0] : null; }, {passive: true});
  frame.addEventListener('touchend', event => {
    if (!touchStart) return;
    const end = event.changedTouches[0];
    const x = end.clientX - touchStart.clientX;
    const y = end.clientY - touchStart.clientY;
    touchStart = null;
    if (Math.abs(x) > 50 && Math.abs(x) > Math.abs(y)) move(x < 0 ? 1 : -1, true);
  }, {passive: true});
  frame.addEventListener('touchcancel', () => { touchStart = null; });

  gallery.addEventListener('pointerenter', event => {
    if (event.pointerType === 'mouse') hovering = true;
    schedule();
  });
  gallery.addEventListener('pointerleave', () => { hovering = false; schedule(); });
  gallery.addEventListener('focusin', schedule);
  gallery.addEventListener('focusout', () => queueMicrotask(schedule));
  document.addEventListener('visibilitychange', schedule);
  reducedMotion.addEventListener('change', event => {
    paused = event.matches;
    if (paused) finishTransition();
    updateToggle();
  });
  new IntersectionObserver(([entry]) => {
    inView = entry.isIntersecting;
    schedule();
  }, {threshold: 0.25}).observe(frame);
}
