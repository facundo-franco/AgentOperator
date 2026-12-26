(() => {
  const bar = document.querySelector('.progress');
  const links = [...document.querySelectorAll('.sections .nav a')];
  const sections = links.map((a) => document.querySelector(a.getAttribute('href')));
  const strip = document.querySelector('.sections .shell');
  let ticking = false, current = -1;
  const update = () => {
    const h = document.documentElement;
    const max = h.scrollHeight - h.clientHeight;
    if (bar) bar.style.transform = `scaleX(${max > 0 ? h.scrollTop / max : 0})`;
    const y = h.scrollTop + innerHeight * 0.35;
    let active = -1;
    sections.forEach((s, i) => { if (s && s.offsetTop <= y) active = i; });
    links.forEach((a, i) => a.setAttribute('aria-current', i === active ? 'true' : 'false'));
    if (active !== current) {
      current = active;
      if (strip.scrollWidth > strip.clientWidth) strip.scrollTo({ left: active < 0 ? 0 : links[active].offsetLeft - 20 });
    }
    ticking = false;
  };
  addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(update); } }, { passive: true });
  requestAnimationFrame(update);
})();
