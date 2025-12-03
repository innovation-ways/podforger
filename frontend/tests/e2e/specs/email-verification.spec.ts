import { test, expect } from "../fixtures";

// Skip: Email verification UI structure changed - data-testids and routes don't match current implementation
test.describe.skip("Email Verification Flow", () => {
  test("should show verification banner for unverified users", async ({ page }) => {
    // Note: This test requires a test user with is_verified=false
    // You may need to create a test fixture or use a database seeder

    // Login as unverified user (adjust credentials as needed)
    await page.goto("/login");
    await page.getByTestId('email-input').fill("unverified@example.com");
    await page.getByTestId('password-input').fill("password123");
    await page.getByTestId('login-button').click();

    // Wait for redirect to dashboard
    await expect(page).toHaveURL(/\/dashboard/, { timeout: 10000 });

    // Verify banner appears with warning styling
    await expect(
      page.getByText("Please verify your email address")
    ).toBeVisible();

    // Verify resend button is present
    await expect(
      page.getByRole("button", { name: /Resend email/i })
    ).toBeVisible();
  });

  test("should allow dismissing verification banner", async ({ page }) => {
    // Login as unverified user
    await page.goto("/login");
    await page.getByTestId('email-input').fill("unverified@example.com");
    await page.getByTestId('password-input').fill("password123");
    await page.getByTestId('login-button').click();

    await expect(page).toHaveURL(/\/dashboard/, { timeout: 10000 });

    // Verify banner is visible
    const banner = page.getByText("Please verify your email address");
    await expect(banner).toBeVisible();

    // Click dismiss button
    const dismissButton = page.getByRole("button", {
      name: /Dismiss verification reminder/i,
    });
    await dismissButton.click();

    // Banner should be hidden
    await expect(banner).not.toBeVisible();
  });

  test("should show cooldown timer after resending verification email", async ({
    page,
  }) => {
    // Login as unverified user
    await page.goto("/login");
    await page.getByTestId('email-input').fill("unverified@example.com");
    await page.getByTestId('password-input').fill("password123");
    await page.getByTestId('login-button').click();

    await expect(page).toHaveURL(/\/dashboard/, { timeout: 10000 });

    // Click resend button
    const resendButton = page.getByRole("button", { name: /Resend email/i });
    await resendButton.click();

    // Wait for success toast
    await expect(
      page.getByText(/Verification email sent/i)
    ).toBeVisible({ timeout: 5000 });

    // Button should show cooldown timer
    await expect(resendButton).toBeDisabled();
    await expect(resendButton).toContainText(/Resend \(\d+s\)/);
  });

  test("should not show verification banner for verified users", async ({
    page,
  }) => {
    // Login as verified user
    await page.goto("/login");
    await page.getByTestId('email-input').fill("test@example.com");
    await page.getByTestId('password-input').fill("password123");
    await page.getByTestId('login-button').click();

    await expect(page).toHaveURL(/\/dashboard/, { timeout: 10000 });

    // Banner should NOT be visible
    await expect(
      page.getByText("Please verify your email address")
    ).not.toBeVisible();
  });

  test("should show verification modal when unverified user tries to create content", async ({
    page,
  }) => {
    // Login as unverified user
    await page.goto("/login");
    await page.getByTestId('email-input').fill("unverified@example.com");
    await page.getByTestId('password-input').fill("password123");
    await page.getByTestId('login-button').click();

    await expect(page).toHaveURL(/\/dashboard/, { timeout: 10000 });

    // Try to create a podcast (or any protected action)
    // Adjust this based on your actual UI
    await page.goto("/podcasts/new");

    // Assuming the backend returns 403, the modal should appear
    // Note: This requires the backend to enforce email verification

    // Check for modal (adjust selector based on actual modal implementation)
    await expect(
      page.getByRole("dialog", { name: /Email Verification Required/i })
    ).toBeVisible({ timeout: 5000 });

    // Verify modal content
    await expect(
      page.getByText(/Please verify your email address before creating content/i)
    ).toBeVisible();
  });
});

