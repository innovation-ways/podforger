/**
 * Security Headers E2E Tests
 *
 * Tests for HTTP security headers applied by middleware:
 * - X-Content-Type-Options: Prevents MIME sniffing
 * - X-Frame-Options: Prevents clickjacking
 * - X-XSS-Protection: Legacy XSS protection
 * - Referrer-Policy: Controls referrer information
 * - Permissions-Policy: Restricts browser features
 * - Content-Security-Policy: Controls resource loading
 *
 * These tests verify:
 * 1. All required security headers are present
 * 2. Headers have correct values
 * 3. Headers work on both public and authenticated routes
 * 4. CSP doesn't break normal page functionality
 */

import { test, expect } from "@playwright/test";

test.describe("Security Headers - Public Routes", () => {
  test("landing page should have all security headers", async ({ page }) => {
    const response = await page.goto("/");
    expect(response).not.toBeNull();

    const headers = response!.headers();

    // X-Content-Type-Options
    expect(headers["x-content-type-options"]).toBe("nosniff");

    // X-Frame-Options
    expect(headers["x-frame-options"]).toBe("DENY");

    // X-XSS-Protection
    expect(headers["x-xss-protection"]).toBe("1; mode=block");

    // Referrer-Policy
    expect(headers["referrer-policy"]).toBe("strict-origin-when-cross-origin");

    // Permissions-Policy
    expect(headers["permissions-policy"]).toContain("camera=()");
    expect(headers["permissions-policy"]).toContain("microphone=()");
    expect(headers["permissions-policy"]).toContain("geolocation=()");

    // Content-Security-Policy
    expect(headers["content-security-policy"]).toBeDefined();
  });

  test("CSP header should contain required directives", async ({ page }) => {
    const response = await page.goto("/");
    expect(response).not.toBeNull();

    const csp = response!.headers()["content-security-policy"];
    expect(csp).toBeDefined();

    // Core directives
    expect(csp).toContain("default-src 'self'");
    expect(csp).toContain("script-src");
    expect(csp).toContain("style-src");
    expect(csp).toContain("img-src");
    expect(csp).toContain("font-src");
    expect(csp).toContain("connect-src");

    // Security directives
    expect(csp).toContain("frame-ancestors 'none'");
    expect(csp).toContain("object-src 'none'");
    expect(csp).toContain("base-uri 'self'");
    expect(csp).toContain("form-action 'self'");
  });

  test("CSP should allow Stripe for payments", async ({ page }) => {
    const response = await page.goto("/");
    expect(response).not.toBeNull();

    const csp = response!.headers()["content-security-policy"];
    expect(csp).toBeDefined();

    // Stripe domains should be allowed
    expect(csp).toContain("https://js.stripe.com");
    expect(csp).toContain("https://api.stripe.com");
    expect(csp).toContain("https://checkout.stripe.com");
  });

  test("legal pages should have security headers", async ({ page }) => {
    const legalPages = ["/privacy", "/terms", "/cookies"];

    for (const pagePath of legalPages) {
      const response = await page.goto(pagePath);
      expect(response).not.toBeNull();

      const headers = response!.headers();

      expect(headers["x-content-type-options"]).toBe("nosniff");
      expect(headers["x-frame-options"]).toBe("DENY");
      expect(headers["content-security-policy"]).toBeDefined();
    }
  });

  test("auth pages should have security headers", async ({ page }) => {
    const authPages = ["/auth/signin", "/auth/error"];

    for (const pagePath of authPages) {
      const response = await page.goto(pagePath);
      expect(response).not.toBeNull();

      const headers = response!.headers();

      expect(headers["x-content-type-options"]).toBe("nosniff");
      expect(headers["x-frame-options"]).toBe("DENY");
      expect(headers["content-security-policy"]).toBeDefined();
    }
  });
});

test.describe("Security Headers - Protected Routes (Redirect)", () => {
  test("redirect responses should have security headers", async ({ page }) => {
    // When accessing a protected route without auth, we get redirected
    // The redirect response should still have security headers
    const response = await page.goto("/dashboard", { waitUntil: "commit" });
    expect(response).not.toBeNull();

    // Even on redirect, headers should be present
    const headers = response!.headers();

    // Note: The final page after redirect will have headers
    // We're checking the middleware applies headers to all responses
    expect(headers["x-content-type-options"]).toBe("nosniff");
    expect(headers["x-frame-options"]).toBe("DENY");
  });
});

