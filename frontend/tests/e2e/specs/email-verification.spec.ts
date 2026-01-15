import { test, expect, factories, createTestUser } from "../fixtures";

test.describe("Email Verification Flow", () => {
  test("should show verification banner for unverified users", async ({ page, db, setupMocks }) => {
    await setupMocks();

    // Create an unverified user
    const baseEmail = factories.uniqueEmail();
    const password = "password123";
    const user = await db.createUnverifiedUser(baseEmail, password, {
      firstName: "Test",
      lastName: "User",
      tier: "free",
    });

    // Login as unverified user
    await page.goto("/auth/signin");
    await page.locator("#email").fill(user.email);
    await page.locator("#password").fill(password);
    await Promise.all([
      page.waitForURL(/dashboard/, { timeout: 15000 }),
      page.getByRole("button", { name: /sign in/i }).click(),
    ]);

    // Verify banner appears with warning styling
    await expect(
      page.getByText("Please verify your email address")
    ).toBeVisible({ timeout: 10000 });

    // Verify resend button is present
    await expect(
      page.getByRole("button", { name: /Resend email/i })
    ).toBeVisible();
  });

  test("should allow dismissing verification banner", async ({ page, db, setupMocks }) => {
    await setupMocks();

    // Create an unverified user
    const baseEmail = factories.uniqueEmail();
    const password = "password123";
    const user = await db.createUnverifiedUser(baseEmail, password, {
      firstName: "Test",
      lastName: "User",
      tier: "free",
    });

    // Login as unverified user
    await page.goto("/auth/signin");
    await page.locator("#email").fill(user.email);
    await page.locator("#password").fill(password);
    await Promise.all([
      page.waitForURL(/dashboard/, { timeout: 15000 }),
      page.getByRole("button", { name: /sign in/i }).click(),
    ]);

    // Verify banner is visible
    const banner = page.getByText("Please verify your email address");
    await expect(banner).toBeVisible({ timeout: 10000 });

    // Click dismiss button (X button)
    const dismissButton = page.locator('button[aria-label*="Dismiss"]').or(
      page.locator('button').filter({ has: page.locator('svg.lucide-x') }).first()
    );
    await dismissButton.click();

    // Banner should be hidden
    await expect(banner).not.toBeVisible();
  });

  test("should not show verification banner for verified users", async ({ page, db, setupMocks }) => {
    await setupMocks();

    // Create a verified user using createTestUser helper
    const { email, password } = await createTestUser(db);

    // Login as verified user
    await page.goto("/auth/signin");
    await page.locator("#email").fill(email);
    await page.locator("#password").fill(password);
    await Promise.all([
      page.waitForURL(/dashboard/, { timeout: 15000 }),
      page.getByRole("button", { name: /sign in/i }).click(),
    ]);

    // Wait for dashboard to load
    await expect(page.locator("h1")).toContainText("Hello,");

    // Wait a moment for any banners to appear
    await page.waitForTimeout(1000);

    // Banner should NOT be visible for verified users
    await expect(
      page.getByText("Please verify your email address")
    ).not.toBeVisible();
  });
});

test.describe("Email Verification Page", () => {
  test("should display page and show error for missing token", async ({ page, db, setupMocks }) => {
    await setupMocks();

    // Create and login as test user first
    // (The /auth/verify route requires authentication via middleware)
    const { email, password } = await createTestUser(db);
    await page.goto("/auth/signin");
    await page.locator("#email").fill(email);
    await page.locator("#password").fill(password);
    await Promise.all([
      page.waitForURL(/dashboard/, { timeout: 15000 }),
      page.getByRole("button", { name: /sign in/i }).click(),
    ]);

    // Now navigate to verify page without token (while authenticated)
    await page.goto("/auth/verify");

    // Wait for the Suspense to resolve and client hydration to complete
    // The page starts with "Loading..." or "Verifying..." (Suspense), then shows error

    // Wait for the error state to be set (no token = error)
    // The page should show "Verification Failed" heading after useEffect runs
    await expect(
      page.getByText("Verification Failed")
    ).toBeVisible({ timeout: 15000 });

    // Should also show the explanation text
    await expect(
      page.getByText(/invalid|expired/i)
    ).toBeVisible();

    // Should show the "Go to Dashboard" button
    await expect(
      page.getByRole("button", { name: /dashboard/i })
    ).toBeVisible();
  });
});
