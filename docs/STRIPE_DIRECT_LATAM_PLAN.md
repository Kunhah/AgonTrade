# Option B — Stripe-direct LatAm compliance (MoR-decline contingency)

Fallback if **both** dLocal and EBANX decline the business (a realistic risk for
a crypto-trading-bot SaaS). Here we **stay the merchant of record on Stripe** and
take on per-country compliance ourselves: register as a non-resident digital
provider where required, collect VAT, issue local e-invoices where required, and
remit. This is a **legal + accounting + engineering program**, not a code task —
but it is doable, and the countries are not equally hard.

> Primary plan remains the MoR route (`LATAM_MOR_PLAN.md`). Use this only if
> acceptance falls through, or as a per-country fallback for markets a MoR won't
> cover.

## The countries are not equal — triage

| Country | Stripe Tax calc? | Registration | Local invoice required? | Net difficulty |
|---|---|---|---|---|
| **Chile (CLP)** | ✅ yes | VAT reg, **no fiscal rep**, no threshold | ❌ registered foreign providers need not issue VAT invoices | 🟢 easiest |
| **Peru (PEN)** | ✅ yes | Moving to **withholding by card acquirer** — non-resident may not need to register | Generally no (withholding model) | 🟢 easy |
| **Colombia (COP)** | ✅ yes | Register **or** opt into **withholding via the card channel** | Generally no under withholding | 🟢 easy |
| **Mexico (MXN)** | ✅ yes | Register for IVA + **appoint a Mexican legal rep + local domicile** | ✅ **CFDI 4.0** + real-time SAT access (2026 reform) | 🟠 hard |
| **Argentina (ARS)** | ❌ no | Murky — card-withholding regime removed Sep 2024; platform-responsibility rules evolving | E-invoicing for VAT-registered; non-resident treatment unclear | 🟠 hard / uncertain |
| **Brazil (BRL)** | ❌ no | **CNPJ registration by 1 Aug 2026** (CBS/IBS), ~26.5% | ✅ likely **NFS-e** e-invoicing | 🔴 hardest |

Sources: Stripe Tax LatAm coverage; Chile/Peru/Colombia withholding & invoice
rules; Mexico non-resident IVA + CFDI; Brazil CBS/IBS non-resident reform.

**Implication:** ~3 of 6 markets (CL, PE, CO) can be made compliant with little
more than a registration (or card-withholding) + Stripe Tax already calculating.
The cost is concentrated in **MX (local rep + CFDI)** and **BR (CNPJ + NFS-e)**.

## Phased plan

### Phase 0 — legal/accounting (you + counsel, parallel to engineering)
- Engage a LatAm tax counsel/accountant to: confirm per-country non-resident
  obligations for a software subscription, handle registrations, and own filing.
- **Mexico:** appoint the required legal representative + local domicile (this
  is the gating dependency for MX — start early).
- **Brazil:** decide before **1 Aug 2026** — register a CNPJ for CBS/IBS, *or*
  serve Brazil via a local rail/MoR even under Option B (Brazil is the strongest
  candidate to outsource regardless; see "Brazil escape hatch" below).
- Confirm CL/PE/CO: register vs rely on card-channel withholding.

