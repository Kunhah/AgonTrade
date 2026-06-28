# Merchant-of-Record Architecture — LatAm + Always-On Fallback

**Status:** spec / consolidation. Ties together the two existing plans
(`STRIPE_DIRECT_LATAM_PLAN.md` = self-MoR Option B; the MoR-provider route in
`MOR_APPLICATION_BLURB.md`) and adds the missing pieces the user asked for:

1. **A fallback rail that will *for sure* accept us** (no underwriter can drop it).
2. **The whole structure of being a merchant of record for LatAm** — both the
   legal/accounting program and the code that issues the local tax documents.

> Per-country tax/e-invoice specifics in §6 are **preliminary** and will be
> reconciled against the in-flight deep-research report (2026 Receita/SAT/ARCA/
> DIAN/SII/SUNAT rules + Brazil CBS/IBS). Architecture (§1–§5, §7) is stable.

> **LAUNCH SCOPE (decided 2026-06-20):** go compliant in **Chile, Peru, Colombia**
> (§9 — registration + Stripe Tax, no code) **+ Brazil** (§10 — own CNPJ →
> domestic Asaas rail + one NFS-e module). **Mexico and Argentina are explicitly
> deferred** (route to a MoR/local rail or run deferred-with-records until ready).
> Crypto/card rail = **NOWPayments**; **Stripe** for rest-of-world; self-custodial
> on-chain remains the uncensorable floor (§2).

---

## 0. What "merchant of record" actually obligates

When we sell on Stripe (or any pure gateway), **we are the merchant of record**:
the legal seller. That carries six duties per jurisdiction:

1. **Tax determination** — correct VAT/IVA rate per country + product type.
2. **Tax collection** — charge it, tax-*exclusive* (inclusive bug already fixed —
   see `project_stripe_tax_compliance`).
3. **Compliant invoice issuance** — nota fiscal (BR), CFDI (MX), factura
   electrónica (AR/CO/CL/PE). **← the only thing not yet built.**
4. **Registration + filing + remittance** per jurisdiction.
5. **FX + local payment methods** — PIX, boleto, OXXO, SPEI (Asaas/MercadoPago
   already built).
6. **Records retention** (5–10y; we have the append-only audit log —
   `project_compliance_audit_log`).

A true MoR *provider* (dLocal, Paddle, FastSpring) absorbs all six under **their**
legal entity. Self-MoR on Stripe means we own all six. This doc keeps **both**
paths live and routes per country.

---

## 1. The strategy: three rails, routed per market

```
Rail A  MoR PROVIDER       dLocal / FastSpring / Paddle  → they are seller of
        (preferred where     record; they issue local tax docs; we do nothing
         accepted)           per-country. Gated on underwriting acceptance.

Rail B  SELF-MoR ON STRIPE  We are seller of record; we register/collect/remit
        (fallback for         and ISSUE local e-invoices via §4 code. Used where
         markets a MoR        no MoR will cover us, or per-country (e.g. Brazil
         won't cover)         escape hatch).

Rail C  CRYPTO FLOOR        Self-custodial on-chain settlement to our own wallet.
        (the "for sure"       No third party can deboard us. Always available,
         rail, all markets)   every market, as the last-resort checkout.
```

**Routing is already region-aware** — `CheckoutContext.region: PricingRegion`
(`billing_provider.rs:79`) + the `PaymentGateway` trait select the rail. Adding
"Rail A for CL/PE/CO, Rail B for BR/MX, Rail C everywhere as fallback" is a
routing-policy change, not new plumbing.

---

## 2. Requirement 1 — the fallback that *for sure* accepts us

**No card processor "for sure" accepts a crypto-trading-bot business.** High-risk
acquirers underwrite, approve, then deboard mid-revenue — worse than a clean no.
The only censorship-resistant rail is **crypto we self-custody**, and we already
have it.

### What exists (`crypto_payment.rs`)
- `CryptoPaymentService` + `PaymentIntent` — per-invoice chain/token/recipient/
  amount/expiry/confirmations state machine.
- **Self-custodial verification:** scans chain RPC for ERC20 `Transfer` events
  (topic `0xddf252ad…`) to **our own recipient address**. No hosted processor in
  the path → **nobody can drop us.** This is the BTCPay-equivalent.
- Tier provisioning on confirm; `tier_expires_at` expiry via the shared
  subscription-expiry sweep (`subscription_expiry.rs`).
- Routes: `POST /api/payment/create-crypto`, `/crypto/submit`,
  `GET /crypto/status/{invoice_id}`.

