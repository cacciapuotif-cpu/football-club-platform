# k6 Load Testing Suite

Comprehensive load testing for the Football Club Platform.

## 📋 Test Types

### 1. Smoke Test (`smoke.js`)
**Purpose**: Quick sanity check
**Duration**: ~30 seconds
**Users**: 5-10
**When**: After every deployment, in CI/CD

```bash
k6 run tests/k6/smoke.js
```

### 2. Load Test (`load.js`)
**Purpose**: Test normal and peak expected load
**Duration**: ~30 minutes
**Users**: 10 → 100 → 200 → 0
**When**: Weekly, before major releases

```bash
k6 run tests/k6/load.js
```

### 3. Stress Test (`stress.js`)
**Purpose**: Find system breaking point
**Duration**: ~30 minutes
**Users**: 50 → 800
**When**: Monthly, capacity planning

```bash
k6 run tests/k6/stress.js
```

### 4. Spike Test (`spike.js`)
**Purpose**: Test resilience to sudden traffic spikes
**Duration**: ~5 minutes
**Users**: 10 → 500 → 10
**When**: Before major events (match days)

```bash
k6 run tests/k6/spike.js
```

### 5. Soak Test (`soak.js`)
**Purpose**: Detect memory leaks and degradation
**Duration**: 4+ hours
**Users**: Constant 50
**When**: Before production deploy, quarterly

```bash
k6 run tests/k6/soak.js
```

## 🚀 Quick Start

### Install k6

**macOS:**
```bash
brew install k6
```

**Linux:**
```bash
sudo gpg -k
sudo gpg --no-default-keyring --keyring /usr/share/keyrings/k6-archive-keyring.gpg --keyserver hkp://keyserver.ubuntu.com:80 --recv-keys C5AD17C747E3415A3642D57D77C6C491D6AC1D69
echo "deb [signed-by=/usr/share/keyrings/k6-archive-keyring.gpg] https://dl.k6.io/deb stable main" | sudo tee /etc/apt/sources.list.d/k6.list
sudo apt-get update
sudo apt-get install k6
```

**Windows:**
```bash
choco install k6
```

### Run Tests

```bash
# Basic run
k6 run tests/k6/load.js

# Custom configuration
k6 run --vus 50 --duration 5m tests/k6/load.js

# With environment variables
k6 run -e BASE_URL=http://localhost:8000/api/v1 tests/k6/load.js

# Output to JSON
k6 run --out json=results.json tests/k6/load.js

# Output to InfluxDB (for Grafana)
k6 run --out influxdb=http://localhost:8086/k6 tests/k6/load.js
```

## 📊 Understanding Results

### Key Metrics

- **http_req_duration**: Request duration (p95, p99)
  - ✅ Good: p95 < 2s, p99 < 3s
  - ⚠️ Warning: p95 2-5s
  - ❌ Bad: p95 > 5s

- **http_req_failed**: Failed requests
  - ✅ Good: < 1%
  - ⚠️ Warning: 1-5%
  - ❌ Bad: > 5%

- **http_reqs**: Requests per second (throughput)
  - Target: > 100 req/s for 50 users

- **vus**: Virtual users (concurrent users)

### Interpreting Thresholds

```
✓ http_req_duration..............: avg=234ms  p(95)=456ms  p(99)=789ms
✓ http_req_failed................: 0.23%
✗ http_reqs......................: 45.3/s (threshold: 50/s)
```

- ✓ = Threshold passed
- ✗ = Threshold failed (investigate!)

## 🎯 Performance Targets

| Metric | Target | Acceptable | Unacceptable |
|--------|--------|------------|--------------|
| p95 Response Time | < 1s | < 2s | > 3s |
| p99 Response Time | < 2s | < 3s | > 5s |
| Error Rate | < 0.1% | < 1% | > 5% |
| Throughput | > 100 req/s | > 50 req/s | < 20 req/s |

## 🔧 Troubleshooting

### High Response Times
1. Check database query performance
2. Enable caching (Redis)
3. Add database indexes
4. Scale horizontally

### High Error Rates
1. Check application logs
2. Verify database connection pool
3. Check for rate limiting
4. Verify resource limits (CPU, memory)

### Low Throughput
1. Increase workers/threads
2. Optimize slow endpoints
3. Enable compression
4. Use CDN for static assets

## 📈 CI/CD Integration

Tests run automatically in GitHub Actions:

```yaml
# .github/workflows/ci.yml
- name: Run k6 smoke test
  run: |
    k6 run tests/k6/smoke.js \
      --vus 5 \
      --duration 20s \
      -e BASE_URL=http://127.0.0.1:8000/api/v1
```

## 🎓 Best Practices

1. **Start small**: Begin with smoke tests
2. **Baseline**: Record baseline metrics
3. **Gradual increase**: Ramp up load gradually
4. **Monitor**: Watch system metrics (CPU, memory, disk)
5. **Iterate**: Test → Optimize → Test again
6. **Document**: Record findings and improvements

## 📚 Resources

- [k6 Documentation](https://k6.io/docs/)
- [k6 Examples](https://k6.io/docs/examples/)
- [Performance Testing Guide](https://k6.io/docs/testing-guides/)
