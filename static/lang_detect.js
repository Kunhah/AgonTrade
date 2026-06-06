// Pre-paint language redirect for the root fallback document.
//
// Externalized from an inline <head> <script> so the CSP can keep
// `script-src 'self'` (no 'unsafe-inline'). Behaviour is unchanged: only the
// bare "/" (or "/index.html") path is rewritten to the visitor's preferred
// locale via history.replaceState, before the WASM router reads the URL. Any
// deeper un-prefixed path is handled server-side (see backend/lang_redirect.rs)
// and by bootstrap_pre.js, so this no-ops there.
(function () {
  var pathname = (window.location && window.location.pathname) || '/';
  if (pathname !== '/' && pathname !== '/index.html') return;
  var langs = [];
  try { if (Array.isArray(navigator.languages)) langs = langs.concat(navigator.languages); } catch (e) {}
  try { if (navigator.language) langs.push(navigator.language); } catch (e) {}
  var target = '/en-us/';
  for (var i = 0; i < langs.length; i++) {
    var l = String(langs[i] || '').toLowerCase();
    if (l === 'pt-br' || l === 'pt' || l === 'pt_pt') { target = '/pt-br/'; break; }
    if (l === 'es' || l === 'es-es' || l === 'es_mx') { target = '/es/'; break; }
    if (l === 'en-us' || l === 'en' || l === 'en_gb' || l === 'en-au') { target = '/en-us/'; break; }
  }
  if (target !== pathname) {
    var next = target + (window.location.search || '') + (window.location.hash || '');
    try { window.history.replaceState(window.history.state, '', next); } catch (e) { window.location.replace(next); }
  }
})();