### Hardening checklist to make it the true floor (the actual work)
- [ ] **Native-coin (non-ERC20) coverage** — today verification keys on ERC20
      `Transfer` logs. Add native BTC/ETH/L2 native-asset settlement so the floor
      isn't token-only. (BTC ideally via a self-hosted watch-only xpub or BTCPay
      sidecar; keep settlement self-custodial.)
- [ ] **`strict_balance_check` decision** — ships `false`
      (`project_crypto_payment_strict_balance`). Decide + document before any
      real chain is enabled; under-payment tolerance is `amount_tolerance_bps`.
- [ ] **Stablecoin UX** — USDC/USDT on a low-fee chain (Base/Polygon/Arbitrum) as
      the default LatAm-friendly option (avoids local-rail dependence entirely).
- [ ] **Optional hosted processor (NOWPayments) as a *convenience* layer only** —
      never the floor; it has a ToS and can drop us. Self-custodial path stays
      primary.
- [ ] **Surface it in checkout as an always-present option**, not a hidden path,
      so a Stripe freeze degrades gracefully to crypto with zero redeploy.

**Bottom line:** the unkillable fallback is built and self-custodial. Treat the
checklist as the hardening backlog, not a green-field build.

---

## 3. Requirement 2 — the MoR structure for LatAm (the program)

Two halves: a **legal/accounting program** (out of code, on the critical path)
and a **code layer** (§4). Difficulty is concentrated in **BR and MX**; **CL/PE/CO**
are nearly free.

### The wall (state it plainly)
Compliant **customer-facing e-invoicing** in **Brazil (NFS-e)** and **Mexico
(CFDI 4.0)** effectively needs **local presence**: Brazil a **CNPJ**; Mexico a
**registered foreign provider + Mexican legal rep + local domicile**, issuing
CFDI through a certified **PAC**. Tax *collection* can be done remotely in most
markets; tax-*document issuance* in BR/MX is the part that needs an entity or a
partner-of-record. This is exactly why MoR providers exist — and why **Brazil is
the best market to outsource even under self-MoR** (the "escape hatch").

### Legal/accounting tasks (Phase 0, parallel to engineering)
- Engage LatAm tax counsel to confirm per-country non-resident obligations for a
  software subscription, perform registrations, and own filing.
- **Mexico:** appoint legal rep + local domicile — the gating dependency; start
  first.
- **Brazil:** decide before the CBS/IBS non-resident deadline — register a CNPJ
  *or* serve BR via a local rail/MoR (Asaas + a BR invoicing partner, or a
  BR-capable MoR just for that market).
- **CL/PE/CO:** register as a non-resident digital provider **or** rely on the
  card-channel withholding/perception regime (confirm per country in §6).

---

## 4. The code layer — e-invoicing module (the only real build)

Everything else (checkout, tax calc, webhooks, idempotency, tier grants) exists.
The missing piece is **issuing the local invoice** after a successful BR/MX
payment on a self-MoR rail.

### New module: `latam_einvoice.rs` (Frontend backend)
```rust
/// Provider-agnostic LatAm e-invoice issuance. One trait, swappable backend
/// (Fonoa | Quaderno | country PAC: Facturama/NFE.io/eNotas/PlugNotas).
#[async_trait]
trait EInvoiceProvider {
    async fn issue(&self, req: EInvoiceRequest) -> Result<EInvoice, EInvoiceError>;
    fn covers(&self, region: PricingRegion) -> bool; // BR -> NFS-e, MX -> CFDI
}

struct EInvoiceRequest {
    order_id: String,          // reuse "email|tier|period" reconciliation key
    region: PricingRegion,
    customer: CustomerTaxInfo, // name, tax id (CPF/CNPJ, RFC), address, email
    amount_minor: i64,         // pre-tax base (commission-basis stays pre-tax)
    tax_minor: i64,
    currency: String,
    description: String,       // software-positioned line (see POSITIONING.md)
}

struct EInvoice { id: String, number: String, pdf_url: String, xml_url: Option<String> }
```

### Wiring (no new webhook infra — reuse what exists)
- Hook the **existing** `apply_billing_event()` engine
  (`billing_provider.rs:341`) on `SubscriptionActivated` / recurring, **for self-
  MoR rails only** (skip when the rail is a MoR provider — they invoice).
- For `region ∈ {BrazilBrl, MexicoMxn}` on Stripe → call
  `EInvoiceProvider::issue`, store `EInvoice.{id,number,pdf_url}` on the order,
  email the PDF to the customer.
