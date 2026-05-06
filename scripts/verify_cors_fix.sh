#!/bin/bash

# Verification script for CORS fix
# This script verifies that:
# 1. Backend API is running
# 2. CORS preflight requests work
# 3. Registration endpoint is accessible from frontend origin

set -e

echo "=========================================="
echo "CORS Fix Verification Script"
echo "=========================================="
echo ""

# Check if API is running
echo "1. Checking if API is running..."
if curl -f -s http://localhost:8000/health > /dev/null; then
    echo "   ✅ API is running on port 8000"
else
    echo "   ❌ API is not running on port 8000"
    exit 1
fi
echo ""

# Test CORS preflight for registration
echo "2. Testing CORS preflight for /auth/register..."
CORS_HEADERS=$(curl -s -I -X OPTIONS http://localhost:8000/auth/register \
    -H "Origin: http://localhost:3000" \
    -H "Access-Control-Request-Method: POST" \
    -H "Access-Control-Request-Headers: content-type")

if echo "$CORS_HEADERS" | grep -q "access-control-allow-origin: http://localhost:3000"; then
    echo "   ✅ CORS allow-origin header present for localhost:3000"
else
    echo "   ❌ CORS allow-origin header missing"
    echo "$CORS_HEADERS"
    exit 1
fi

if echo "$CORS_HEADERS" | grep -q "access-control-allow-credentials: true"; then
    echo "   ✅ CORS allow-credentials header present"
else
    echo "   ❌ CORS allow-credentials header missing"
    exit 1
fi

if echo "$CORS_HEADERS" | grep -q "access-control-allow-methods:.*POST"; then
    echo "   ✅ CORS allow-methods includes POST"
else
    echo "   ❌ CORS allow-methods doesn't include POST"
    exit 1
fi
echo ""

# Test CORS preflight with 127.0.0.1
echo "3. Testing CORS preflight with 127.0.0.1..."
CORS_HEADERS_127=$(curl -s -I -X OPTIONS http://localhost:8000/auth/register \
    -H "Origin: http://127.0.0.1:3000" \
    -H "Access-Control-Request-Method: POST")

if echo "$CORS_HEADERS_127" | grep -q "access-control-allow-origin: http://127.0.0.1:3000"; then
    echo "   ✅ CORS works with 127.0.0.1:3000"
else
    echo "   ❌ CORS doesn't work with 127.0.0.1:3000"
    exit 1
fi
echo ""

# Test CORS on login endpoint
echo "4. Testing CORS on /auth/jwt/login..."
LOGIN_CORS=$(curl -s -I -X OPTIONS http://localhost:8000/auth/jwt/login \
    -H "Origin: http://localhost:3000" \
    -H "Access-Control-Request-Method: POST")

if echo "$LOGIN_CORS" | grep -q "access-control-allow-origin: http://localhost:3000"; then
    echo "   ✅ CORS works on login endpoint"
else
    echo "   ❌ CORS doesn't work on login endpoint"
    exit 1
fi
echo ""

echo "=========================================="
echo "✅ All CORS verification checks passed!"
echo "=========================================="
echo ""
echo "The registration page should now work at:"
echo "http://localhost:3000/auth/register"
echo ""
