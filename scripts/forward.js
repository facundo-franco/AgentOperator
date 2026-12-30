/* The thesis lived at this address until December 2026. Links to its sections (/#method, /#origins) go to /thesis.
   Until 30 December 2026 the homepage also held sections that are now pages of their own. */
(() => {
  const id = location.hash.slice(1);
  const moved = { research: '/research', methodology: '/methodology', about: '/about', contact: '/about#contact', 'case-studies': '/practice#scouthalo' };
  if (Object.hasOwn(moved, id)) return location.replace(moved[id]);
  if (/^(thesis|definition|agent-operator|role|method|evidence|origins|origin-[\d-]+(judgment)?|datacamp-webinar|author|references|content|h-(thesis|definition|role|method|evidence|origins|author|references))$/.test(id)) location.replace('/thesis#' + id);
})();
