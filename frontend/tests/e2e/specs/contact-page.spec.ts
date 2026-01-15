/**
 * Contact Page E2E Tests
 *
 * Tests for the publicly accessible Contact page (/contact):
 * - Page accessibility without authentication
 * - Contact form functionality
 * - Contact information display
 * - Social links
 * - Navigation
 */

import { test, expect } from "@playwright/test";

test.describe("Contact Page - Public Access", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/contact");
  });

  test("should be accessible without authentication", async ({ page }) => {
    // Page should load without redirect to signin
    await expect(page).toHaveURL("/contact");
  });

  test("should display Get in Touch heading", async ({ page }) => {
    const heading = page.getByRole("heading", { level: 1 });
    await expect(heading).toBeVisible();
    await expect(heading).toContainText("Get in");
    await expect(heading).toContainText("Touch");
  });

  test("should display hero description", async ({ page }) => {
    await expect(
      page.getByText(/have a question or want to learn more/i)
    ).toBeVisible();
  });
});

test.describe("Contact Page - Contact Form", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/contact");
  });

  test("should display Send a Message heading", async ({ page }) => {
    const heading = page.getByRole("heading", { name: /send a message/i });
    await expect(heading).toBeVisible();
  });

  test("should display name input field", async ({ page }) => {
    const nameLabel = page.getByText("Your Name");
    await expect(nameLabel).toBeVisible();

    const nameInput = page.locator('input[name="name"]');
    await expect(nameInput).toBeVisible();
    await expect(nameInput).toHaveAttribute("type", "text");
  });

  test("should display email input field", async ({ page }) => {
    const emailLabel = page.getByText("Email Address");
    await expect(emailLabel).toBeVisible();

    const emailInput = page.locator('input[name="email"]');
    await expect(emailInput).toBeVisible();
    await expect(emailInput).toHaveAttribute("type", "email");
  });

  test("should display subject select field", async ({ page }) => {
    const subjectLabel = page.getByText("Subject");
    await expect(subjectLabel).toBeVisible();

    const subjectSelect = page.locator('select[name="subject"]');
    await expect(subjectSelect).toBeVisible();
  });

  test("should display subject options", async ({ page }) => {
    const subjectSelect = page.locator('select[name="subject"]');
    await subjectSelect.click();

    // Verify options exist
    await expect(
      page.locator('option[value="general"]')
    ).toHaveText("General Inquiry");
    await expect(
      page.locator('option[value="support"]')
    ).toHaveText("Technical Support");
    await expect(
      page.locator('option[value="billing"]')
    ).toHaveText("Billing Question");
    await expect(
      page.locator('option[value="partnership"]')
    ).toHaveText("Partnership Opportunity");
    await expect(
      page.locator('option[value="feedback"]')
    ).toHaveText("Product Feedback");
    await expect(page.locator('option[value="other"]')).toHaveText("Other");
  });

  test("should display message textarea", async ({ page }) => {
    // Look for the label for message field
    const messageLabel = page.getByLabel(/message/i);
    await expect(messageLabel).toBeVisible();

    const messageTextarea = page.locator('textarea[name="message"]');
    await expect(messageTextarea).toBeVisible();
  });

  test("should display Send Message button", async ({ page }) => {
    const submitButton = page.getByRole("button", { name: /send message/i });
    await expect(submitButton).toBeVisible();
    await expect(submitButton).toBeEnabled();
  });

  test("should require name field", async ({ page }) => {
    const nameInput = page.locator('input[name="name"]');
    await expect(nameInput).toHaveAttribute("required", "");
  });

  test("should require email field", async ({ page }) => {
    const emailInput = page.locator('input[name="email"]');
    await expect(emailInput).toHaveAttribute("required", "");
  });

  test("should require subject field", async ({ page }) => {
    const subjectSelect = page.locator('select[name="subject"]');
    await expect(subjectSelect).toHaveAttribute("required", "");
  });

  test("should require message field", async ({ page }) => {
    const messageTextarea = page.locator('textarea[name="message"]');
    await expect(messageTextarea).toHaveAttribute("required", "");
  });

  test("should allow filling out the form", async ({ page }) => {
    // Fill out the form
    await page.locator('input[name="name"]').fill("Test User");
    await page.locator('input[name="email"]').fill("test@example.com");
    await page.locator('select[name="subject"]').selectOption("general");
    await page
      .locator('textarea[name="message"]')
      .fill("This is a test message.");

    // Verify values
    await expect(page.locator('input[name="name"]')).toHaveValue("Test User");
    await expect(page.locator('input[name="email"]')).toHaveValue(
      "test@example.com"
    );
    await expect(page.locator('select[name="subject"]')).toHaveValue("general");
    await expect(page.locator('textarea[name="message"]')).toHaveValue(
      "This is a test message."
    );
  });

  test("should show success message after form submission", async ({
    page,
  }) => {
    // Fill out the form
    await page.locator('input[name="name"]').fill("Test User");
    await page.locator('input[name="email"]').fill("test@example.com");
    await page.locator('select[name="subject"]').selectOption("general");
    await page
      .locator('textarea[name="message"]')
      .fill("This is a test message.");

    // Submit the form
    await page.getByRole("button", { name: /send message/i }).click();

    // Wait for success message (simulated submission takes ~1.5s)
    await expect(page.getByText(/message sent/i)).toBeVisible({
      timeout: 5000,
    });
    await expect(
      page.getByText(/we'll get back to you within 24-48 hours/i)
    ).toBeVisible();
  });

  test("should show Send Another Message button after success", async ({
    page,
  }) => {
    // Fill and submit form
    await page.locator('input[name="name"]').fill("Test User");
    await page.locator('input[name="email"]').fill("test@example.com");
    await page.locator('select[name="subject"]').selectOption("general");
    await page
      .locator('textarea[name="message"]')
      .fill("This is a test message.");
    await page.getByRole("button", { name: /send message/i }).click();

    // Wait for success
    await expect(page.getByText(/message sent/i)).toBeVisible({
      timeout: 5000,
    });

    // Check for "Send Another Message" button
    const anotherButton = page.getByRole("button", {
      name: /send another message/i,
    });
    await expect(anotherButton).toBeVisible();

    // Click it and verify form reappears
    await anotherButton.click();
    await expect(page.locator('input[name="name"]')).toBeVisible();
  });
});

