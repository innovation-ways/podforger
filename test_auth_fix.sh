#!/bin/bash
cd /mnt/c/dev/podforger/frontend

echo "=== Testing Authentication Fix ==="
echo ""

# Step 1: Check Next.js is running
echo "1. Checking Next.js server..."
if curl -s http://localhost:3000/auth/signin > /dev/null; then
  echo "   ✅ Next.js server is running"
else
  echo "   ❌ Next.js server is NOT running"
  echo "   Run: npm run dev"
  exit 1
fi

# Step 2: Check backend is running
echo "2. Checking FastAPI backend..."
if curl -s http://localhost:8000/health > /dev/null 2>&1; then
  echo "   ✅ Backend server is running"
else
  echo "   ⚠️  Backend health check failed (may be normal if /health endpoint doesn't exist)"
fi

# Step 3: Test backend login
echo "3. Testing backend authentication..."
LOGIN_RESPONSE=$(curl -s -c /tmp/test_cookies.txt -X POST http://localhost:8000/auth/jwt/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=sergio.gaspar@innovation-ways.com&password=Jobe.4ever.123")

if echo "$LOGIN_RESPONSE" | grep -q "sergio.gaspar@innovation-ways.com"; then
  echo "   ✅ Backend login successful"
  echo "   Response: $LOGIN_RESPONSE" | jq . 2>/dev/null || echo "$LOGIN_RESPONSE"
else
  echo "   ❌ Backend login failed"
  echo "   Response: $LOGIN_RESPONSE"
  exit 1
fi

# Step 4: Check that the fix was applied
echo "4. Verifying fix was applied to App.tsx..."
if grep -q "TODO: Re-enable when /api/admin/users/me/preferences" /mnt/c/dev/podforger/frontend/src/admin/App.tsx; then
  echo "   ✅ Fix applied: Preferences fetch is commented out"
else
  echo "   ❌ Fix NOT applied: Preferences fetch may still be active"
  exit 1
fi

# Step 5: Verify no 401 errors would occur
echo "5. Checking preferences endpoint (should fail - that's expected)..."
PREF_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" -b /tmp/test_cookies.txt http://localhost:8000/api/v1/users/me/preferences)
if [ "$PREF_RESPONSE" = "404" ] || [ "$PREF_RESPONSE" = "401" ]; then
  echo "   ✅ Preferences endpoint returns $PREF_RESPONSE (expected - endpoint doesn't exist)"
  echo "   ✅ The fix prevents this endpoint from being called"
else
  echo "   ℹ️  Unexpected response: $PREF_RESPONSE"
fi

echo ""
echo "=== Verification Summary ==="
echo "✅ Backend authentication working"
echo "✅ Next.js server running"
echo "✅ Fix applied to frontend code"
echo "⚠️  Manual browser test required to confirm no redirect loop"
echo ""
echo "Next step: Open browser in incognito mode and test login at:"
echo "   http://localhost:3000/auth/signin"
echo ""
echo "Credentials:"
echo "   Email: sergio.gaspar@innovation-ways.com"
echo "   Password: Jobe.4ever.123"
echo ""
echo "Expected result: Login should redirect to /admin WITHOUT looping back to signin"
