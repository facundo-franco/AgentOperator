/* Small screens: the main navigation opens from a button. Without this script the links stay in view. */
(() => {
  document.documentElement.classList.add('js');
  addEventListener('DOMContentLoaded', () => {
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
