/**
 * k6 Load Test - Football Club Platform
 *
 * Test scenarios:
 * - Ramp-up load test
 * - Sustained load
 * - Spike test
 *
 * Metrics:
 * - Response time (p95, p99)
 * - Error rate
 * - Throughput
 *
 * Usage:
 *   k6 run tests/k6/load.js
 *   k6 run --vus 50 --duration 5m tests/k6/load.js
 */

import http from 'k6/http';
import { check, group, sleep } from 'k6';
import { Rate, Trend, Counter } from 'k6/metrics';

// Custom metrics
const errorRate = new Rate('errors');
const playerLoadTime = new Trend('player_load_time');
const wellnessLoadTime = new Trend('wellness_load_time');
const sessionLoadTime = new Trend('session_load_time');
const apiCalls = new Counter('api_calls');

// Configuration
const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000/api/v1';
const THINK_TIME = 1; // seconds between requests

// Test configuration
export const options = {
  stages: [
    // Ramp-up
    { duration: '2m', target: 10 },   // Ramp up to 10 users
    { duration: '3m', target: 50 },   // Ramp up to 50 users
    { duration: '5m', target: 100 },  // Ramp up to 100 users

    // Sustained load
    { duration: '10m', target: 100 }, // Stay at 100 users

    // Peak traffic
    { duration: '2m', target: 200 },  // Spike to 200 users
    { duration: '3m', target: 200 },  // Stay at peak

    // Ramp-down
    { duration: '2m', target: 50 },   // Scale down
    { duration: '2m', target: 0 },    // Ramp down to 0
  ],
  thresholds: {
    // 95% of requests must complete within 2s
    'http_req_duration': ['p(95)<2000', 'p(99)<3000'],

    // Error rate must be less than 1%
    'errors': ['rate<0.01'],

    // 95% of API calls must succeed
    'http_req_failed': ['rate<0.05'],

    // Custom thresholds
    'player_load_time': ['p(95)<1000'],
    'wellness_load_time': ['p(95)<1500'],
    'session_load_time': ['p(95)<1000'],
  },
  ext: {
    loadimpact: {
      projectID: 3630837,
      name: 'Football Club Platform - Load Test'
    }
  }
};

export function setup() {
  // Setup: Get auth token or test data
  console.log('🚀 Starting load test...');
  console.log(`   Base URL: ${BASE_URL}`);
  console.log(`   Think time: ${THINK_TIME}s`);

  return {
    startTime: new Date(),
  };
}

export default function(data) {
  // Simulate user behavior: browsing players, wellness data, sessions

  group('Player Management', function() {
    // List players
    let startTime = new Date();
    let response = http.get(`${BASE_URL}/players?limit=20`);
    playerLoadTime.add(new Date() - startTime);
    apiCalls.add(1);

    const success = check(response, {
      'players list status is 200': (r) => r.status === 200,
      'players list has data': (r) => {
        try {
          const body = JSON.parse(r.body);
          return Array.isArray(body.players) || Array.isArray(body);
        } catch (e) {
          return false;
        }
      },
      'response time < 2s': (r) => r.timings.duration < 2000,
    });

    errorRate.add(!success);

    sleep(THINK_TIME);

    // Get player details (pick random player)
    if (success && response.body) {
      try {
        const players = JSON.parse(response.body);
        const playerList = players.players || players;
        if (playerList.length > 0) {
          const randomPlayer = playerList[Math.floor(Math.random() * playerList.length)];
          const playerId = randomPlayer.id;

          startTime = new Date();
          response = http.get(`${BASE_URL}/players/${playerId}/profile`);
          playerLoadTime.add(new Date() - startTime);
          apiCalls.add(1);

          check(response, {
            'player profile status is 200': (r) => r.status === 200,
            'player profile has data': (r) => r.body.length > 0,
          });
        }
      } catch (e) {
        console.error('Error parsing players:', e);
      }
    }

    sleep(THINK_TIME);
  });

  group('Wellness Data', function() {
    // Get wellness summary
    const today = new Date().toISOString().split('T')[0];
    const weekAgo = new Date(Date.now() - 7 * 24 * 60 * 60 * 1000).toISOString().split('T')[0];

    let startTime = new Date();
    let response = http.get(`${BASE_URL}/wellness?start_date=${weekAgo}&end_date=${today}`);
    wellnessLoadTime.add(new Date() - startTime);
    apiCalls.add(1);

    check(response, {
      'wellness status is 200': (r) => r.status === 200,
      'wellness response time < 3s': (r) => r.timings.duration < 3000,
    });

    sleep(THINK_TIME);
  });

  group('Training Sessions', function() {
    // List recent sessions
    let startTime = new Date();
    let response = http.get(`${BASE_URL}/sessions?limit=10`);
    sessionLoadTime.add(new Date() - startTime);
    apiCalls.add(1);

    const success = check(response, {
      'sessions status is 200': (r) => r.status === 200,
      'sessions response time < 2s': (r) => r.timings.duration < 2000,
    });

    errorRate.add(!success);

    sleep(THINK_TIME);
  });

  group('Analytics', function() {
    // Get team analytics
    let startTime = new Date();
    let response = http.get(`${BASE_URL}/analytics/squad-overview`);
    apiCalls.add(1);

    check(response, {
      'analytics status is 200': (r) => r.status === 200,
      'analytics response time < 5s': (r) => r.timings.duration < 5000,
    });

    sleep(THINK_TIME * 2); // Analytics might take longer to compute
  });

  // Random sleep to simulate real user behavior
  sleep(Math.random() * 3);
}

export function teardown(data) {
  const duration = (new Date() - data.startTime) / 1000;
  console.log(`\n✅ Load test completed in ${duration}s`);
  console.log('Check the results above for performance metrics.');
}
