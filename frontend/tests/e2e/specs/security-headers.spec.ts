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
