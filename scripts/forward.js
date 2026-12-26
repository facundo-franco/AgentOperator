/* The thesis lived at this address until December 2026. Links to its sections (/#method, /#origins) go to /thesis. */
(() => {
  const id = location.hash.slice(1);
  if (/^(thesis|definition|agent-operator|role|method|evidence|origins|origin-[\d-]+(judgment)?|datacamp-webinar|author|references|content|h-(thesis|definition|role|method|evidence|origins|author|references))$/.test(id)) location.replace('/thesis#' + id);
})();