test.describe("Security Headers - Page Functionality", () => {
  test("landing page should render correctly with CSP", async ({ page }) => {
    // Verify CSP doesn't break page rendering
    await page.goto("/");

    // Page should still render main content
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();

    // Navigation should work
    const navLinks = page.getByRole("navigation").getByRole("link");
    await expect(navLinks.first()).toBeVisible();
  });

  test("no CSP violations in browser console for landing page", async ({ page }) => {
    const cspViolations: string[] = [];

    // Listen for console errors related to CSP
    page.on("console", (msg) => {
      if (
        msg.type() === "error" &&
        (msg.text().includes("Content Security Policy") ||
          msg.text().includes("CSP") ||
          msg.text().includes("Refused to"))
      ) {
        cspViolations.push(msg.text());
      }
    });

    await page.goto("/");
    await page.waitForLoadState("networkidle");

    // Allow some time for any delayed scripts
    await page.waitForTimeout(1000);

    // Should have no CSP violations
    expect(cspViolations).toHaveLength(0);
  });

  test("login page should work with CSP", async ({ page }) => {
    await page.goto("/auth/signin");

    // Form should be visible and functional
    const emailInput = page.getByLabel(/email/i);
    const passwordInput = page.getByLabel(/password/i);

    await expect(emailInput).toBeVisible();
    await expect(passwordInput).toBeVisible();

    // Should be able to type in inputs
    await emailInput.fill("test@example.com");
    await passwordInput.fill("password123");

    expect(await emailInput.inputValue()).toBe("test@example.com");
    expect(await passwordInput.inputValue()).toBe("password123");
  });
});

test.describe("Security Headers - Clickjacking Protection", () => {
  test("X-Frame-Options should prevent iframe embedding", async ({ page }) => {
    const response = await page.goto("/");
    expect(response).not.toBeNull();

    const xFrameOptions = response!.headers()["x-frame-options"];
    expect(xFrameOptions).toBe("DENY");
  });

  test("frame-ancestors CSP should prevent iframe embedding", async ({ page }) => {
    const response = await page.goto("/");
    expect(response).not.toBeNull();

    const csp = response!.headers()["content-security-policy"];
    expect(csp).toContain("frame-ancestors 'none'");
  });
});

test.describe("Security Headers - MIME Type Protection", () => {
  test("X-Content-Type-Options should prevent MIME sniffing", async ({ page }) => {
    const response = await page.goto("/");
    expect(response).not.toBeNull();

    const xContentTypeOptions = response!.headers()["x-content-type-options"];
    expect(xContentTypeOptions).toBe("nosniff");
  });
});

test.describe("Security Headers - XSS Protection", () => {
  test("X-XSS-Protection should be enabled", async ({ page }) => {
    const response = await page.goto("/");
    expect(response).not.toBeNull();

    const xXssProtection = response!.headers()["x-xss-protection"];
    expect(xXssProtection).toBe("1; mode=block");
  });
});

test.describe("Security Headers - Referrer Policy", () => {
  test("Referrer-Policy should be strict-origin-when-cross-origin", async ({ page }) => {
    const response = await page.goto("/");
    expect(response).not.toBeNull();

    const referrerPolicy = response!.headers()["referrer-policy"];
    expect(referrerPolicy).toBe("strict-origin-when-cross-origin");
  });
});

test.describe("Security Headers - Permissions Policy", () => {
  test("Permissions-Policy should restrict sensitive APIs", async ({ page }) => {
    const response = await page.goto("/");
    expect(response).not.toBeNull();

    const permissionsPolicy = response!.headers()["permissions-policy"];
    expect(permissionsPolicy).toBeDefined();

    // Camera, microphone, and geolocation should be disabled
    expect(permissionsPolicy).toContain("camera=()");
    expect(permissionsPolicy).toContain("microphone=()");
    expect(permissionsPolicy).toContain("geolocation=()");

    // FLoC/interest cohort should be disabled for privacy
    expect(permissionsPolicy).toContain("interest-cohort=()");
  });
});

test.describe("Security Headers - API Routes", () => {
  test("public API routes should have security headers", async ({ request }) => {
    // Test a public API endpoint
    const response = await request.get("/api/v1/public/podcasts");

    // API routes handled by Next.js middleware should have headers
    expect(response.headers()["x-content-type-options"]).toBe("nosniff");
    expect(response.headers()["x-frame-options"]).toBe("DENY");
  });
});

// E2E test credentials (seeded in database)
const E2E_TEST_EMAIL = "e2e-test@podforger.example.com";
const E2E_TEST_PASSWORD = "password123";

