// Ramp-up test — climbs from cold to busy and back. Good for finding
// where p95 latency starts to break and where containers hit their CPU
// or memory cap.
//
//   k6 run -e BASE_URL=https://epochalquant.cloud loadtest/ramp.js

import http from 'k6/http';
import { sleep } from 'k6';

const BASE_URL = __ENV.BASE_URL || 'https://epochalquant.cloud';
const HEALTH_PATH = __ENV.HEALTH_PATH || '/health';

export const options = {
  stages: [
    { duration: '30s', target: 20 },
    { duration: '1m',  target: 50 },
    { duration: '1m',  target: 100 },
    { duration: '30s', target: 0 },
  ],
  thresholds: {
    http_req_failed: ['rate<0.02'],
    http_req_duration: ['p(95)<800'],
  },
};

export default function () {
  http.get(`${BASE_URL}${HEALTH_PATH}`);
  sleep(1);
}
