# Step-by-Step Login Test - EXACT Instructions

Follow these steps **EXACTLY** and tell me at which step it fails.

---

## ✅ Pre-Test Verification

Run these commands to confirm the system is ready:

```bash
# 1. Check Next.js is running on port 3000
ps aux | grep "next-server" | grep -v grep
# Expected: Should show ONE process

# 2. Test signin page loads
curl -s -o /dev/null -w "%{http_code}" http://localhost:3000/auth/signin
# Expected: 200

# 3. Test backend auth
curl -s -X POST http://localhost:8000/auth/jwt/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=sergio.gaspar@innovation-ways.com&password=Jobe.4ever.123" | jq .
# Expected: Should return user data with id, email, role
```

---

## 📋 Step-by-Step Browser Test

### Step 1: Open Browser
1. **Close ALL browser tabs and windows**
2. **Open a NEW incognito/private window**
3. **Open DevTools (press F12)**
4. **Go to Console tab** - keep this open to see any errors

**❓ Question**: Do you see any RED errors in the console at this point?
- If YES: Copy the error message and send it to me
- If NO: Continue to Step 2

---

### Step 2: Navigate to Signin Page
1. **In the address bar, type**: `http://localhost:3000/auth/signin`
2. **Press Enter**
3. **Wait for page to load completely**

**Expected Result**:
- URL should be: `http://localhost:3000/auth/signin`
- Page should show:
  - "Welcome back" heading
  - Email input field
  - Password input field
  - "Sign in" button

**❓ Questions**:
1. What URL do you see in the address bar? ____________
2. Do you see the signin form with email/password fields? YES / NO
3. Any RED errors in console? YES / NO (if yes, copy them)

---

### Step 3: Fill in Credentials
1. **Click in the Email field**
2. **Type EXACTLY**: `sergio.gaspar@innovation-ways.com`
3. **Click in the Password field**
4. **Type EXACTLY**: `Jobe.4ever.123`

**❓ Questions**:
1. Email field shows the email? YES / NO
2. Password field shows dots/asterisks? YES / NO

---

### Step 4: Submit Form
1. **Click the "Sign in" button** (NOT the Google button, the bottom blue button)
2. **Watch the Console tab for any messages**
3. **Watch the address bar for URL changes**

**Expected Sequence**:
1. Button shows "Signing in..." with spinner (brief)
2. URL changes to: `http://localhost:3000/dashboard`
3. Dashboard page loads

**❓ Questions**:
1. Did the button text change to "Signing in..."? YES / NO
2. What happened after clicking? (choose one):
   - [ ] A. Nothing happened, still on signin page
   - [ ] B. Got an error message on the page
   - [ ] C. URL changed but then changed back
   - [ ] D. Redirected to different URL
   - [ ] E. Other: ___________

3. What URL are you at NOW? ____________

4. Console messages after clicking "Sign in":
   ```
   (Copy any messages that appear here)
   ```

5. Network tab activity:
   - Open DevTools → Network tab
   - Click "Sign in" again
   - Look for a request to `/api/auth/callback/credentials`
   - What status code did it return? _____ (200, 401, 404, etc.)
   - What was the response? (click on the request → Response tab)
   ```
   (Copy response here)
   ```

---

### Step 5: Check Session Manually
1. **In address bar, type**: `http://localhost:3000/api/auth/session`
2. **Press Enter**

**Expected Result**:
```json
{
  "user": {
    "id": "92",
    "email": "sergio.gaspar@innovation-ways.com",
    "role": "admin"
  },
  "expires": "..."
}
```

**❓ Questions**:
1. What do you see on the page?
```
(Copy the entire response)
```

2. If it shows `{}` (empty object), the login didn't work
3. If it shows user data, the login DID work but redirect failed

---

### Step 6: Try Dashboard Directly
1. **In address bar, type**: `http://localhost:3000/dashboard`
2. **Press Enter**

**❓ Questions**:
1. What URL did you end up at? ____________
2. What do you see on the page?
   - [ ] Dashboard content
   - [ ] Signin page
   - [ ] Error page
   - [ ] Blank page
   - [ ] Other: ___________

---

## 🔍 Diagnostic Information Needed

Please run these commands and send me the output:

```bash
# 1. Check cookies are working
curl -v -c /tmp/test_cookies.txt http://localhost:3000/api/auth/csrf 2>&1 | grep -i "set-cookie"

# 2. Check current Next.js port
ss -tlnp | grep node

# 3. Check for JavaScript errors in build
tail -50 /tmp/nextjs_debug.log | grep -i "error"
```

---

## 📊 Summary

Fill this out and send to me:

**System Status**:
- Next.js running? YES / NO
- Port 3000 active? YES / NO
- Backend responding? YES / NO

**Browser Test**:
- Signin page loads? YES / NO
- Form fields work? YES / NO
- Sign in button clickable? YES / NO
- What happens after clicking Sign in? ___________
- Final URL after signin attempt? ___________
- Session API shows user data? YES / NO / EMPTY

**Console Errors**:
```
(Paste any RED errors from browser console here)
```

**Network Request Details**:
```
POST /api/auth/callback/credentials
Status: _____
Response: _____
```

---

## 🎯 Next Steps Based on Results

**If signin button does nothing**: JavaScript error, check console
**If redirected back to signin**: Session not created, check Network tab
**If redirected to root (/)**: Wrong redirect logic, check signin page code
**If session API returns `{}`**: Login failed, check credentials or backend
**If session API returns user data**: Login worked, redirect failed

---

**Please complete this form and send me the results so I can pinpoint the exact issue.**
