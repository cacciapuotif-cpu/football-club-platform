import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  stages: [
    { duration: '10s', target: 5 },  // Ramp up
    { duration: '30s', target: 10 },  // Stay at 10 users
    { duration: '10s', target: 0 },   // Ramp down
  ],
  thresholds: {
    http_req_duration: ['p(95)<400'], // 95% of requests must complete below 400ms
    http_req_failed: ['rate<0.01'],   // Error rate must be less than 1%
  },
};

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';

// You need to provide a valid player ID
const PLAYER_ID = __ENV.PLAYER_ID || '00000000-0000-0000-0000-000000000001';

export default function () {
  // Test /ml/model-card
  const modelCardRes = http.get(`${BASE_URL}/ml/model-card`);
  check(modelCardRes, {
    'model-card status is 200': (r) => r.status === 200,
    'model-card has framework': (r) => JSON.parse(r.body).framework !== undefined,
    'model-card response time < 400ms': (r) => r.timings.duration < 400,
  });

  sleep(1);

  // Test /ml/progress
  const progressRes = http.get(
    `${BASE_URL}/ml/progress?playerId=${PLAYER_ID}&windows=30,60,90`
  );
  check(progressRes, {
    'progress status is 200': (r) => r.status === 200,
    'progress has windows': (r) => {
      const body = JSON.parse(r.body);
      return body.windows && body.windows.length > 0;
    },
    'progress response time < 400ms': (r) => r.timings.duration < 400,
  });

  sleep(1);

  // Test /ml/predict
  const predictRes = http.get(`${BASE_URL}/ml/predict?playerId=${PLAYER_ID}`);
  check(predictRes, {
    'predict status is 200': (r) => r.status === 200,
    'predict has progress scores': (r) => {
      const body = JSON.parse(r.body);
      return body.progress_score_30d !== undefined;
    },
    'predict response time < 400ms': (r) => r.timings.duration < 400,
  });

  sleep(1);
}

export function handleSummary(data) {
  return {
    'stdout': JSON.stringify(data, null, 2),
  };
}

