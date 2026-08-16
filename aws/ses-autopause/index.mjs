// SES reputation auto-pause Lambda.
//
// Triggered by an SNS topic (`ses-reputation-alarm`) that the CloudWatch
// Reputation.BounceRate / Reputation.ComplaintRate alarms publish to. On
// invoke it does two things, in order:
//
//   1. Disable SES account-level sending (the hard stop — this alone prevents
//      AWS from suspending the account, regardless of the app).
//   2. Flip the application `email:paused` flag so the EpochalQuant backend
//      refuses new marketing sends too (transactional/OTP mail still flows;
//      see email_service.rs `send_email_transactional`).
//
// Recovery is MANUAL (see ../SETUP.md):
//   - SES:   aws sesv2 put-account-sending-attributes --sending-enabled
//   - app:   redis-cli -u "$VALKEY_URL" DEL email:paused
//
// Runtime: nodejs20.x. AWS SDK v3 is bundled in the runtime, so the only thing
// to zip is this file.

import {
  SESv2Client,
  PutAccountSendingAttributesCommand,
} from "@aws-sdk/client-sesv2";

const LOG_PREFIX = "[ses-autopause]";

// Where to flip the app pause flag. Either form works:
//   - Upstash-style REST:  https://<host>  -> POST {EMAIL_PAUSE_URL}/set/email:paused
//   - Internal admin hook: any URL that sets the flag; we POST the reason body.
// EMAIL_PAUSE_TOKEN, if set, is sent as a Bearer token.
const EMAIL_PAUSE_URL = process.env.EMAIL_PAUSE_URL;
const EMAIL_PAUSE_TOKEN = process.env.EMAIL_PAUSE_TOKEN;

export const handler = async (event) => {
  const reason = extractReason(event);
  console.log(`${LOG_PREFIX} invoked; reason="${reason}"`);

  // 1) Hard stop: disable SES account sending. Throw if this fails so the
  //    invocation errors visibly (CloudWatch + Lambda failure metric).
  const ses = new SESv2Client({});
  await ses.send(
    new PutAccountSendingAttributesCommand({ SendingEnabled: false })
  );
  console.log(`${LOG_PREFIX} SES account sending DISABLED`);

  // 2) Best-effort: flip the app pause flag. A failure here is logged but does
  //    not fail the invocation — SES is already disabled, which is the point.
  if (EMAIL_PAUSE_URL) {
    try {
      const url = `${EMAIL_PAUSE_URL.replace(/\/$/, "")}/set/email:paused`;
      const res = await fetch(url, {
        method: "POST",
        headers: EMAIL_PAUSE_TOKEN
          ? { Authorization: `Bearer ${EMAIL_PAUSE_TOKEN}` }
          : {},
        body: reason,
      });
      console.log(`${LOG_PREFIX} app pause flag set via ${url} -> ${res.status}`);
    } catch (err) {
      console.error(`${LOG_PREFIX} failed to set app pause flag: ${err}`);
    }
  } else {
    console.log(
      `${LOG_PREFIX} EMAIL_PAUSE_URL unset; set email:paused manually (redis-cli SET email:paused "${reason}")`
    );
  }

  return { paused: true, reason };
};

// CloudWatch-alarm SNS messages carry the alarm name + new-state reason in the
// inner Message JSON. Fall back gracefully for direct/test invokes.
function extractReason(event) {
  try {
    const record = event?.Records?.[0]?.Sns;
    if (record?.Message) {
      const msg = JSON.parse(record.Message);
      const name = msg.AlarmName ?? "unknown-alarm";
      const desc = msg.NewStateReason ?? record.Subject ?? "";
      return `${name}: ${desc}`.slice(0, 480);
    }
  } catch {
    // ignore parse errors; fall through
  }
  return "manual or unstructured invoke";
}
