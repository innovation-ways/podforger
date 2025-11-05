#!/bin/bash
# DD-16 Deployment Verification Script
#
# This script verifies that the TTS service deployment is healthy and functional.
# Run after docker-compose up to ensure all components are working correctly.

set -e

echo "======================================"
echo "DD-16 Deployment Verification"
echo "======================================"
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
TTS_API_URL="${TTS_API_URL:-http://localhost:5000}"
MAX_RETRIES=3
RETRY_DELAY=2

# Check counter
CHECKS_PASSED=0
CHECKS_FAILED=0

# Helper functions
check_pass() {
    echo -e "${GREEN}✓${NC} $1"
    ((CHECKS_PASSED++))
}

check_fail() {
    echo -e "${RED}✗${NC} $1"
    ((CHECKS_FAILED++))
}

check_warn() {
    echo -e "${YELLOW}⚠${NC} $1"
}

# ============================================================================
# Check 1: Docker containers running
# ============================================================================
echo "Check 1: Docker Containers"
echo "--------------------------"

if docker ps | grep -q "podforger-tts-api"; then
    check_pass "TTS API container running"
else
    check_fail "TTS API container not running"
fi

if docker ps | grep -q "podforger-tts-worker"; then
    check_pass "TTS Worker container running"
else
    check_fail "TTS Worker container not running"
fi

echo ""

# ============================================================================
# Check 2: Container health status
# ============================================================================
echo "Check 2: Container Health"
echo "-------------------------"

API_HEALTH=$(docker inspect --format='{{.State.Health.Status}}' podforger-tts-api 2>/dev/null || echo "unknown")
if [ "$API_HEALTH" = "healthy" ]; then
    check_pass "TTS API health check: healthy"
elif [ "$API_HEALTH" = "starting" ]; then
    check_warn "TTS API health check: starting (wait 60s for initialization)"
else
    check_fail "TTS API health check: $API_HEALTH"
fi

WORKER_HEALTH=$(docker inspect --format='{{.State.Health.Status}}' podforger-tts-worker 2>/dev/null || echo "unknown")
if [ "$WORKER_HEALTH" = "healthy" ]; then
    check_pass "TTS Worker health check: healthy"
elif [ "$WORKER_HEALTH" = "starting" ]; then
    check_warn "TTS Worker health check: starting (wait 60s for initialization)"
else
    check_fail "TTS Worker health check: $WORKER_HEALTH"
fi

echo ""

# ============================================================================
# Check 3: API endpoint accessibility
# ============================================================================
echo "Check 3: API Endpoints"
echo "----------------------"

# Health endpoint
if curl -f -s "${TTS_API_URL}/health" > /dev/null 2>&1; then
    check_pass "API health endpoint accessible"
else
    check_fail "API health endpoint not accessible"
fi

# OpenAPI docs
if curl -f -s "${TTS_API_URL}/docs" > /dev/null 2>&1; then
    check_pass "API documentation accessible (${TTS_API_URL}/docs)"
else
    check_warn "API documentation not accessible"
fi

echo ""

# ============================================================================
# Check 4: Database connection
# ============================================================================
echo "Check 4: Database Connection"
echo "----------------------------"

# Check if DATABASE_URL is set
if docker exec podforger-tts-api printenv DATABASE_URL > /dev/null 2>&1; then
    check_pass "DATABASE_URL environment variable set"

    # Try to query tts_jobs table
    if docker exec podforger-tts-api python -c "
import os
import psycopg2
try:
    conn = psycopg2.connect(os.getenv('DATABASE_URL').replace('+asyncpg', ''))
    cur = conn.cursor()
    cur.execute('SELECT COUNT(*) FROM tts_jobs')
    count = cur.fetchone()[0]
    print(f'tts_jobs table accessible ({count} jobs)')
    cur.close()
    conn.close()
except Exception as e:
    print(f'Database error: {e}')
    exit(1)
" 2>/dev/null; then
        check_pass "Database connection successful"
    else
        check_fail "Database connection failed"
    fi
else
    check_fail "DATABASE_URL not set"
fi

echo ""

# ============================================================================
# Check 5: GPU accessibility
# ============================================================================
echo "Check 5: GPU Access"
echo "-------------------"

if docker exec podforger-tts-worker nvidia-smi > /dev/null 2>&1; then
    check_pass "NVIDIA GPU accessible"

    # Show GPU info
    GPU_INFO=$(docker exec podforger-tts-worker nvidia-smi --query-gpu=name,memory.total --format=csv,noheader)
    echo "  GPU: $GPU_INFO"
else
    check_fail "NVIDIA GPU not accessible"
fi

echo ""

