/**
 * k6 Spike Test - Football Club Platform
 *
 * Sudden spike in traffic (e.g., match day, breaking news)
 * Tests system resilience to sudden load changes
 *
 * Usage:
 *   k6 run tests/k6/spike.js
 */

import http from 'k6/http';
import { check, sleep } from 'k6';

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000/api/v1';

export const options = {
  stages: [
    { duration: '1m', target: 10 },     // Normal traffic
    { duration: '30s', target: 500 },   // Sudden spike!
    { duration: '2m', target: 500 },    // Sustained spike
    { duration: '1m', target: 10 },     // Drop back to normal
    { duration: '1m', target: 0 },      // Cool down
  ],
  thresholds: {
    'http_req_duration': ['p(95)<3000'],
    'http_req_failed': ['rate<0.15'], // Allow 15% failures during spike
  },
};

export default function() {
  const response = http.get(`${BASE_URL}/players?limit=20`);

  check(response, {
    'status is 200': (r) => r.status === 200,
    'response time acceptable': (r) => r.timings.duration < 5000,
  });

  sleep(0.5); // Minimal think time during spike
}
