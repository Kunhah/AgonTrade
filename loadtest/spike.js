// Spike test — simulates a sudden traffic burst (HN frontpage, viral
// link, bot crawler). The interesting question is recovery: does the
// stack stabilize after the spike or stay degraded?

import http from 'k6/http';

const BASE_URL = __ENV.BASE_URL || 'https://epochalquant.cloud';
const HEALTH_PATH = __ENV.HEALTH_PATH || '/health';

export const options = {
  stages: [
    { duration: '20s', target: 10 },
    { duration: '10s', target: 200 },
    { duration: '20s', target: 10 },
  ],
  // No thresholds: the point of a spike test is to observe failure modes,
  // not to assert SLOs. Use the summary output + Netdata to interpret.
};

export default function () {
  http.get(`${BASE_URL}${HEALTH_PATH}`);
}
