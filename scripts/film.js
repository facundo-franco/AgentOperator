/* A film is a link to YouTube until it is pressed. Only then is the player loaded, in the same frame. */
document.addEventListener('click', (e) => {
  const link = e.target.closest('[data-film]');
  if (!link || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
  e.preventDefault();
  const player = document.createElement('iframe');
  player.src = `https://www.youtube-nocookie.com/embed/${link.dataset.film}?autoplay=1&playsinline=1&rel=0`;
  player.title = link.dataset.title;
  player.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
  player.className = 'frame';
  link.replaceWith(player);
  player.focus();
});