test.describe("Contact Page - Contact Information", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/contact");
  });

  test("should display Other Ways to Reach Us heading", async ({ page }) => {
    const heading = page.getByRole("heading", {
      name: /other ways to reach us/i,
    });
    await expect(heading).toBeVisible();
  });

  test("should display General Inquiries email", async ({ page }) => {
    await expect(page.getByText("General Inquiries")).toBeVisible();
    await expect(page.getByText("info@podforger.com")).toBeVisible();
  });

  test("should display Company email", async ({ page }) => {
    await expect(page.getByText("Company")).toBeVisible();
    await expect(page.getByText("info@innovation-ways.com")).toBeVisible();
  });

  test("should display Response Time", async ({ page }) => {
    await expect(page.getByText("Response Time")).toBeVisible();
    await expect(page.getByText("Within 24-48 hours")).toBeVisible();
  });
});

test.describe("Contact Page - Location Section", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/contact");
  });

  test("should display Location heading", async ({ page }) => {
    const heading = page.getByRole("heading", { name: /location/i });
    await expect(heading).toBeVisible();
  });

  test("should display location description", async ({ page }) => {
    await expect(
      page.getByText(/product of Innovation-Ways, operating remotely/i)
    ).toBeVisible();
  });
});

test.describe("Contact Page - Social Links", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/contact");
  });

  test("should display Follow Us heading", async ({ page }) => {
    const heading = page.getByRole("heading", { name: /follow us/i });
    await expect(heading).toBeVisible();
  });

  test("should display Twitter link", async ({ page }) => {
    const twitterLink = page.getByRole("link", { name: /twitter/i });
    await expect(twitterLink).toBeVisible();
    await expect(twitterLink).toHaveAttribute(
      "href",
      "https://twitter.com/podforger"
    );
  });

  test("should display GitHub link", async ({ page }) => {
    const githubLink = page.getByRole("link", { name: /github/i });
    await expect(githubLink).toBeVisible();
    await expect(githubLink).toHaveAttribute(
      "href",
      "https://github.com/podforger"
    );
  });

  test("should display LinkedIn link", async ({ page }) => {
    const linkedinLink = page.getByRole("link", { name: /linkedin/i });
    await expect(linkedinLink).toBeVisible();
    await expect(linkedinLink).toHaveAttribute(
      "href",
      "https://linkedin.com/company/podforger"
    );
  });
});

test.describe("Contact Page - FAQ Section", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/contact");
  });

  test("should display Need Quick Answers heading", async ({ page }) => {
    const heading = page.getByRole("heading", { name: /need quick answers/i });
    await expect(heading).toBeVisible();
  });

  test("should display View FAQ link", async ({ page }) => {
    const faqLink = page.getByRole("link", { name: /view faq/i });
    await expect(faqLink).toBeVisible();
    await expect(faqLink).toHaveAttribute("href", "/#faq");
  });
});

test.describe("Contact Page - Footer Navigation", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/contact");
  });

  test("should have Home link in footer nav", async ({ page }) => {
    const homeLink = page.locator("main").getByRole("link", { name: /^home$/i });
    await expect(homeLink).toBeVisible();
    await homeLink.click();
    await expect(page).toHaveURL("/");
  });

  test("should have About link in footer nav", async ({ page }) => {
    const aboutLink = page.locator("main").getByRole("link", { name: /about/i });
    await expect(aboutLink).toBeVisible();
  });

  test("should have Privacy Policy link in footer nav", async ({ page }) => {
    const privacyLink = page
      .locator("main")
      .getByRole("link", { name: /privacy policy/i });
    await expect(privacyLink).toBeVisible();
  });

  test("should have Terms of Service link in footer nav", async ({ page }) => {
    const termsLink = page
      .locator("main")
      .getByRole("link", { name: /terms of service/i });
    await expect(termsLink).toBeVisible();
  });

  test("should navigate to About from Contact page", async ({ page }) => {
    await page.locator("main").getByRole("link", { name: /about/i }).click();
    await expect(page).toHaveURL("/about");
  });

  test("should navigate to Privacy from Contact page", async ({ page }) => {
    await page
      .locator("main")
      .getByRole("link", { name: /privacy policy/i })
      .click();
    await expect(page).toHaveURL("/privacy");
  });

  test("should navigate to Terms from Contact page", async ({ page }) => {
    await page
      .locator("main")
      .getByRole("link", { name: /terms of service/i })
      .click();
    await expect(page).toHaveURL("/terms");
  });
});
