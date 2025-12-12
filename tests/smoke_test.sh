#!/bin/bash
#
# Simple Smoke Test Script
# Alternative to k6 for quick API health checks
#

set -e

BASE_URL="${1:-http://localhost:8000}"
API_URL="${BASE_URL}/api/v1"

echo "=================================================="
echo "🧪 Running Smoke Tests"
echo "=================================================="
echo "Base URL: $BASE_URL"
echo "API URL: $API_URL"
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Test counter
PASSED=0
FAILED=0

# Test function
test_endpoint() {
    local name="$1"
    local url="$2"
    local expected_status="${3:-200}"

    echo -n "Testing $name... "

    response=$(curl -s -w "\n%{http_code}" "$url")
    status=$(echo "$response" | tail -n1)
    body=$(echo "$response" | sed '$d')

    if [ "$status" -eq "$expected_status" ]; then
        echo -e "${GREEN}✓ PASS${NC} (HTTP $status)"
        ((PASSED++))
        return 0
    else
        echo -e "${RED}✗ FAIL${NC} (HTTP $status, expected $expected_status)"
        echo "Response: $body"
        ((FAILED++))
        return 1
    fi
}

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Health Checks"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

test_endpoint "Health endpoint" "${BASE_URL}/healthz" 200
test_endpoint "Readiness endpoint" "${BASE_URL}/readyz" 200
test_endpoint "Metrics endpoint" "${BASE_URL}/metrics" 200

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "API Endpoints"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

test_endpoint "Players list" "${API_URL}/players?limit=5" 200
test_endpoint "Teams list" "${API_URL}/teams" 200
test_endpoint "Sessions list" "${API_URL}/sessions?limit=5" 200
test_endpoint "Wellness list" "${API_URL}/wellness" 200

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Performance Tests (Response Time)"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Test response time
for endpoint in "players" "sessions" "wellness"; do
    url="${API_URL}/${endpoint}?limit=10"
    echo -n "Testing $endpoint response time... "

    start_time=$(date +%s%3N)
    status=$(curl -s -o /dev/null -w "%{http_code}" "$url")
    end_time=$(date +%s%3N)

    response_time=$((end_time - start_time))

    if [ "$status" -eq 200 ]; then
        if [ "$response_time" -lt 2000 ]; then
            echo -e "${GREEN}✓ ${response_time}ms${NC}"
            ((PASSED++))
        else
            echo -e "${RED}⚠ ${response_time}ms (slow)${NC}"
            ((FAILED++))
        fi
    else
        echo -e "${RED}✗ HTTP $status${NC}"
        ((FAILED++))
    fi
done

echo ""
echo "=================================================="
echo "Summary"
echo "=================================================="
echo -e "Passed: ${GREEN}$PASSED${NC}"
echo -e "Failed: ${RED}$FAILED${NC}"
echo "=================================================="

if [ "$FAILED" -eq 0 ]; then
    echo -e "${GREEN}✅ All tests passed!${NC}"
    exit 0
else
    echo -e "${RED}❌ Some tests failed!${NC}"
    exit 1
fi
