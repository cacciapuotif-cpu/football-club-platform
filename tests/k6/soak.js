/**
 * k6 Soak Test - Football Club Platform
 *
 * Long-running test to detect:
 * - Memory leaks
 * - Resource exhaustion
 * - Performance degradation over time
 *
 * Runs for several hours with moderate constant load
 *
 * Usage:
 *   k6 run tests/k6/soak.js
 */

import http from 'k6/http';
import { check, group, sleep } from 'k6';
import { Counter, Trend } from 'k6/metrics';

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000/api/v1';
const memoryIssues = new Counter('potential_memory_issues');
const degradation = new Trend('performance_degradation');

export const options = {
  stages: [
    { duration: '5m', target: 50 },      // Ramp up
    { duration: '4h', target: 50 },      // Sustained load for 4 hours
    { duration: '5m', target: 0 },       // Ramp down
  ],
  thresholds: {
    'http_req_duration': [
      'p(95)<2000',  // 95% under 2s
      'p(99)<3000',  // 99% under 3s
    ],
    'http_req_failed': ['rate<0.01'],
    'potential_memory_issues': ['count<100'], // Flag if we see performance issues
  },
};

let baselineResponseTime = null;

export default function() {
  const startTime = Date.now();

  group('User Workflow', function() {
    // Players
    const playersResp = http.get(`${BASE_URL}/players?limit=20`);
    check(playersResp, {
      'players loaded': (r) => r.status === 200,
    });

    sleep(2);

    // Wellness
    const wellnessResp = http.get(`${BASE_URL}/wellness`);
    check(wellnessResp, {
      'wellness loaded': (r) => r.status === 200,
    });

    sleep(2);

    // Sessions
    const sessionsResp = http.get(`${BASE_URL}/sessions?limit=10`);
    check(sessionsResp, {
      'sessions loaded': (r) => r.status === 200,
    });

    sleep(3);
  });

  const responseTime = Date.now() - startTime;

  // Track performance degradation
  if (baselineResponseTime === null) {
    baselineResponseTime = responseTime;
  } else {
    const degradationPct = ((responseTime - baselineResponseTime) / baselineResponseTime) * 100;
    degradation.add(degradationPct);

    // Flag if performance degrades by more than 50%
    if (degradationPct > 50) {
      memoryIssues.add(1);
      console.warn(`⚠️  Performance degradation detected: ${degradationPct.toFixed(2)}%`);
    }
  }
}

export function teardown(data) {
  console.log('\n📊 Soak Test Summary:');
  console.log('If you see consistent performance degradation, investigate:');
  console.log('  - Memory leaks in backend');
  console.log('  - Database connection pool issues');
  console.log('  - Cache inefficiency');
  console.log('  - Resource cleanup problems');
}
