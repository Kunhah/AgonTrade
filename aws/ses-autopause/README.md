# SES reputation auto-pause Lambda

Disables SES account sending **and** flips the app `email:paused` flag the
moment bounce/complaint rates approach the thresholds that get AWS accounts
suspended — *before* AWS does it for you. Recovery is deliberately manual.

Files:
- `index.mjs` — the Lambda (nodejs20.x; AWS SDK v3 is in the runtime).
- `iam-policy.json` — least-privilege execution policy.
- `trust-policy.json` — Lambda assume-role.

This is one of **two** SNS topics in the email setup. Keep them straight:
- `ses-feedback` → the app webhook → suppression list (per-address defence).
- `ses-reputation-alarm` → **this Lambda** → account-wide pause (the kill switch).

---

## 1. Role + policy

```sh
REGION=eu-west-1            # match your SES region
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)

aws iam create-role \
  --role-name ses-autopause-role \
  --assume-role-policy-document file://trust-policy.json

aws iam put-role-policy \
  --role-name ses-autopause-role \
  --policy-name ses-autopause-policy \
  --policy-document file://iam-policy.json
```

## 2. Package + create the Lambda

```sh
zip -j ses-autopause.zip index.mjs

aws lambda create-function \
  --function-name ses-autopause \
  --runtime nodejs20.x \
  --handler index.handler \
  --role arn:aws:iam::$ACCOUNT:role/ses-autopause-role \
  --zip-file fileb://ses-autopause.zip \
  --timeout 15 \
  --region $REGION \
  --environment "Variables={EMAIL_PAUSE_URL=$EMAIL_PAUSE_URL,EMAIL_PAUSE_TOKEN=$EMAIL_PAUSE_TOKEN}"
```

`EMAIL_PAUSE_URL` is optional. If your Valkey is fronted by an Upstash-style
REST endpoint, set it to that host (the Lambda POSTs `…/set/email:paused`).
Otherwise leave it unset and the operator flips the flag by hand on recovery —
SES being disabled is the real stop. To update later:

```sh
zip -j ses-autopause.zip index.mjs
aws lambda update-function-code --function-name ses-autopause \
  --zip-file fileb://ses-autopause.zip --region $REGION
```

## 3. Alarm topic + subscription

```sh
TOPIC_ARN=$(aws sns create-topic --name ses-reputation-alarm \
  --region $REGION --query TopicArn --output text)

# Subscribe the Lambda and let SNS invoke it.
aws sns subscribe --topic-arn $TOPIC_ARN --protocol lambda \
  --notification-endpoint arn:aws:lambda:$REGION:$ACCOUNT:function:ses-autopause \
  --region $REGION

aws lambda add-permission --function-name ses-autopause \
  --statement-id sns-reputation --action lambda:InvokeFunction \
  --principal sns.amazonaws.com --source-arn $TOPIC_ARN --region $REGION

# A human should hear about it too.
aws sns subscribe --topic-arn $TOPIC_ARN --protocol email \
  --notification-endpoint ops@epochalquant.cloud --region $REGION
```

## 4. CloudWatch alarms (trip *below* AWS's limits, with margin)

AWS suspends around 5% bounce / 0.1% complaint. We trip at 3% / 0.05%.

```sh
aws cloudwatch put-metric-alarm --region $REGION \
  --alarm-name ses-bounce-rate \
  --namespace AWS/SES --metric-name Reputation.BounceRate \
  --statistic Average --period 300 --evaluation-periods 1 \
  --threshold 0.03 --comparison-operator GreaterThanOrEqualToThreshold \
  --treat-missing-data notBreaching --alarm-actions $TOPIC_ARN

aws cloudwatch put-metric-alarm --region $REGION \
  --alarm-name ses-complaint-rate \
  --namespace AWS/SES --metric-name Reputation.ComplaintRate \
  --statistic Average --period 300 --evaluation-periods 1 \
  --threshold 0.0005 --comparison-operator GreaterThanOrEqualToThreshold \
  --treat-missing-data notBreaching --alarm-actions $TOPIC_ARN

# Optional: volume spike (catches a runaway loop the app cap somehow missed).
aws cloudwatch put-metric-alarm --region $REGION \
  --alarm-name ses-send-spike \
  --namespace AWS/SES --metric-name Send \
  --statistic Sum --period 300 --evaluation-periods 1 \
  --threshold 50000 --comparison-operator GreaterThanThreshold \
  --treat-missing-data notBreaching --alarm-actions $TOPIC_ARN
```

## 5. Manual recovery

Once the underlying problem (a bad list, a broken template) is fixed:

```sh
# Re-enable SES account sending.
aws sesv2 put-account-sending-attributes --sending-enabled --region $REGION

# Clear the app flag so marketing sends resume.
redis-cli -u "$VALKEY_URL" DEL email:paused
```

Verify `aws sesv2 get-account --region $REGION` shows `SendingEnabled: true`.