- **Idempotency:** reuse `try_claim_webhook_event()` /
  `release_webhook_event()` (`business_metrics.rs`) so Stripe retries don't
  double-issue. Store the invoice id keyed by the webhook event id.
- **CL/PE/CO/AR:** **no issuance step** under registered-provider/withholding —
  Stripe's own receipt suffices; only tax *collection* + filing apply.

### Data model additions
- `order_einvoices(order_id, region, provider, invoice_id, number, pdf_url,
  xml_url, issued_at)` — one row per issued doc; unique on `(order_id)`.
- Extend `CustomerTaxInfo` capture at checkout: tax ID field (CPF/CNPJ, RFC)
  shown only for BR/MX self-MoR; required by the PAC/NFS-e API.

### Tax determination (already mostly wired)
- **CL/MX/CO/PE:** `apply_stripe_tax(automatic=true)` once registrations exist.
- **BR/AR:** Stripe Tax can't calculate → `manual_tax_rate_ids(region)` reads
  `STRIPE_TAX_RATE_BR` / `STRIPE_TAX_RATE_AR` (`txr_…` IDs), turns automatic_tax
  off for that region, applies the rate to the line item, and sets
  `subscription_data.default_tax_rates` so renewals keep it. **Activate** by
  creating exclusive `TaxRate`s in Stripe + setting the env vars.

### Provider recommendation
- **Fonoa** — API-first, built for SaaS/marketplaces, strong **BR NFS-e + MX
  CFDI** coverage. Primary.
- **Quaderno** — lighter, good tax determination + invoicing; weaker on BR
  nota fiscal. Secondary / non-BR.
- **Country PACs** — Facturama (MX CFDI), NFE.io / eNotas / PlugNotas (BR NFS-e)
  if we want direct integration. The trait keeps all of these swappable.

---

## 5. The end-to-end routing decision tree

```
Checkout(region):
  if MoR_provider_accepts(region) and provider_enabled:      → Rail A (provider invoices)
  elif region in {CL, PE, CO}:                               → Rail B (Stripe + tax calc, no issuance)
  elif region in {BR, MX}:
       if BR_escape_hatch(region==BR):                       → Rail A/local partner for BR
       else:                                                 → Rail B + latam_einvoice.issue()
  elif region == AR:                                         → Rail B + manual tax rate (issuance TBD §6)
  else (RoW):                                                → Stripe automatic tax
  ALWAYS offer:                                              → Rail C (crypto floor) as fallback
```

---

## 6. Per-country matrix — PRELIMINARY (reconcile with deep-research)

From `STRIPE_DIRECT_LATAM_PLAN.md`; **flagged for verification** by the in-flight
report. Do not act on BR/MX/AR specifics until reconciled.

| Country | Stripe Tax calc | Non-resident registration | Local invoice we must issue | Difficulty |
|---|---|---|---|---|
| **Chile** | ✅ | VAT reg, no fiscal rep, no threshold | ❌ (registered providers exempt) | 🟢 easiest |
| **Peru** | ✅ | Withholding by card acquirer (may not need to register) | ❌ (withholding) | 🟢 easy |
| **Colombia** | ✅ | Register **or** card-channel withholding | ❌ (withholding) | 🟢 easy |
| **Mexico** | ✅ | IVA reg + **Mexican legal rep + domicile** | ✅ **CFDI 4.0** (PAC) | 🟠 hard |
| **Argentina** | ❌ | Murky post-Sep-2024; manual rate | TBD | 🟠 uncertain |
| **Brazil** | ❌ | **CNPJ** (CBS/IBS), ~26.5% | ✅ **NFS-e** | 🔴 hardest |

**Implication:** ~3 of 6 (CL/PE/CO) are compliant with a registration (or
withholding) + Stripe Tax already calculating — **~no code**. The cost is
concentrated in **MX (legal rep + CFDI)** and **BR (CNPJ + NFS-e)**; BR is the
prime outsource candidate.

---

## 7. Phased rollout

- **Phase 0 — fallback hardening (no compliance dependency):** the §2 crypto
  checklist. Ships independently; gives an always-on rail today.
- **Phase 0b — legal/accounting:** counsel engaged; MX legal rep + BR CNPJ
  decision started (longest lead time — start now).
- **Phase 1 — collect the right tax (DONE in code):** BR/AR manual rates +
  Stripe Tax automatic for MX/CO/CL/PE. Activate via Stripe Dashboard + env.
- **Phase 2 — e-invoicing (the build):** `latam_einvoice.rs` + Fonoa, wired into
  `apply_billing_event()` for BR/MX self-MoR, idempotent issuance, store + email.
