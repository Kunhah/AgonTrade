# MoR / payment-underwriting application copy

Ready-to-paste copy for dLocal / EBANX (and any future MoR/PSP) underwriting
forms. Tuned to maximize acceptance and correct MCC coding. **Every statement
here is factually true of the product** — do not embellish; underwriters verify
against the live site.

Positioning rule (from `POSITIONING.md`): we sell **software** — tools to
automate and rigorously validate user-defined rules — **not** profit, returns,
signals, or managed trading. Keep that frame in every field below.

---

## 0. Provider-specific acceptance intel (read before applying)

Verified against each provider's published policy (2026-06-17):

- **dLocal — best odds.** dLocal Go terms classify crypto as **RESTRICTED, not
  prohibited**: *"Cryptocurrency Exchange/Trader, as well crypto related
  services… RESTRICTED"* and *"investments of any kind… RESTRICTED"* → approved
  subject to compliance review, **not** auto-rejected. Their **prohibited** list
  is specific instruments we are NOT: CFD, financial spread betting, ICO,
  **cryptocurrency options, Forex options, Binary options, Forex trading**. dLocal
  runs a crypto industry vertical. ⇒ Goal: be classified as restricted-crypto/
  software, and make crystal clear we are **not** an exchange/trader/options/
  forex product.
- **EBANX — riskier.** Prohibits *"asset trading (such as ForEx, binary options,
  stock exchange…)"*, *"investment merchants / get-rich-quick"*, and *"guaranteed
  financial returns"*. Crypto isn't named. The danger is being lumped into
  **"asset trading."** ⇒ Lead hard on non-custodial **software/automation** (never
  "trading"), and lean on our explicit **no-guarantee** stance (which clears
  their get-rich-quick/returns ban).
- **FastSpring** — crypto-silent in policy; most permissive; fits budget.

Apply to all three; expect dLocal ≥ FastSpring > EBANX on odds.

---

## 1. One-line business description (short field)

> EpochalQuant is a subscription **B2C software (SaaS)** platform that lets users
> automate and rigorously back-test their own trading rules on the user's own
> connected exchange accounts. It is **non-custodial** — we never hold customer
> funds, fiat, or crypto — and provide no investment advice.

## 2. Detailed business description (long field)

> EpochalQuant is a cloud software product sold by paid subscription. Customers
> connect their **own** third-party cryptocurrency exchange accounts using their
> own API keys and use our software to (a) configure trading rules, (b)
> back-test those rules against historical data with rigorous rolling
> walk-forward validation, and (c) run them automatically across the exchanges
> they have connected.
>
> The recurring charge is **access to the software** (feature and usage tiers) —
> not a financial product, security, fund, or trading signal. We do not pool,
> manage, or custody customer money; we do not execute trades on our own
> account; we are not an exchange, broker-dealer, money services business, or
> investment adviser. All funds remain in the customer's own exchange accounts
> at all times, and we recommend API keys with withdrawal permissions disabled.
>
> We make **no profit or performance guarantees** — customers acknowledge this
> with a mandatory checkbox at signup — and we publicly position the product
> around honest strategy validation rather than promised returns.

## 3. What the customer is billed for

> A monthly or annual **software subscription** granting access to platform
> features and higher usage limits (number of automated rule-sets, validation/
> back-test runs, supported exchange connections, analytics). A free tier exists
> with no card required. Plans are cancellable at any time.

## 4. Risk & compliance posture (the section underwriters score)

- **Custody:** None. Non-custodial; customer funds never touch us. Not a wallet,
  exchange, or money transmitter.
- **Crypto on the payment rail:** The MoR/card rail processes **fiat software
  subscriptions only.** We do **not** sell, exchange, or facilitate the purchase
  of cryptocurrency through this rail. (Customers who prefer to pay in crypto use
  a separate, self-service path that does not involve the MoR.)
- **Investment advice:** None. No signals sold, no managed accounts, no
  discretionary trading on the customer's behalf. The customer defines and owns
  all rules.
- **Performance claims:** None. No guaranteed returns; explicit no-guarantee
  acknowledgement at signup; past performance always labeled as not a forecast.
- **Chargeback controls:** Free tier to try before buying; clear cancel-anytime
  terms; pre-dunning grace window and automated retries; refund-on-request and
  dispute handling already implemented. Low expected dispute rate.
- **KYC/account security:** Email-verified accounts, optional TOTP 2FA,
  encrypted storage of customer exchange keys (per-tenant envelope encryption),
  audit logging.
- **Target markets:** Latin America first (BR, MX, CO, CL, PE, AR), then global.
- **Prohibited content:** No adult, gambling, weapons, or illegal-goods content.
  Software-tooling business only.

## 5. Suggested merchant category

> Request **MCC 7372 (Computer Programming / Data Processing / Software)** or
> **5734 (Computer Software Stores)**. This is a software subscription business.
> It is **not** quasi-cash / crypto purchase (avoid **6051**) and **not**
> securities/financial (avoid **6211**) — we neither sell crypto nor handle
> investments on the customer's behalf.

## 6. Do-NOT-say list (will trigger decline or high-risk coding)

- ❌ "trading bot that makes money / generates profit / X% returns"
- ❌ "buy/sell/exchange crypto", "crypto wallet", "we trade for you"
- ❌ "signals", "managed portfolio", "guaranteed", "passive income"
- ❌ anything implying we custody funds, move money, or give financial advice

Use instead: "software", "automation", "back-testing / validation", "the user's
own connected exchange accounts", "non-custodial", "subscription access".

## 7. Questions to ask THEM (put the burden of proof on the MoR)

Confirm in writing before committing:
1. Do you accept a **non-custodial crypto-trading *software*** subscription
   business of this kind? (Get an explicit yes — this is the gating item.)
2. As Merchant of Record, do you **register, collect, remit** local VAT **and
   issue the legally required local invoice** (Brazil NFS-e, Mexico CFDI 4.0,
   CO/CL/PE e-invoices) with **no local entity** from us?
3. Native **recurring subscription** support (monthly + annual, per-market
   currency, retries/dunning)?
4. Country coverage for BR, MX, CO, CL, PE, AR?
5. Payout currency/cadence/fees, and webhook events for activate / renew /
   cancel / refund?