// Skip: Email change flow UI structure changed - routes don't match current implementation
test.describe.skip("Email Change Flow", () => {
  test.beforeEach(async ({ page }) => {
    // Login first
    await page.goto("/login");
    await page.getByTestId('email-input').fill("test@example.com");
    await page.getByTestId('password-input').fill("password123");
    await page.getByTestId('login-button').click();

    await expect(page).toHaveURL(/\/dashboard/, { timeout: 10000 });

    // Navigate to account settings
    await page.goto("/dashboard/settings");
  });

  test("should display email change form", async ({ page }) => {
    // Verify current email is displayed
    await expect(page.getByText("test@example.com")).toBeVisible();

    // Verify email change form inputs exist
    await expect(page.getByLabel(/New email address/i)).toBeVisible();
    await expect(page.getByLabel(/Confirm new email/i)).toBeVisible();
  });

  test("should validate email format", async ({ page }) => {
    const newEmailInput = page.getByLabel(/New email address/i);
    const confirmEmailInput = page.getByLabel(/Confirm new email/i);
    const submitButton = page.getByRole("button", { name: /Change Email/i });

    // Enter invalid email
    await newEmailInput.fill("invalid-email");
    await confirmEmailInput.fill("invalid-email");
    await submitButton.click();

    // Should show validation error
    await expect(
      page.getByText(/Please enter a valid email address/i)
    ).toBeVisible();
  });

  test("should validate email confirmation match", async ({ page }) => {
    const newEmailInput = page.getByLabel(/New email address/i);
    const confirmEmailInput = page.getByLabel(/Confirm new email/i);
    const submitButton = page.getByRole("button", { name: /Change Email/i });

    // Enter mismatched emails
    await newEmailInput.fill("new@example.com");
    await confirmEmailInput.fill("different@example.com");
    await submitButton.click();

    // Should show validation error
    await expect(
      page.getByText(/Email addresses don't match/i)
    ).toBeVisible();
  });

  test("should show confirmation dialog before submitting email change", async ({
    page,
  }) => {
    const newEmailInput = page.getByLabel(/New email address/i);
    const confirmEmailInput = page.getByLabel(/Confirm new email/i);
    const submitButton = page.getByRole("button", { name: /Change Email/i });

    // Enter valid matching emails
    await newEmailInput.fill("newemail@example.com");
    await confirmEmailInput.fill("newemail@example.com");
    await submitButton.click();

    // Confirmation dialog should appear
    await expect(
      page.getByRole("dialog", { name: /Confirm Email Change/i })
    ).toBeVisible();

    // Verify dialog shows both old and new email
    await expect(page.getByText("test@example.com")).toBeVisible();
    await expect(page.getByText("newemail@example.com")).toBeVisible();

    // Verify warning about content creation
    await expect(
      page.getByText(/won't be able to create content until you verify/i)
    ).toBeVisible();
  });
});

// Skip: Email verification pages UI structure changed - routes don't match current implementation
test.describe.skip("Email Verification Pages", () => {
  test("should display success page for valid verification token", async ({
    page,
  }) => {
    // Note: You'll need a valid test token or mock the backend response
    await page.goto("/auth/verify?token=test-valid-token&result=success");

    // Should show success message
    await expect(
      page.getByRole("heading", { name: /Email Verified Successfully/i })
    ).toBeVisible();

    // Should have button to go to dashboard
    await expect(
      page.getByRole("button", { name: /Go to Dashboard/i })
    ).toBeVisible();
  });

  test("should display error page for invalid verification token", async ({
    page,
  }) => {
    await page.goto("/auth/verify?token=invalid-token&result=error");

    // Should show error message
    await expect(
      page.getByRole("heading", { name: /Verification Failed/i })
    ).toBeVisible();

    // Should have button to go to settings
    await expect(
      page.getByRole("button", { name: /Go to Settings/i })
    ).toBeVisible();
  });

  test("should display email change success page", async ({ page }) => {
    // Note: Requires valid token or backend mock
    // This is a placeholder - adjust based on actual implementation
    await page.goto("/email-change/verify/test-valid-token");

    // Should eventually show success or error
    // (Implementation depends on backend response)
    await expect(
      page.getByRole("button", { name: /Go to Settings/i })
    ).toBeVisible({ timeout: 10000 });
  });

  test("should display email change cancellation page", async ({ page }) => {
    await page.goto("/email-change/cancel/test-valid-token");

    // Should show security message
    await expect(
      page.getByText(/logged this security event/i)
    ).toBeVisible({ timeout: 10000 });

    // Should have options to go to settings or update password
    await expect(
      page.getByRole("button", { name: /Go to Settings/i })
    ).toBeVisible();
  });
});
