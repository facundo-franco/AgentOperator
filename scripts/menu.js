/* Small screens: the main navigation opens from a button. Without this script the links stay in view. */
(() => {
  document.documentElement.classList.add('js');
  addEventListener('DOMContentLoaded', () => {
    // An article's contents stand open beside the text on wide screens and fold away on small ones.
    const contents = document.querySelector('.contents details'), wide = matchMedia('(min-width: 861px)');
    if (contents) { contents.open = wide.matches; wide.addEventListener('change', () => { contents.open = wide.matches; }); }
    // The current subject stays in view when the row of subjects scrolls.
    const row = document.querySelector('.subject-bar ul'), here = row && row.querySelector('[aria-current]');
    if (here) row.scrollLeft = here.offsetLeft - 20;
    const button = document.querySelector('.menu');
    const nav = document.getElementById('menu');
    if (!button || !nav) return;
    const set = (open) => {
      button.setAttribute('aria-expanded', String(open));
      button.textContent = open ? 'Close' : 'Menu';
      nav.classList.toggle('open', open);
    };
    button.addEventListener('click', () => set(button.getAttribute('aria-expanded') !== 'true'));
    nav.addEventListener('click', (e) => { if (e.target.closest('a')) set(false); });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && nav.classList.contains('open')) { set(false); button.focus(); }
    });
    document.addEventListener('click', (e) => { if (!e.target.closest('.masthead')) set(false); });
    matchMedia('(min-width: 721px)').addEventListener('change', () => set(false));
  });
})();
