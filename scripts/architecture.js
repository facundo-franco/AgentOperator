/* Enlarges the operating architecture. Without this script the link opens the drawing itself. */
(() => {
  const link = document.querySelector('[data-enlarge]');
  const dialog = document.querySelector('.viewer');
  if (!link || !dialog || !dialog.showModal) return;
  const stage = dialog.querySelector('.stage');
  const img = stage.querySelector('img');
  const level = dialog.querySelector('[data-level]');
  const RATIO = 2600 / 2400;
  let width = 0, fit = 0;
  const measure = () => { fit = Math.min(stage.clientWidth, stage.clientHeight / RATIO); };
  const zoom = (next, x = stage.clientWidth / 2, y = stage.clientHeight / 2) => {
    next = Math.max(fit, Math.min(6000, next));
    const box = img.getBoundingClientRect(), frame = stage.getBoundingClientRect();
    const fx = (x + frame.left - box.left) / box.width, fy = (y + frame.top - box.top) / box.height;
    width = next;
    img.style.width = `${width}px`;
    const now = img.getBoundingClientRect();
    stage.scrollLeft += now.left + fx * now.width - (x + frame.left);
    stage.scrollTop += now.top + fy * now.height - (y + frame.top);
    level.textContent = `${Math.round(width / 24)}%`;
  };
  link.addEventListener('click', (e) => {
    if (e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault();
    if (!img.src) img.src = img.dataset.src;
    dialog.showModal();
    measure();
    /* Open where the lettering reads easily, at the operator. */
    zoom(Math.max(fit, Math.min(1900, Math.max(1300, stage.clientWidth))));
    stage.scrollLeft = (stage.scrollWidth - stage.clientWidth) / 2;
    stage.scrollTop = 0;
    stage.focus();
  });
  dialog.addEventListener('click', (e) => {
    const act = e.target.closest('[data-act]');
    if (!act) return;
    const a = act.dataset.act;
    if (a === 'close') dialog.close();
    if (a === 'in') zoom(width * 1.4);
    if (a === 'out') zoom(width / 1.4);
    if (a === 'fit') zoom(fit);
  });
  dialog.addEventListener('close', () => link.focus());
  dialog.addEventListener('keydown', (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.key === '+' || e.key === '=') zoom(width * 1.4);
    else if (e.key === '-') zoom(width / 1.4);
    else if (e.key === '0') zoom(fit);
  });
  stage.addEventListener('wheel', (e) => {
    if (!e.ctrlKey && !e.metaKey) return;
    e.preventDefault();
    const r = stage.getBoundingClientRect();
    zoom(width * Math.exp(-e.deltaY * 0.004), e.clientX - r.left, e.clientY - r.top);
  }, { passive: false });
  stage.addEventListener('dblclick', (e) => {
    const r = stage.getBoundingClientRect();
    zoom(width * 1.6, e.clientX - r.left, e.clientY - r.top);
  });
  /* A mouse drags; touch already scrolls. */
  let from = null;
  stage.addEventListener('pointerdown', (e) => {
    if (e.pointerType !== 'mouse' || e.button) return;
    from = [e.clientX, e.clientY, stage.scrollLeft, stage.scrollTop];
    stage.setPointerCapture(e.pointerId);
    stage.classList.add('held');
  });
  stage.addEventListener('pointermove', (e) => {
    if (!from) return;
    stage.scrollLeft = from[2] - (e.clientX - from[0]);
    stage.scrollTop = from[3] - (e.clientY - from[1]);
  });
  const release = () => { from = null; stage.classList.remove('held'); };
  stage.addEventListener('pointerup', release);
  stage.addEventListener('pointercancel', release);
  addEventListener('resize', () => { if (dialog.open) { measure(); zoom(width); } });
})();
