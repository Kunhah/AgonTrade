# Domain Setup Checklist (do these when the production domain is bought)

Living checklist of everything to wire up when we move off `epochalquant.cloud` onto the
real production domain. Ordered roughly by impact. Check items off as they're done.

> Current state for context: single origin behind Traefik, **no CDN**, TLS + HSTS already
> sent by the app, assets already `Cache-Control: immutable`. Email goes through a
> fallback chain (Resend → Brevo → Mailjet → SMTP2GO → SMTP). Payments via Stripe / Paddle
> / Asaas / MercadoPago / NOWPayments. Auth includes Google OAuth + SAML SSO + Turnstile.

---

## 0. CDN / edge cache — **highest impact, this is why pages feel slow**

Measured against the live origin: the 1.9 MB WASM bundle takes **~10 s to transfer**
(~190 KB/s sustained, same on repeat hits) and every connection pays **~1.5–2.3 s** of
TCP+TLS setup before the first byte. Backend responses themselves are fast. There is **no
CDN** — every visitor worldwide pulls from the single origin. That ~10 s transfer is what
trips the "Still loading…" watchdog (fires at 8 s).

- [ ] **Put a CDN in front of the domain (Cloudflare free tier is enough to start).**
  - [ ] Proxy the domain (orange-cloud) so static assets are edge-cached near users.
  - [ ] Our assets are already `Cache-Control: public, max-age=31536000, immutable` — ideal
        for edge caching. Confirm the CDN honors it and caches `*.wasm`, `*.js`, `*.css`,
        fonts.
  - [ ] Ensure the edge serves/forwards **Brotli** (and keeps `Content-Type: application/wasm`
        so `WebAssembly.instantiateStreaming` keeps working — don't let the edge strip it).
  - [ ] Enable **HTTP/3 (QUIC)** at the edge — cuts handshake latency.
  - [ ] Don't cache HTML/auth/API paths (`/api/*`, `/en-us/`, etc. set short/no cache) —
        cache rule should target hashed static assets only. The `?v=<wasm-hash>` query already
        cache-busts safely, so edge caching can be aggressive on those.
  - [ ] Verify `vary: origin` + the `crossorigin` WASM preload don't cause a double-download
        through the edge (check DevTools Network: the WASM should appear **once**).
- [ ] Consider an origin/region closer to primary users (LatAm launch: CL/PE/CO/BR) or let the
      CDN absorb the distance.
- [ ] After CDN is live, re-measure: WASM "Content Download" in DevTools should drop from ~10 s
      to sub-second on an edge hit.

---

## 1. DNS records

- [ ] `A` / `AAAA` for apex (`@`) → origin or CDN.
- [ ] `CNAME` `www` → apex (decide canonical: apex vs `www`, then 301 the other).
- [ ] `CAA` record restricting which CAs may issue certs (e.g. Let's Encrypt / the CDN's CA).
- [ ] `MX` records for the email provider.
- [ ] **DNSSEC** enabled at the registrar.
- [ ] TXT verification records (Google Search Console, Stripe, payment providers, etc.).
- [ ] Plan subdomains up front: `app.`, `api.`, `www.`, `mail.`/`send.`, `status.`,
      `assets.`/`cdn.`, `docs.`.

---

## 2. Email deliverability (do this early — reputation takes time to warm)

The app sends transactional email (signup, password reset, order/subscription events). Without
proper auth, these land in spam.

- [ ] **SPF** TXT record covering every sender in the fallback chain (Resend, Brevo, Mailjet,
      SMTP2GO, and any SMTP).
- [ ] **DKIM** keys published for each provider that signs.
- [ ] **DMARC** record (`p=none` → monitor via the `rua` reports → tighten to `quarantine`/`reject`).
- [ ] Use a **dedicated sending subdomain** (e.g. `send.<domain>`) so sending reputation can't
      hurt the apex.
- [ ] (Optional) **BIMI** for the brand logo in inboxes (needs DMARC at enforcement + VMC).
- [ ] Wire up the **SES SNS bounce/complaint webhook** (noted as pending in `email_service.rs`)
      and the suppression list.
- [ ] Confirm reset-password / verification links use the new `EPOCHALQUANT_SITE_URL` (see §4).

---

## 3. TLS / security

- [ ] TLS cert for apex + `www` + any subdomains (Traefik/Let's Encrypt or CDN-managed).
- [ ] Already sending `Strict-Transport-Security: max-age=31536000; includeSubDomains` — once
      stable, add `preload` and submit to <https://hstspreload.org>.
- [ ] Re-confirm the **CSP** (`default-src 'self'` + the third-party allowlist for GTM,
      Turnstile, Binance/exchange WS, analytics) still matches the new host. Internal refs are
      `'self'` so they follow the domain automatically; double-check `connect-src` / `frame-src`
      for any absolute URLs.
- [ ] WAF + edge rate limiting / DDoS protection (CDN).

---

## 4. App config / env vars that hardcode the domain

These must be updated to the new domain or the app breaks (CORS, canonical URLs, redirects):

- [ ] `EPOCHALQUANT_SITE_URL` — drives SSG canonical / OG / hreflang URLs, sitemap, robots,
      and email links. **Rebuild + redeploy** after changing (SSG bakes it into every page).
- [ ] `APP_BASE_URL`.
- [ ] `ALLOWED_ORIGINS` — CORS **and** the `/ws` WebSocket origin gate. Must include the new
      domain (and `www`) or live data / WS closes 1006.
- [ ] `EQ_TURNSTILE_SITE_KEY` — add the new domain in the Cloudflare Turnstile dashboard
      (keys are domain-scoped).
- [ ] Regenerate `sitemap.xml` + `robots.txt` (SSG does this from `EPOCHALQUANT_SITE_URL`).
- [ ] OG/Twitter absolute image URLs (baked by SSG from site URL).

---

## 5. Third-party integrations to repoint

- [ ] **Google OAuth** redirect URIs → new domain (Google Cloud console).
- [ ] **SAML SSO** SP entityID + ACS (assertion consumer) URL → new domain (and update IdP).
- [ ] **Payment webhooks** — update endpoint URL + allowed domains for **Stripe, Paddle,
      Asaas, MercadoPago, NOWPayments**. Re-verify webhook signing secrets.
- [ ] **Stripe/Paddle** checkout success/cancel return URLs + allowed domains.
- [ ] Marketing/QR redirect links (`/l/{code}`, `/r/{code}`, QR codes) — newly generated ones
      will use the new domain; decide whether to keep the old domain alive for already-printed/shared codes.
- [ ] Analytics (GTM container `GTM-NJ6DC968`) — add the new domain; update GA property if host-filtered.

---

## 6. SEO / domain migration (moving off `epochalquant.cloud`)

- [ ] Decide whether the old domain is retired or kept. If retired:
  - [ ] **301 redirect** every old URL → the new equivalent (preserve path + language prefix).
  - [ ] Keep the old domain + redirect live for a while so existing links/QR codes don't 404.
- [ ] Add the new domain as a property in **Google Search Console**; submit the new sitemap.
- [ ] Update canonical / hreflang / OG to the new domain (handled by `EPOCHALQUANT_SITE_URL`
      rebuild, but verify).
- [ ] Update any external listings, social profiles, app-store/desktop download links, docs.

---

## 7. Operational / nice-to-have

- [ ] Uptime monitoring + public **status page** (`status.<domain>`).
- [ ] Error/perf monitoring; alert if hydration watchdog (8 s) trips for real users.
- [ ] Decide on a `cdn.`/`assets.` subdomain to serve static bundles separately from the app
      (lets the CDN cache them independently and keeps cookies off asset requests).
- [ ] Registrar: enable auto-renew + domain lock; set the WHOIS privacy.
- [ ] Keep the immutable-asset `?v=<hash>` cache-busting (already in place) so CDN purges
      aren't needed on deploy — new hash = new URL.

---

## Related app-side work already done / tracked (not domain config, but compounds with the CDN)

- WASM build now compiles with `panic=abort` (smaller bundle) + `wasm-opt --converge`.
- Dead `ammonia`/`html5ever` dependency removed from the frontend.
- These shrink the bytes that travel over the (soon-to-be-CDN'd) pipe. **Not yet deployed** —
  ship via `scripts/publish_images.sh` → Dokploy.
- Possible follow-up: pre-render the remaining public routes in the SSG (`pricing` and a few
  others currently fall back to a blank shell until WASM hydrates).