# ============================================================================
# Check 6: VibeVoice models
# ============================================================================
echo "Check 6: VibeVoice Models"
echo "-------------------------"

if docker exec podforger-tts-worker test -f /models/vibevoice-1.5b/config.json; then
    check_pass "VibeVoice config.json found"
else
    check_fail "VibeVoice config.json not found"
fi

if docker exec podforger-tts-worker test -f /models/vibevoice-1.5b/model.safetensors.index.json; then
    check_pass "VibeVoice model files found"
else
    check_fail "VibeVoice model files not found"
fi

echo ""

# ============================================================================
# Check 7: Voice samples
# ============================================================================
echo "Check 7: Voice Samples"
echo "----------------------"

VOICE_COUNT=$(docker exec podforger-tts-worker find /voices -name "*.wav" 2>/dev/null | wc -l)
if [ "$VOICE_COUNT" -gt 0 ]; then
    check_pass "Voice samples found (${VOICE_COUNT} files)"
else
    check_fail "No voice samples found in /voices"
fi

echo ""

# ============================================================================
# Check 8: Output directory
# ============================================================================
echo "Check 8: Output Directory"
echo "-------------------------"

if docker exec podforger-tts-api test -d /output; then
    check_pass "Output directory exists"

    # Check write permissions
    if docker exec podforger-tts-api touch /output/.test_write 2>/dev/null; then
        check_pass "Output directory writable"
        docker exec podforger-tts-api rm /output/.test_write 2>/dev/null
    else
        check_fail "Output directory not writable"
    fi
else
    check_fail "Output directory not mounted"
fi

echo ""

# ============================================================================
# Check 9: Environment variables
# ============================================================================
echo "Check 9: Environment Variables"
echo "-------------------------------"

# Worker specific vars
if docker exec podforger-tts-worker printenv POLL_INTERVAL_SECONDS > /dev/null 2>&1; then
    POLL_INTERVAL=$(docker exec podforger-tts-worker printenv POLL_INTERVAL_SECONDS)
    check_pass "POLL_INTERVAL_SECONDS set (${POLL_INTERVAL}s)"
else
    check_warn "POLL_INTERVAL_SECONDS not set (using default)"
fi

if docker exec podforger-tts-worker printenv MAX_RETRIES > /dev/null 2>&1; then
    MAX_RETRIES=$(docker exec podforger-tts-worker printenv MAX_RETRIES)
    check_pass "MAX_RETRIES set ($MAX_RETRIES)"
else
    check_warn "MAX_RETRIES not set (using default)"
fi

echo ""

# ============================================================================
# Check 10: Container logs
# ============================================================================
echo "Check 10: Recent Logs"
echo "---------------------"

# Check for errors in recent logs
API_ERRORS=$(docker logs --tail=50 podforger-tts-api 2>&1 | grep -i "error" | wc -l)
if [ "$API_ERRORS" -eq 0 ]; then
    check_pass "No recent errors in API logs"
else
    check_warn "Found $API_ERRORS error(s) in recent API logs"
fi

WORKER_ERRORS=$(docker logs --tail=50 podforger-tts-worker 2>&1 | grep -i "error" | wc -l)
if [ "$WORKER_ERRORS" -eq 0 ]; then
    check_pass "No recent errors in Worker logs"
else
    check_warn "Found $WORKER_ERRORS error(s) in recent Worker logs"
fi

echo ""

# ============================================================================
# Summary
# ============================================================================
echo "======================================"
echo "Verification Summary"
echo "======================================"
echo -e "Checks Passed: ${GREEN}$CHECKS_PASSED${NC}"
echo -e "Checks Failed: ${RED}$CHECKS_FAILED${NC}"
echo ""

if [ $CHECKS_FAILED -eq 0 ]; then
    echo -e "${GREEN}✓ All checks passed! Deployment is healthy.${NC}"
    echo ""
    echo "Next steps:"
    echo "  1. Run end-to-end test:"
    echo "     python scripts/test_tts_service.py --test end-to-end"
    echo ""
    echo "  2. Submit a test job:"
    echo "     python scripts/test_tts_service.py --test submit"
    echo ""
    echo "  3. Monitor logs:"
    echo "     docker logs -f podforger-tts-worker"
    exit 0
else
    echo -e "${RED}✗ $CHECKS_FAILED check(s) failed. Please review errors above.${NC}"
    echo ""
    echo "Troubleshooting:"
    echo "  - Check logs: docker logs podforger-tts-api"
    echo "  - Verify environment: cat tts_service/.env"
    echo "  - See docs/DD-16-TESTING-AND-DEPLOYMENT.md"
    exit 1
fi
