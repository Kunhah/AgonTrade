// Basic load test — steady load, safe to run during low-traffic windows.
// Default target is the public frontend health endpoint.
//
//   k6 run loadtest/basic.js
//   k6 run -e BASE_URL=https://epochalquant.cloud -e VUS=50 -e DURATION=60s loadtest/basic.js
//
// While this runs, watch Netdata on the VPS (http://VPS_IP:19999) and the
// container `docker stats` output. The numbers you care about are CPU%,
// RAM, p95 latency, and the http_req_failed rate.

import http from 'k6/http';
import { check, sleep } from 'k6';

const BASE_URL = __ENV.BASE_URL || 'https://epochalquant.cloud';
const HEALTH_PATH = __ENV.HEALTH_PATH || '/health';

export const options = {
  vus: parseInt(__ENV.VUS || '20', 10),
  duration: __ENV.DURATION || '30s',
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<500'],
  },
};

export default function () {
  const res = http.get(`${BASE_URL}${HEALTH_PATH}`, {
    tags: { endpoint: 'health' },
  });
  check(res, {
    'status is 2xx': (r) => r.status >= 200 && r.status < 300,
  });
  sleep(1);
}
