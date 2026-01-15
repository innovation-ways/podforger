import { test, expect, createTestUser } from "../fixtures";

test.describe("Logout Functionality", () => {
  test("should logout successfully from signout page", async ({ page, db, setupMocks }) => {
    await setupMocks();

    // Create and login as test user
    const { email, password } = await createTestUser(db);
    await page.goto("/auth/signin");
    await page.locator("#email").fill(email);
    await page.locator("#password").fill(password);
    await Promise.all([
      page.waitForURL(/dashboard/, { timeout: 15000 }),
      page.getByRole("button", { name: /sign in/i }).click(),
    ]);

    // Verify we're logged in
    await expect(page).toHaveURL(/dashboard/);

    // Navigate to signout page
    await page.goto("/auth/signout");

    // Verify signout page elements - CardTitle is "Sign out" (exact)
    await expect(page.getByText("Sign out", { exact: true })).toBeVisible();
    await expect(page.getByText(/are you sure.*want to sign out/i)).toBeVisible();

    // Confirm signout - button is "Yes, sign me out"
    await Promise.all([
      page.waitForURL(/^http:\/\/localhost.*\/$/),  // Redirects to home page
      page.getByRole("button", { name: /yes.*sign.*out/i }).click(),
    ]);

    // Verify redirected away from dashboard
    await expect(page).not.toHaveURL(/dashboard/);
  });

  test("should cancel logout and stay logged in", async ({ page, db, setupMocks }) => {
    await setupMocks();

    // Create and login as test user
    const { email, password } = await createTestUser(db);
    await page.goto("/auth/signin");
    await page.locator("#email").fill(email);
    await page.locator("#password").fill(password);
    await Promise.all([
      page.waitForURL(/dashboard/, { timeout: 15000 }),
      page.getByRole("button", { name: /sign in/i }).click(),
    ]);

    // Navigate to signout page
    await page.goto("/auth/signout");

    // Click cancel button
    await page.getByRole("button", { name: /cancel/i }).click();

    // Should navigate away from signout page (browser back)
    // Try to access dashboard - should still be authenticated
    await page.goto("/dashboard");
    await expect(page).toHaveURL(/dashboard/);
  });

  test("should clear session and redirect to signin after logout", async ({ page, db, setupMocks }) => {
    await setupMocks();

    // Create and login as test user
    const { email, password } = await createTestUser(db);
    await page.goto("/auth/signin");
    await page.locator("#email").fill(email);
    await page.locator("#password").fill(password);
    await Promise.all([
      page.waitForURL(/dashboard/, { timeout: 15000 }),
      page.getByRole("button", { name: /sign in/i }).click(),
    ]);

    // Logout via signout page
    await page.goto("/auth/signout");
    await Promise.all([
      page.waitForURL(/auth\/signin|\/$/),
      page.getByRole("button", { name: /yes.*sign.*out/i }).click(),
    ]);

    // Try to access protected route - should redirect to signin
    await page.goto("/dashboard");
    await expect(page).toHaveURL(/auth\/signin/);
  });

  test("should use httpOnly cookies for session (not localStorage)", async ({ page, db, setupMocks }) => {
    await setupMocks();

    // Create and login as test user
    const { email, password } = await createTestUser(db);
    await page.goto("/auth/signin");
    await page.locator("#email").fill(email);
    await page.locator("#password").fill(password);
    await Promise.all([
      page.waitForURL(/dashboard/, { timeout: 15000 }),
      page.getByRole("button", { name: /sign in/i }).click(),
    ]);

    // Verify no sensitive tokens in localStorage
    // Note: nextauth.message is a non-sensitive UI message key used for toast notifications
    const localStorageTokens = await page.evaluate(() => {
      const items: string[] = [];
      const sensitivePatterns = ["token", "jwt", "access_token", "refresh_token", "session"];
      for (let i = 0; i < localStorage.length; i++) {
        const key = localStorage.key(i);
        if (key && sensitivePatterns.some(p => key.toLowerCase().includes(p))) {
          items.push(key);
        }
      }
      return items;
    });

    expect(localStorageTokens).toHaveLength(0);

    // Verify no sensitive tokens in sessionStorage
    const sessionStorageTokens = await page.evaluate(() => {
      const items: string[] = [];
      const sensitivePatterns = ["token", "jwt", "access_token", "refresh_token", "session"];
      for (let i = 0; i < sessionStorage.length; i++) {
        const key = sessionStorage.key(i);
        if (key && sensitivePatterns.some(p => key.toLowerCase().includes(p))) {
          items.push(key);
        }
      }
      return items;
    });

    expect(sessionStorageTokens).toHaveLength(0);

    // Verify session exists via cookie (NextAuth session cookie)
    const cookies = await page.context().cookies();
    const sessionCookie = cookies.find(c => c.name.includes("next-auth.session-token"));
    expect(sessionCookie).toBeDefined();
    expect(sessionCookie?.httpOnly).toBe(true);
  });

  test("should be keyboard accessible", async ({ page, db, setupMocks }) => {
    await setupMocks();

    // Create and login as test user
    const { email, password } = await createTestUser(db);
    await page.goto("/auth/signin");
    await page.locator("#email").fill(email);
    await page.locator("#password").fill(password);
    await Promise.all([
      page.waitForURL(/dashboard/, { timeout: 15000 }),
      page.getByRole("button", { name: /sign in/i }).click(),
    ]);

    // Navigate to signout page
    await page.goto("/auth/signout");

    // Focus on first button and tab through
    const signOutButton = page.getByRole("button", { name: /yes.*sign.*out/i });
    const cancelButton = page.getByRole("button", { name: /cancel/i });

    // Verify both buttons are keyboard focusable
    await signOutButton.focus();
    await expect(signOutButton).toBeFocused();

    await page.keyboard.press("Tab");
    await expect(cancelButton).toBeFocused();

    // Press Enter on cancel button to stay logged in
    await page.keyboard.press("Enter");

    // Should be able to access dashboard still
    await page.goto("/dashboard");
    await expect(page).toHaveURL(/dashboard/);
  });

  test("should work on mobile viewport", async ({ page, db, setupMocks }) => {
    await setupMocks();
    await page.setViewportSize({ width: 375, height: 667 });

    // Create and login as test user
    const { email, password } = await createTestUser(db);
    await page.goto("/auth/signin");
    await page.locator("#email").fill(email);
    await page.locator("#password").fill(password);
    await Promise.all([
      page.waitForURL(/dashboard/, { timeout: 15000 }),
      page.getByRole("button", { name: /sign in/i }).click(),
    ]);

    // Navigate to signout page
    await page.goto("/auth/signout");

    // Signout page should be visible and functional on mobile
    await expect(page.getByText("Sign out", { exact: true })).toBeVisible();

    // Confirm signout - button is "Yes, sign me out"
    await Promise.all([
      page.waitForURL(/^http:\/\/localhost.*\/$/),  // Redirects to home page
      page.getByRole("button", { name: /yes.*sign.*out/i }).click(),
    ]);

    // Verify logged out
    await expect(page).not.toHaveURL(/dashboard/);
  });
});
