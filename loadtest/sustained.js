// Sustained load — 30 minutes at a moderate level. Catches slow leaks
// (memory creep, connection pool exhaustion, Cassandra compaction
// pressure) that short tests miss.
//
//   k6 run -e BASE_URL=https://epochalquant.cloud -e VUS=50 -e DURATION=30m loadtest/sustained.js

import http from 'k6/http';
import { sleep } from 'k6';

const BASE_URL = __ENV.BASE_URL || 'https://epochalquant.cloud';
const HEALTH_PATH = __ENV.HEALTH_PATH || '/health';

export const options = {
  vus: parseInt(__ENV.VUS || '50', 10),
  duration: __ENV.DURATION || '30m',
  thresholds: {
    http_req_failed: ['rate<0.01'],
    // Allow more headroom over a long run — compaction etc. cause
    // legitimate p95 wobbles.
    http_req_duration: ['p(95)<1000'],
  },
};

export default function () {
  http.get(`${BASE_URL}${HEALTH_PATH}`);
  sleep(1);
}