- **Phase 3 — filing & remittance (ongoing):** per-country calendar from Stripe
  Tax + provider records; 5–10y retention.
- **Throughout — MoR provider track:** keep dLocal/FastSpring applications live
  (`MOR_APPLICATION_BLURB.md`); if accepted for a market, flip routing to Rail A
  and skip the self-MoR burden there.

---

## 8. What's already done vs. what's left

**Done (code):** unified `PaymentGateway` trait + `BillingEvent` engine; Stripe +
dLocal + Paddle + FastSpring + Asaas + MercadoPago + crypto providers; region
routing (`CheckoutContext.region`); webhook idempotency; tier expiry sweep;
manual BR/AR tax-rate hooks; self-custodial crypto settlement; tax-exclusive +
pre-tax commission basis; audit log + GDPR.

**Left:** (1) crypto floor hardening (native-coin + stablecoin UX, strict-check
decision); (2) `latam_einvoice.rs` + Fonoa for BR NFS-e / MX CFDI; (3) checkout
tax-ID capture for BR/MX; (4) **out of code, critical path:** MX legal rep, BR
CNPJ, per-country registrations + filing; (5) activate manual tax rates + Stripe
Tax registrations in the Dashboard.

**Bottom line:** the merchant-of-record *machine* is built and provider-agnostic.
The remaining engineering is bounded (one e-invoicing module + crypto hardening);
the schedule is driven by **registrations and the BR/MX local-presence wall**, not
by code.

---

## 9. Fastest path to *actual* compliance — the easy 3 (Chile, Peru, Colombia)

These three can be made **fully compliant with NO e-invoicing code, NO local
entity, and NO legal rep** — a remote registration (or relying on card-channel
withholding) + the Stripe Tax we already have wired. Do these first; they unblock
selling compliantly in ~half of LatAm while BR/MX/AR remain deferred.

> Rates/forms below are from established non-resident-digital regimes and our
> prior plan; **have LatAm counsel confirm current 2026 rates, thresholds, and
> filing cadence before filing.** The *structure* (remote-registerable /
> withholding, no e-invoice issuance, no entity) is the reliable part.

### Chile 🟢 — remote VAT registration, no e-invoice
- **Register** as a non-resident digital service provider under SII's simplified
  regime (foreign-provider VAT). No local entity, no fiscal rep, no threshold.
- **Rate:** IVA ~19% on B2C digital services.
- **Invoice:** registered foreign providers are **exempt from issuing** the local
  boleta/factura — Stripe's own receipt suffices. **No code.**
- **B2B:** Chilean VAT-registered buyers reverse-charge (you don't add IVA; they
  self-assess). Collect/validate the buyer's tax ID at checkout to apply this.
- **Remit:** periodic declaration via the SII foreign-provider portal.

### Peru 🟢 — withholding at the card channel
- **Mechanism:** IGV on non-resident digital services is collected by
  **withholding** at the card issuer / payment facilitator. The foreign seller
  generally **does not register or remit** — the rail handles it.
- **Rate:** IGV ~18%.
- **Invoice:** no issuance obligation on the foreign provider. **No code.**
- **Action:** mostly confirm with counsel that withholding covers our flow; little
  to do on our side beyond correct pricing display.

### Colombia 🟢 — register *or* opt into withholding
- **Two compliant options:** (a) register as a foreign digital provider and file
  periodically, **or** (b) opt into the **card-channel withholding** mechanism
  (DIAN-designated withholding agents collect at payment).
- **Rate:** IVA ~19%.
- **Invoice:** no e-invoice issuance required of the foreign provider under
  withholding. **No code.**
- **Action:** choose register-vs-withhold with counsel; if registering, add the
  Colombian registration in Stripe Tax.

### The only engineering for the easy 3 (small, already supported)
1. **Turn ON Stripe Tax automatic** for `ChileClp`, `PeruPen`, `ColombiaCop` —
   already wired via `apply_stripe_tax(automatic=true)`; just enter the
   registrations in the **Stripe Dashboard** so it calculates + reports.
2. **Capture buyer tax ID at checkout** for these regions to drive B2B
   reverse-charge (Stripe Tax already supports tax-ID collection; the hook exists
   in `apply_stripe_tax`).
3. **Pull Stripe Tax reports** per period for counsel to file/remit (CL) or
   reconcile withholding (PE/CO).

**Net:** CL/PE/CO compliance = **legal registration + flip Stripe Tax on + capture
tax IDs.** No `latam_einvoice.rs`, no entity, no MoR provider needed. MX/AR stay
on the deferred track (§3–§4, §6) — route them to a MoR provider/local rail or
keep them "deferred-with-records" until ready. **Brazil is now unblocked via CNPJ
— see §10.**

