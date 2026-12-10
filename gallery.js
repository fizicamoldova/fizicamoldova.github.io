const gallery = document.querySelector('.team-gallery');
if (gallery) {
  const slides = [...gallery.querySelectorAll('.team-slide')];
  const frame = gallery.querySelector('.team-slides');
  const status = gallery.querySelector('#gallery-status');
  const controls = gallery.querySelector('[data-gallery-controls]');
  const slot = frame.parentElement;
  const viewer = gallery.querySelector('dialog');
  const expand = gallery.querySelector('.photo-expand');
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  let current = 0;
  let target = 0;
  let revision = 0;
  let loading = false;
  let inView = false;
  let hovering = false;
  const firstSlideDelay = 2400;
  const slideDelay = 4800;
  let hasNavigated = false;
  let timer;
  let transition;
  let outgoing;

  function schedule() {
    clearTimeout(timer);
    const focusedControl = gallery.querySelector(':focus-visible');
    if (!reducedMotion.matches && !navigator.connection?.saveData && !viewer.open &&
        !loading && inView && !hovering && !focusedControl && !document.hidden) {
      timer = setTimeout(() => move(1), hasNavigated ? slideDelay : firstSlideDelay);
    }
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
    hasNavigated = true;
    target = (target + step + slides.length) % slides.length;
    const next = target;
    const request = ++revision;
    loading = true;
    const photo = slides[next].querySelector('img');
    if (!photo.hasAttribute('src')) photo.src = photo.dataset.src;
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
      if (viewer.open) loadOriginal(photo);

      if (reducedMotion.matches) {
        finishTransition();
      } else {
        transition = incoming.animate([{opacity: 0}, {opacity: 1}], {duration: 340, easing: 'ease-out'});
        transition.onfinish = finishTransition;
      }

      if (manual) status.textContent = incoming.querySelector('figcaption').textContent;
    } catch {
      if (manual && request === revision) status.textContent = 'Fotografia nu a putut fi încărcată.';
    } finally {
      if (request === revision) {
        loading = false;
        schedule();
      }
    }
  }

  async function loadOriginal(photo) {
    if (photo.getAttribute('src') === photo.dataset.original) return;
    const original = new Image();
    original.src = photo.dataset.original;
    try {
      await original.decode();
      if (viewer.open && slides[current].contains(photo)) photo.src = photo.dataset.original;
    } catch {
      // The decoded preview is still available in the viewer.
    }
  }

  expand.addEventListener('click', () => {
    clearTimeout(timer);
    viewer.append(frame);
    viewer.showModal();
    loadOriginal(slides[current].querySelector('img'));
  });
  viewer.querySelector('.photo-close').addEventListener('click', () => viewer.close());
  viewer.addEventListener('click', event => {
    if (event.target === viewer) viewer.close();
  });
  viewer.addEventListener('close', () => {
    slot.append(frame);
    expand.focus({preventScroll: true});
    hovering = matchMedia('(hover: hover)').matches && gallery.matches(':hover');
    schedule();
  });
  controls.hidden = false;
  controls.querySelector('[data-gallery-prev]').addEventListener('click', () => move(-1, true));
  controls.querySelector('[data-gallery-next]').addEventListener('click', () => move(1, true));
  gallery.addEventListener('keydown', event => {
    if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
    event.preventDefault();
    move(event.key === 'ArrowRight' ? 1 : -1, true);
  });

  let touchStart;
  let lastSwipe = -Infinity;
  frame.addEventListener('click', event => {
    if (event.detail && performance.now() - lastSwipe < 400) event.stopImmediatePropagation();
  }, true);
  frame.addEventListener('touchstart', event => {
    touchStart = event.touches.length === 1 ? event.changedTouches[0] : null;
    if (touchStart) clearTimeout(timer);
  }, {passive: true});
  frame.addEventListener('touchend', event => {
    if (!touchStart) return;
    const end = event.changedTouches[0];
    const x = end.clientX - touchStart.clientX;
    const y = end.clientY - touchStart.clientY;
    touchStart = null;
    if (Math.abs(x) > 40 && Math.abs(x) > Math.abs(y) * 1.25) {
      lastSwipe = performance.now();
      move(x < 0 ? 1 : -1, true);
    } else schedule();
  }, {passive: true});
  frame.addEventListener('touchcancel', () => { touchStart = null; schedule(); });

  gallery.addEventListener('pointerenter', event => {
    if (event.pointerType === 'mouse') hovering = true;
    schedule();
  });
  gallery.addEventListener('pointerleave', () => { hovering = false; schedule(); });
  gallery.addEventListener('focusin', schedule);
  gallery.addEventListener('focusout', () => queueMicrotask(schedule));
  document.addEventListener('visibilitychange', schedule);
  reducedMotion.addEventListener('change', event => {
    if (event.matches) finishTransition();
    schedule();
  });
  new IntersectionObserver(([entry]) => {
    inView = entry.isIntersecting;
    schedule();
  }, {threshold: 0.25}).observe(frame);
}
