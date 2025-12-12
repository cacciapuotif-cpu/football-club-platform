/**
 * k6 Stress Test - Football Club Platform
 *
 * Progressively increases load to find breaking point
 *
 * Usage:
 *   k6 run tests/k6/stress.js
 */

import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';

const errorRate = new Rate('errors');
const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000/api/v1';

export const options = {
  stages: [
    { duration: '2m', target: 50 },    // Warm up
    { duration: '5m', target: 100 },   // Normal load
    { duration: '5m', target: 200 },   // High load
    { duration: '5m', target: 400 },   // Very high load
    { duration: '5m', target: 600 },   // Extreme load
    { duration: '5m', target: 800 },   // Breaking point
    { duration: '10m', target: 0 },    // Recovery
  ],
  thresholds: {
    'http_req_duration': ['p(95)<5000'], // Relaxed threshold for stress test
    'errors': ['rate<0.10'],             // Allow up to 10% errors
  },
};

export default function() {
  // Critical user paths only
  const responses = http.batch([
    ['GET', `${BASE_URL}/players?limit=20`],
    ['GET', `${BASE_URL}/sessions?limit=10`],
    ['GET', `${BASE_URL}/wellness`],
  ]);

  const success = check(responses[0], {
    'status is 200': (r) => r.status === 200,
  });

  errorRate.add(!success);
  sleep(1);
}
