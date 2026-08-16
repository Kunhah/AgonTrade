// Google Tag Manager bootstrap.
//
// This used to be an inline <script> in the page <head>, but our Content
// Security Policy keeps `script-src 'self'` (no 'unsafe-inline') so the inline
// snippet was blocked. Serving the exact same loader from a same-origin file
// keeps GTM working without weakening the policy. The only external host GTM
// needs is www.googletagmanager.com, which is allow-listed in the CSP
// (script-src for gtm.js, connect-src for its config fetches).
(function (w, d, s, l, i) {
  w[l] = w[l] || [];
  w[l].push({ 'gtm.start': new Date().getTime(), event: 'gtm.js' });
  var f = d.getElementsByTagName(s)[0],
    j = d.createElement(s),
    dl = l != 'dataLayer' ? '&l=' + l : '';
  j.async = true;
  j.src = 'https://www.googletagmanager.com/gtm.js?id=' + i + dl;
  f.parentNode.insertBefore(j, f);
})(window, document, 'script', 'dataLayer', 'GTM-NJ6DC968');
