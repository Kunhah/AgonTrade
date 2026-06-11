# Amazon SES setup & deliverability runbook

Goal: move transactional + marketing email off Resend onto Amazon SES (the
cheapest option) without ever getting the account suspended or running up a
surprise bill. The application side already supports all of this — see
`EpochalQuant_Frontend/backend/src/email_service.rs`. This doc is the AWS
operator runbook.

## What's already wired in the app

`email_service.rs` implements, against the existing Valkey + Cassandra:

- **Ordered free-tier provider chain** — `EMAIL_PROVIDER` (primary) +
  `EMAIL_FALLBACKS` (Resend → Brevo → Mailjet → SMTP2GO → SMTP). A failed send
  (e.g. a free tier exhausted) rolls reactively to the next configured
  provider; unconfigured providers are skipped. SMTP uses `lettre` (STARTTLS,
  port 587), tuned for SES, as the last-resort link. Full table + DNS notes in
  [`EpochalQuant_Frontend/backend/EMAIL_PROVIDERS.md`](../EpochalQuant_Frontend/backend/EMAIL_PROVIDERS.md).
- **Configurable Resend base URL** — `RESEND_BASE_URL` lets the same adapter
  target a self-hosted [Freesend](https://github.com/mokshablr/Freesend) relay.
- **Cost circuit-breaker** — `EMAIL_DAILY_CAP` counted in Valkey
  (`email:sent:<UTC-date>`, INCR + 48h expiry), fail-open.
- **IP warmup** — internal ramp keyed off `EMAIL_WARMUP_START_DATE`; the
  effective ceiling is `min(EMAIL_DAILY_CAP, warmup-step)`.
- **Reputation kill-switch** — the `email:paused` Valkey flag is checked before
  every marketing send (fail-open). Flipped by the auto-pause Lambda
  (`aws/ses-autopause/`).
- **Suppression list** — Cassandra table `email_suppression`; suppressed
  addresses are skipped before every marketing send and never re-mailed.

Transactional mail (login confirmation, 2FA, password reset, admin security
alerts) goes through `send_email_transactional`, which **bypasses** the cap,
warmup, pause, and suppression list — so a runaway marketing job or a
reputation pause can never lock a user out of their account.

### New environment variables

| Var | Meaning | Default |
| --- | --- | --- |
| `EMAIL_PROVIDER` | Primary provider (`resend`/`brevo`/`mailjet`/`smtp2go`/`smtp`; legacy alias `EMAIL_DELIVERY_PROVIDER`) | `resend` |
| `EMAIL_FALLBACKS` | Ordered fallback chain | `brevo,mailjet,smtp2go,smtp` |
| `BREVO_API_KEY` / `MAILJET_API_KEY`+`MAILJET_SECRET_KEY` / `SMTP2GO_API_KEY` | Per-provider keys (see EMAIL_PROVIDERS.md) | — |
| `RESEND_BASE_URL` | Resend/Freesend API base | `https://api.resend.com` |
| `SMTP_HOST` / `SMTP_PORT` | SES SMTP endpoint / port | — / `587` |
| `SMTP_USERNAME` / `SMTP_PASSWORD` | SES SMTP credentials | — |
| `SMTP_USE_STARTTLS` | STARTTLS (use `false` only for :465) | `true` |
| `EMAIL_DAILY_CAP` | Hard daily send ceiling (0/unset = off) | off |
| `EMAIL_WARMUP_START_DATE` | `YYYY-MM-DD`; enables the warmup ramp | off |
| `VALKEY_URL` | Shared Valkey (cap/pause counters) | `redis://127.0.0.1:6379` |

**Cheapest setup:** `EMAIL_DELIVERY_PROVIDER=smtp` straight to SES, with
`EMAIL_WARMUP_START_DATE` set to today on first cutover.

---

## AWS steps

1. **Pick a region** (e.g. `eu-west-1`). Use it consistently below.

2. **Verify the domain** in SES → *Verified identities*:
   - Easy DKIM: add the 3 CNAME records SES gives you.
   - SPF: add `TXT @  "v=spf1 include:amazonses.com ~all"`.
   - DMARC: add `TXT _dmarc  "v=DMARC1; p=quarantine; rua=mailto:dmarc@epochalquant.cloud"`.

3. **Request production access** (SES → *Account dashboard* → request to leave
   the sandbox). Until then you can only send to verified addresses.

4. **Create SMTP credentials** (SES → *SMTP settings* → *Create SMTP
   credentials*). These are NOT your AWS keys. Put them in the app env:
   ```
   EMAIL_DELIVERY_PROVIDER=smtp
   SMTP_HOST=email-smtp.eu-west-1.amazonaws.com
   SMTP_PORT=587
   SMTP_USERNAME=<from SES>
   SMTP_PASSWORD=<from SES>
   RESEND_FROM_EMAIL=EpochalQuant <no-reply@epochalquant.cloud>
   EMAIL_WARMUP_START_DATE=<today, YYYY-MM-DD>
   EMAIL_DAILY_CAP=<your comfort ceiling>
   ```

5. **Apply the suppression schema.** It auto-creates on boot
   (`email_suppression` in `build_session`), so just deploy the backend. To
   create it by hand: `CREATE TABLE IF NOT EXISTS email_suppression (address
   text PRIMARY KEY, reason text, detail text, created_at timestamp);`

6. **Create the feedback SNS topic** and point SES at it:
   ```sh
   FEEDBACK_ARN=$(aws sns create-topic --name ses-feedback \
     --region $REGION --query TopicArn --output text)

   # Webhook subscription (see "Bounce/complaint webhook" below before enabling).
   aws sns subscribe --topic-arn $FEEDBACK_ARN --protocol https \
     --notification-endpoint https://epochalquant.cloud/api/webhooks/ses \
     --region $REGION

   # Route the SES identity's Bounce + Complaint notifications to the topic.
   aws sesv2 put-email-identity-feedback-attributes \
     --email-identity epochalquant.cloud --email-forwarding-enabled \
     --region $REGION
   # (Or set Bounce/Complaint SNS topics on the identity in the console.)
   ```
   Set the app's topic allow-list: `SES_SNS_TOPIC_ARN=$FEEDBACK_ARN`.

7. **Deploy the auto-pause Lambda + alarms** — follow
   [`ses-autopause/README.md`](ses-autopause/README.md). Note the two topics are
   distinct: `ses-feedback` → webhook (per-address suppression);
   `ses-reputation-alarm` → Lambda (account-wide pause).

8. **Create a cost alarm** (AWS Budgets → monthly cost budget with an email
   alert at, say, $20) as a backstop to the app-level `EMAIL_DAILY_CAP`.

9. **Verify end-to-end** with the SES mailbox simulator (works even in
   sandbox):
   - Send to `bounce@simulator.amazonses.com` → expect a row in
     `email_suppression` with `reason='bounce'`.
   - Send to `complaint@simulator.amazonses.com` → expect `reason='complaint'`.
   - Send to `success@simulator.amazonses.com` → delivers, no suppression.
   - Re-send to the bounced address → the app logs
     *"skipping suppressed recipient"* and does not deliver.

---

## Bounce/complaint webhook — implementation status

The suppression **list, the check-before-send, and the idempotent `suppress()`
writer are live** in `email_service.rs`. What is **not yet shipped** is the
inbound `POST /api/webhooks/ses` route that auto-populates it from SES→SNS, and
deliberately so: it requires cryptographic SNS-signature verification (a forged
"bounce" could suppress a real customer), which means adding and compile-proving
new RSA/X.509 crates in the auth backend. Until that lands you can populate the
list manually via the admin path / `EmailService::suppress(addr, "manual", …)`.

When implementing the route, the security contract is non-negotiable:

- Verify **two** things before acting: (a) the SNS message signature is
  cryptographically valid; (b) `TopicArn` is in the `SES_SNS_TOPIC_ARN`
  allow-list (return 503 if that env is unset).
- Put signature verification in a **separate, pure, unit-tested module**.
  Canonical signed string is `"key\nvalue\n"` for the signed keys in order:
  - Notification: `Message, MessageId, Subject(if present), Timestamp, TopicArn, Type`
  - Subscription/Unsubscribe confirmation: `Message, MessageId, SubscribeURL, Timestamp, Token, TopicArn, Type`
  - `SignatureVersion 1`→RSA-SHA1, `2`→RSA-SHA256, verified with the fetched
    signing cert. Validate `SigningCertURL`/`SubscribeURL` host matches
    `^sns\.[a-z0-9-]+\.amazonaws\.com(\.cn)?$` over HTTPS before fetching; cache
    the cert.
- Handle `SubscriptionConfirmation` by GETting `SubscribeURL`. Handle
  `Notification`: parse the inner `Message`, key off `notificationType ??
  eventType`; on `Bounce` with `bounceType==='Permanent'` call
  `suppress(addr, "bounce", diagnosticCode)` per recipient; on `Complaint` call
  `suppress(addr, "complaint", …)`. Ignore transient bounces.

Suggested Rust crates (rustls-compatible, pure Rust): `x509-cert` (parse the
SPKI out of the cert) + `rsa` (PKCS#1 v1.5 verify) + `sha1`/`sha2` (already a
dep). Add tests with a generated RSA keypair: round-trip SHA1 and SHA256, reject
a tampered body and a forged signature, assert `Subject` is signed only when
present, assert the host allow-list rejects look-alike hosts and non-HTTPS.