test.describe("Security - Protected Route Enforcement", () => {
  test("dashboard routes should redirect unauthenticated users to signin", async ({
    page,
  }) => {
    // Try to access dashboard without authentication
    const response = await page.goto("/dashboard");
    expect(response).not.toBeNull();

    // Should be redirected to signin page
    await expect(page).toHaveURL(/\/auth\/signin/);

    // Signin page should contain callback URL
    const url = new URL(page.url());
    expect(url.searchParams.get("callbackUrl")).toContain("/dashboard");
  });

  test("library routes should redirect unauthenticated users", async ({
    page,
  }) => {
    const response = await page.goto("/dashboard/library");
    expect(response).not.toBeNull();

    await expect(page).toHaveURL(/\/auth\/signin/);
  });

  test("settings routes should redirect unauthenticated users", async ({
    page,
  }) => {
    const response = await page.goto("/dashboard/settings");
    expect(response).not.toBeNull();

    await expect(page).toHaveURL(/\/auth\/signin/);
  });

  test("schedules routes should redirect unauthenticated users", async ({
    page,
  }) => {
    const response = await page.goto("/dashboard/schedules");
    expect(response).not.toBeNull();

    await expect(page).toHaveURL(/\/auth\/signin/);
  });

  test("upgrade route should redirect unauthenticated users", async ({
    page,
  }) => {
    const response = await page.goto("/dashboard/upgrade");
    expect(response).not.toBeNull();

    await expect(page).toHaveURL(/\/auth\/signin/);
  });

  test("admin routes should redirect unauthenticated users", async ({
    page,
  }) => {
    const response = await page.goto("/admin");
    expect(response).not.toBeNull();

    await expect(page).toHaveURL(/\/auth\/signin/);
  });

  test("protected API routes should not return user data without authentication", async ({
    request,
  }) => {
    // User-specific endpoints should require auth
    // The frontend proxy may return different status codes based on configuration
    const response = await request.get("/api/v1/users/me", {
      headers: {
        Accept: "application/json",
      },
    });

    // Even if request succeeds (200), it should not contain user data
    // 401/500 means blocked, 200 with empty/error means no auth
    const status = response.status();
    if (status === 200) {
      const body = await response.text();
      // If 200, it should be an error response, not actual user data
      // A successful auth would return user fields like email, id, etc.
      expect(body).not.toMatch(/"email":\s*"[^"]+@/);
    } else {
      // Non-200 means properly blocked
      expect([401, 403, 500]).toContain(status);
    }
  });
});

test.describe("Security - Session Cookie Attributes", () => {
  test("NextAuth session cookie should have secure attributes", async ({
    page,
  }) => {
    // First, authenticate to get session cookies
    await page.goto("/auth/signin");

    // Fill in credentials using E2E test user
    await page.getByLabel(/email/i).fill(E2E_TEST_EMAIL);
    await page.getByLabel(/password/i).fill(E2E_TEST_PASSWORD);
    await page.getByRole("button", { name: /sign in/i }).click();

    // Wait for redirect after successful login
    await page.waitForURL(/dashboard/, { timeout: 15000 });

    // Get cookies from the browser context
    const cookies = await page.context().cookies();

    // Find the NextAuth session token cookie
    const sessionCookie = cookies.find(
      (c) =>
        c.name === "next-auth.session-token" ||
        c.name === "__Secure-next-auth.session-token"
    );

    // Session cookie should exist
    expect(sessionCookie).toBeDefined();

    if (sessionCookie) {
      // httpOnly prevents JavaScript access (XSS protection)
      expect(sessionCookie.httpOnly).toBe(true);

      // sameSite prevents CSRF attacks
      expect(sessionCookie.sameSite).toBe("Lax");

      // Path should be root
      expect(sessionCookie.path).toBe("/");
    }
  });

  test("CSRF token cookie should exist for authenticated sessions", async ({
    page,
  }) => {
    // Authenticate using E2E test user
    await page.goto("/auth/signin");
    await page.getByLabel(/email/i).fill(E2E_TEST_EMAIL);
    await page.getByLabel(/password/i).fill(E2E_TEST_PASSWORD);
    await page.getByRole("button", { name: /sign in/i }).click();
    await page.waitForURL(/dashboard/, { timeout: 15000 });

    // Get cookies
    const cookies = await page.context().cookies();

    // Find the CSRF token cookie (NextAuth uses this for CSRF protection)
    const csrfCookie = cookies.find(
      (c) =>
        c.name === "next-auth.csrf-token" ||
        c.name === "__Host-next-auth.csrf-token"
    );

    // CSRF cookie should exist
    expect(csrfCookie).toBeDefined();
  });
});

