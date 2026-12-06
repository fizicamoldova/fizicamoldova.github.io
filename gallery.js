const gallery = document.querySelector('.team-gallery');
if (gallery) {
  const slides = [...gallery.querySelectorAll('.team-slide')];
  const frame = gallery.querySelector('.team-slides');
  const status = gallery.querySelector('#gallery-status');
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  let index = 0;
  let inView = false;
  let hovering = false;
  let focused = false;
  let timer;

  function schedule() {
    clearTimeout(timer);
    if (!reducedMotion.matches && inView && !hovering && !focused && !document.hidden) {
      timer = setTimeout(() => show(index + 1), 5000);
    }
  }

  function show(next, manual = false) {
    status.setAttribute('aria-live', manual ? 'polite' : 'off');
    slides[index].hidden = true;
    index = (next + slides.length) % slides.length;
    slides[index].hidden = false;
    status.textContent = slides[index].getAttribute('aria-label');
    schedule();
  }

  gallery.querySelector('[data-gallery-arrows]').hidden = false;
  gallery.querySelector('[data-gallery-prev]').addEventListener('click', () => show(index - 1, true));
  gallery.querySelector('[data-gallery-next]').addEventListener('click', () => show(index + 1, true));
  frame.addEventListener('keydown', event => {
    if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
    event.preventDefault();
    show(index + (event.key === 'ArrowRight' ? 1 : -1), true);
  });
  let touchStart;
  frame.addEventListener('touchstart', event => { touchStart = event.changedTouches[0]; }, { passive: true });
  frame.addEventListener('touchend', event => {
    if (!touchStart) return;
    const end = event.changedTouches[0];
    const x = end.clientX - touchStart.clientX;
    const y = end.clientY - touchStart.clientY;
    touchStart = null;
    if (Math.abs(x) > 50 && Math.abs(x) > Math.abs(y)) show(index + (x < 0 ? 1 : -1), true);
  }, { passive: true });
  frame.addEventListener('touchcancel', () => { touchStart = null; });
  gallery.addEventListener('pointerenter', event => {
    if (event.pointerType === 'mouse') hovering = true;
    schedule();
  });
  gallery.addEventListener('pointerleave', () => { hovering = false; schedule(); });
  gallery.addEventListener('focusin', () => { focused = true; schedule(); });
  gallery.addEventListener('focusout', event => {
    focused = gallery.contains(event.relatedTarget);
    schedule();
  });
  document.addEventListener('visibilitychange', schedule);
  reducedMotion.addEventListener('change', schedule);
  new IntersectionObserver(([entry]) => {
    inView = entry.isIntersecting;
    schedule();
  }, { threshold: 0.25 }).observe(frame);
}