### Phase 1 — engineering: collect the right tax on Stripe ✅ DONE (code)
1. **Manual tax rates for BR & AR** (Stripe Tax can't calculate these) —
   **implemented** in `stripe_payment.rs`:
   - `manual_tax_rate_ids(region)` reads `STRIPE_TAX_RATE_BR` /
     `STRIPE_TAX_RATE_AR` (must be a `txr_…` ID).
   - When set, the main subscription checkout turns **automatic_tax off** for
     that region (Stripe rejects mixing it with manual rates), applies the rate
     to the line item, and sets `subscription_data.default_tax_rates` so
     **renewal invoices** keep the rate.
   - When unset, the region falls back to automatic Stripe Tax (no-op today).
   - **To activate:** in Stripe, create a `TaxRate` per country as
     **exclusive** (`inclusive=false`) with the correct % (BR ~CBS+IBS phase
     rate; AR 21% IVA or as advised), then set the env vars. Until then, nothing
     changes. Registration/filing/e-invoicing remain Phases 0/2/3.
2. **Keep Stripe Tax automatic** for MX/CO/CL/PE (already wired via
   `apply_stripe_tax`) once those registrations are added in the Dashboard.
3. **Threshold monitoring** on for the rest of the world.

### Phase 2 — engineering: issue local e-invoices where required
Only **MX (CFDI)** and **BR (NFS-e)** require us to *issue* a local invoice.
- Integrate an **API-first LatAm e-invoicing provider** — recommend **Fonoa**
  (API-first, built for SaaS/marketplaces, strong BR NFS-e + MX CFDI coverage);
  **Quaderno** is a lighter alternative; or country PACs (MX: Facturama; BR:
  NFE.io / eNotas / PlugNotas).
- Wiring: on the Stripe `checkout.session.completed` / `invoice.paid` webhook,
  for BR/MX customers call the provider's API to issue the CFDI/NFS-e, store the
  returned invoice id + PDF URL on our order record, and email it to the
  customer. New module `latam_einvoice.rs` behind a trait so the provider is
  swappable; reuse the existing webhook idempotency claim so we don't double-
  issue on Stripe retries.
- CL/CO/PE: no issuance step (registered-provider/withholding) — Stripe's own
  invoice suffices.

### Phase 3 — filing & remittance (you/counsel, ongoing)
- File and remit per each country's calendar. Export Stripe Tax reports + the
  e-invoice provider's records for the accountant.
- Retain records 5–10y per local rules.

## Brazil escape hatch (recommended even under Option B)
Brazil is the hardest (CNPJ, ~26.5%, NFS-e, Aug-2026 deadline). If a full MoR
deal fails but a **Brazil-only** local-rail/MoR or e-invoicing partner is
available (your existing **Asaas** integration is a Brazil rail; pair it with a
Brazilian invoicing partner, or use a BR-capable MoR just for that market), do
Brazil that way and keep Stripe-direct for the Spanish-LatAm countries. Mixing
is fine — routing is already region-aware in design (`CheckoutContext.region`).

## Engineering effort summary
- **Small:** BR/AR manual Stripe tax rates (Phase 1).
- **Medium:** e-invoicing integration for MX + BR via Fonoa (Phase 2) — the bulk
  of the code.
- **Out of code, on the critical path:** MX legal rep, BR CNPJ, per-country
  registrations and filing (Phase 0/3). These gate go-live more than the code
  does.

## Bottom line
Option B is viable and lets us keep Stripe. The fast win is **CL/PE/CO**
(register-or-withhold + Stripe Tax, ~no code). **MX and BR carry the real cost**
(legal rep / CNPJ + e-invoicing); Brazil is the best candidate to outsource to a
local partner even here. Engineering is bounded (manual tax rates + a Fonoa-style
e-invoicing module); the schedule is driven by registrations, not code.

---
### Sources
- [Stripe Tax supported countries](https://docs.stripe.com/tax/supported-countries) · [LatAm collect tax](https://docs.stripe.com/tax/supported-countries/latin-america-and-caribbean/collect-tax)
- [Mexico non-resident digital VAT + CFDI (KPMG)](https://kpmg.com/us/en/taxnewsflash/news/2026/02/mexico-registered-foreign-digital-service-providers.html) · [Mexico 2026 e-invoicing](https://www.fiscal-requirements.com/news/4536)
- [Brazil CBS/IBS non-resident digital (vatcalc)](https://www.vatcalc.com/brazil/brazil-vat-non-resident-digital-services-providers-marketplaces-2026/) · [Brazil reform (VATupdate)](https://www.vatupdate.com/2025/12/02/brazils-tax-reform-new-cbs-ibs-rules-for-non-resident-digital-suppliers-from-2026/)
- [Chile B2C non-resident VAT (vatcalc)](https://www.vatcalc.com/chile/chile-vat-digital-services-b2c-non-residents-update/) · [Peru withholding VAT (vatcalc)](https://www.vatcalc.com/peru/peru-vat-non-resident-digital-services/) · [Peru withholding agents (KPMG)](https://kpmg.com/us/en/taxnewsflash/news/2024/09/tnf-peru-guidance-on-registration-of-nonresident-withholding-agents-of-vat-on-cross-border-provision-of-digital-services.html)
- [Argentina VAT digital (Quaderno)](https://quaderno.io/guides/argentina-vat-guide/)
- [Fonoa e-invoicing platform](https://www.fonoa.com/platform/e-invoicing) · [Quaderno for SaaS](https://quaderno.io/solutions/saas/)
