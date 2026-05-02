// POST flow test — exercises the login path so you're hitting Postgres
// (auth lookups), Valkey (sessions), and the JWT signer. Health checks
// alone won't tell you whether the auth path scales.
//
// Set TEST_EMAIL / TEST_PASSWORD to a low-privilege account you've
// created specifically for load testing. Do not use a real user.
//
//   k6 run \
//     -e BASE_URL=https://epochalquant.cloud \
//     -e TEST_EMAIL=loadtest@example.com \
//     -e TEST_PASSWORD=correct-horse-battery-staple \
//     loadtest/login_flow.js
//
// The frontend already enforces Governor rate limits on /api/auth/login
// (1 req/s, burst 5 per IP). This test is run from one source IP, so
// expect 429s above ~5 rps — that's the protection working as designed.
// Adjust VUS down to ~3 if you want to model success-path throughput
// rather than rate-limit behavior.

import http from 'k6/http';
import { check, sleep } from 'k6';

const BASE_URL = __ENV.BASE_URL || 'https://epochalquant.cloud';
const TEST_EMAIL = __ENV.TEST_EMAIL;
const TEST_PASSWORD = __ENV.TEST_PASSWORD;

if (!TEST_EMAIL || !TEST_PASSWORD) {
  throw new Error('Set TEST_EMAIL and TEST_PASSWORD env vars before running');
}

export const options = {
  vus: parseInt(__ENV.VUS || '3', 10),
  duration: __ENV.DURATION || '60s',
  thresholds: {
    // Allow rate-limit responses; only fail on 5xx.
    'http_req_failed{expected_response:true}': ['rate<0.01'],
  },
};

export default function () {
  const payload = JSON.stringify({
    email: TEST_EMAIL,
    password: TEST_PASSWORD,
  });
  const res = http.post(`${BASE_URL}/api/auth/login`, payload, {
    headers: { 'Content-Type': 'application/json' },
    tags: { endpoint: 'login' },
  });
  check(res, {
    'status is 200 or 429': (r) => r.status === 200 || r.status === 429,
  });
  sleep(1);
}