---

## 10. Brazil self-MoR via CNPJ (unblocked — we will have a Brazilian entity)

With our own **CNPJ**, Brazil flips from "foreign non-resident, hardest market" to
a **domestic Brazilian seller**. We no longer need a foreign-provider workaround
or a third-party MoR for BR — and most of the stack is **already integrated**
(Asaas). The remaining engineering is one piece: wire **NFS-e issuance**.

> Tax-regime choice and 2026 CBS/IBS transition are genuinely in flux — **confirm
> with a Brazilian accountant (contador)** before filing. The operational
> structure below is reliable; the rates/regime are the counsel decision.

### Legal / accounting setup (you + contador)
- [ ] **Open the CNPJ** with a software CNAE so ISS/CBS/positioning all align —
      recommend **6203-1/00** (licenciamento de software não customizável / SaaS);
      confirm vs 6209-1/00 with the contador. Keep it "software/licenciamento,"
      **never "trading"** (matches `POSITIONING.md` — drives correct ISS + CBS
      coding, same logic as the MoR blurb).
- [ ] **Inscrição Municipal** in the CNPJ's city — **required to emit NFS-e** (ISS
      is municipal). This is the gating dependency for invoicing.
- [ ] **Certificado digital e-CNPJ (A1)** — signs NFS-e. (If we issue through
      Asaas/PlugNotas, they can manage the signing flow; still need the cert.)
- [ ] **Tax regime:** likely **Simples Nacional** for an early-stage SaaS (single
      unified low rate) vs Lucro Presumido — contador decides; note the **CBS/IBS**
      2026 transition changes the consumption-tax layer going forward.
- [ ] Register for **CBS/IBS** as required under the 2026 reform timeline.

### Payment rail — Asaas (already integrated, CNPJ unlocks it)
- Asaas onboarding **requires a CNPJ** — now satisfied. It already covers
  **PIX / boleto / card in BRL** (`asaas_payment.rs`), which are the dominant
  Brazilian methods, and reconciles via the `"email|tier|period"` external ref.
- **Route Brazil to the Asaas rail, not Stripe-direct.** Stripe stays for RoW;
  Brazil is better and simpler served domestically. (Routing already region-aware
  via `CheckoutContext.region == BrazilBrl`.)

### The one build — NFS-e issuance (`latam_einvoice.rs`, Brazil backend)
The recon flagged Asaas NFS-e as "a required follow-up, not implemented." Implement
it behind the §4 `EInvoiceProvider` trait so it's swappable:
- **Provider options:** **Asaas native NF-e/NFS-e API** (simplest — same account
  already issuing the charge) or **PlugNotas / NFE.io / eNotas** (dedicated NFS-e
  APIs, broader municipal coverage).
- **Wiring:** on the Asaas payment-confirmed webhook
  (`/api/payment/webhook/asaas`) inside `apply_billing_event()` →
  `EInvoiceProvider::issue` for `region == BrazilBrl`, store
  `EInvoice.{id,number,pdf_url}` on the order, email the NFS-e PDF to the customer.
- **Idempotency:** reuse `try_claim_webhook_event()` so Asaas retries don't
  double-issue (Asaas webhook has no HMAC — keep the static-token check + the
  idempotency claim).
- **Data:** the `order_einvoices` table from §4; capture **CPF/CNPJ** of the buyer
  at checkout for BR (NFS-e needs the recipient's tax ID).

### What Brazil needs, in order
1. **Legal:** CNPJ → Inscrição Municipal → e-CNPJ cert → regime + CBS/IBS (counsel).
2. **Config:** Asaas production keys (`ASAAS_API_KEY`, `ASAAS_WEBHOOK_TOKEN`,
   `ASAAS_ENV=production`); BR checkout collects CPF/CNPJ.
3. **Code (small):** NFS-e issuance via the `EInvoiceProvider` trait (Asaas or
   PlugNotas), wired into the existing Asaas webhook + idempotency.
4. **Ongoing:** monthly NFS-e + tax filing via contador; 5-yr retention.

**Net:** Brazil = **CNPJ + municipal registration + Asaas (already built) + one
NFS-e issuance module.** No foreign-provider hack, no separate MoR. This moves BR
from 🔴 hardest to a **bounded, domestic build** — leaving only **Mexico**
(needs legal rep + CFDI) and **Argentina** (uncertain regime) on the deferred
track.