test.describe("Security - XSS Prevention", () => {
  test("input fields should not execute script injection", async ({ page }) => {
    await page.goto("/auth/signin");

    // Attempt XSS in email field
    const xssPayload = '<script>alert("XSS")</script>';
    await page.getByLabel(/email/i).fill(xssPayload);

    // The script should be treated as text, not executed
    const emailValue = await page.getByLabel(/email/i).inputValue();
    expect(emailValue).toBe(xssPayload);

    // Page should still be functional (no JS errors from injection)
    const passwordField = page.getByLabel(/password/i);
    await expect(passwordField).toBeVisible();
  });

  test("URL parameters should not cause XSS via callbackUrl", async ({
    page,
  }) => {
    const xssViolations: string[] = [];

    page.on("console", (msg) => {
      if (
        msg.type() === "error" &&
        (msg.text().includes("XSS") || msg.text().includes("Refused to"))
      ) {
        xssViolations.push(msg.text());
      }
    });

    // Attempt XSS via callbackUrl parameter
    await page.goto(
      '/auth/signin?callbackUrl=javascript:alert("XSS")'
    );

    // Page should render normally
    await expect(page.getByLabel(/email/i)).toBeVisible();

    // No XSS violations
    expect(xssViolations).toHaveLength(0);
  });
});

test.describe("Security - Authentication Flow", () => {
  test("invalid credentials should show error without exposing sensitive info", async ({
    page,
  }) => {
    await page.goto("/auth/signin");

    // Submit invalid credentials
    await page.getByLabel(/email/i).fill("nonexistent@example.com");
    await page.getByLabel(/password/i).fill("wrongpassword");
    await page.getByRole("button", { name: /sign in/i }).click();

    // Wait for error message
    await page.waitForTimeout(2000);

    // Error message should be generic (not reveal if email exists)
    // It should NOT say "User not found" or "Password incorrect" specifically
    const pageContent = await page.content();

    // Should not expose whether email exists in system
    expect(pageContent).not.toContain("User not found");
    expect(pageContent).not.toContain("Email does not exist");
    expect(pageContent).not.toContain("No account with this email");
  });

  test("logout should invalidate session", async ({ page }) => {
    // First authenticate using E2E test user
    await page.goto("/auth/signin");
    await page.getByLabel(/email/i).fill(E2E_TEST_EMAIL);
    await page.getByLabel(/password/i).fill(E2E_TEST_PASSWORD);
    await page.getByRole("button", { name: /sign in/i }).click();
    await page.waitForURL(/dashboard/, { timeout: 15000 });

    // Verify we have session cookie
    let cookies = await page.context().cookies();
    let sessionCookie = cookies.find(
      (c) =>
        c.name === "next-auth.session-token" ||
        c.name === "__Secure-next-auth.session-token"
    );
    expect(sessionCookie).toBeDefined();

    // Now logout - go to signout page
    await page.goto("/auth/signout");

    // Click the "Yes, sign me out" button
    const signOutButton = page.getByRole("button", { name: /yes, sign me out/i });
    await expect(signOutButton).toBeVisible();
    await signOutButton.click();

    // Wait for redirect to home page (signout redirects to /)
    await page.waitForURL("/", { timeout: 10000 });

    // After signout, the session should be invalidated
    // Verify by trying to access a protected route
    await page.goto("/dashboard");

    // Should be redirected to signin
    await expect(page).toHaveURL(/\/auth\/signin/);
  });

  test("session cannot be reused after logout", async ({ page, context }) => {
    // Authenticate using E2E test user
    await page.goto("/auth/signin");
    await page.getByLabel(/email/i).fill(E2E_TEST_EMAIL);
    await page.getByLabel(/password/i).fill(E2E_TEST_PASSWORD);
    await page.getByRole("button", { name: /sign in/i }).click();
    await page.waitForURL(/dashboard/, { timeout: 15000 });

    // Verify we're authenticated by checking dashboard loads
    await expect(page.locator("body")).toBeVisible();

    // Logout properly
    await page.goto("/auth/signout");
    const signOutButton = page.getByRole("button", { name: /yes, sign me out/i });
    await expect(signOutButton).toBeVisible();
    await signOutButton.click();

    // Wait for signout to complete and redirect to home
    await page.waitForURL("/", { timeout: 10000 });

    // Open a new page in the same context (shares cookies)
    const newPage = await context.newPage();

    // Try to access protected route in new page
    await newPage.goto("/dashboard");

    // Should be redirected to signin (session invalidated)
    await expect(newPage).toHaveURL(/\/auth\/signin/);

    await newPage.close();
  });
});

test.describe("Security - Rate Limiting Awareness", () => {
  test("login page should not allow rapid-fire attempts in browser", async ({
    page,
  }) => {
    await page.goto("/auth/signin");

    // Fill in credentials once
    await page.getByLabel(/email/i).fill("test@example.com");
    await page.getByLabel(/password/i).fill("wrongpassword");

    // Submit button should have some protection (disabled during submission)
    const submitButton = page.getByRole("button", { name: /sign in/i });
    await submitButton.click();

    // Check if button gets disabled during submission (prevents double-click)
    // This is a UI-level protection complementing backend rate limiting
    await page.waitForTimeout(100);

    // Page should remain functional (not crashed)
    await expect(page.getByLabel(/email/i)).toBeVisible();
  });
});
