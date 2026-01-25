/**
 * F091 - Landing Page Enhancement E2E Tests
 *
 * Tests for the enhanced landing page features including:
 * - Header scroll transition
 * - How It Works section
 * - Personas section
 * - Features section
 * - Sample podcasts carousel
 * - Pricing section (no Enterprise)
 * - Creator Mode banner
 */

import { test, expect } from "@playwright/test";

test.describe("Landing Page Enhancement (F091)", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/");
  });

  test.describe("Header Scroll Behavior", () => {
    test("header is transparent initially", async ({ page }) => {
      const header = page.locator('[data-testid="public-header"]');
      await expect(header).toBeVisible();
      await expect(header).toHaveAttribute("data-scrolled", "false");
      await expect(header).toHaveClass(/bg-transparent/);
    });

    test("header transitions to blur on scroll", async ({ page }) => {
      const header = page.locator('[data-testid="public-header"]');

      // Scroll down
      await page.evaluate(() => window.scrollTo(0, 100));
      await page.waitForTimeout(500); // Allow transition

      await expect(header).toHaveAttribute("data-scrolled", "true");
      await expect(header).toHaveClass(/backdrop-blur-lg/);
    });

    test("header returns to transparent when scrolling back to top", async ({ page }) => {
      const header = page.locator('[data-testid="public-header"]');

      // Scroll down then back up
      await page.evaluate(() => window.scrollTo(0, 100));
      await page.waitForTimeout(300);
      await page.evaluate(() => window.scrollTo(0, 0));
      await page.waitForTimeout(300);

      await expect(header).toHaveAttribute("data-scrolled", "false");
    });
  });

  test.describe("Hero Section", () => {
    test("displays hero section with new subtitle", async ({ page }) => {
      const hero = page.locator('[data-testid="hero-section"]');
      await expect(hero).toBeVisible();

      // Check for new subtitle text
      await expect(page.getByText("Stay informed with personalized AI podcasts")).toBeVisible();
    });

    test("displays value props instead of stats", async ({ page }) => {
      const valueProps = page.locator('[data-testid="value-prop"]');
      await expect(valueProps).toHaveCount(3);

      // Check specific value props
      await expect(page.getByText("Personalized to your interests")).toBeVisible();
      await expect(page.getByText("Scheduled delivery, your time")).toBeVisible();
      await expect(page.getByText("Fresh content, always current")).toBeVisible();
    });

    test("displays audio preview button", async ({ page }) => {
      const audioButton = page.locator('[data-testid="audio-preview-button"]');
      await expect(audioButton).toBeVisible();
      await expect(audioButton).toContainText("Listen to a Sample");
    });

    test("displays library hint text", async ({ page }) => {
      await expect(
        page.getByText(/Sign up and instantly access our library of curated podcasts/)
      ).toBeVisible();
    });
  });

  test.describe("How It Works Section", () => {
    test("displays 3 steps", async ({ page }) => {
      const section = page.locator('[data-testid="how-it-works-section"]');
      await expect(section).toBeVisible();

      const steps = page.locator('[data-testid="how-it-works-step"]');
      await expect(steps).toHaveCount(3);
    });

    test("displays step titles", async ({ page }) => {
      const section = page.locator('[data-testid="how-it-works-section"]');
      await expect(section.getByText("Choose Your Topics")).toBeVisible();
      await expect(section.getByText("We Gather & Curate")).toBeVisible();
      await expect(section.getByText("Listen Anywhere")).toBeVisible();
    });

    test("displays step descriptions", async ({ page }) => {
      await expect(
        page.getByText("Pick news categories and interests that matter to you")
      ).toBeVisible();
      await expect(
        page.getByText("AI finds and curates relevant stories daily")
      ).toBeVisible();
      await expect(
        page.getByText("Episodes ready when you are, on any device")
      ).toBeVisible();
    });
  });

  test.describe("Personas Section", () => {
    test("displays 3 persona cards", async ({ page }) => {
      const section = page.locator('[data-testid="personas-section"]');
      await section.scrollIntoViewIfNeeded();
      await expect(section).toBeVisible();

      const personas = page.locator('[data-testid="persona-card"]');
      await expect(personas).toHaveCount(3);
    });

    test("displays persona titles and taglines", async ({ page }) => {
      await expect(page.getByText("The Commuter")).toBeVisible();
      await expect(page.getByText("The Busy Professional")).toBeVisible();
      await expect(page.getByText("The Curious Mind")).toBeVisible();

      // Taglines
      await expect(page.getByText(/Catch up on the drive/)).toBeVisible();
      await expect(page.getByText(/Stay informed, save time/)).toBeVisible();
      await expect(page.getByText(/Explore new topics/)).toBeVisible();
    });
  });

  test.describe("Features Section", () => {
    test("displays 5 feature cards", async ({ page }) => {
      const section = page.locator('[data-testid="pricing-section"]').first();
      await page.locator("#features").scrollIntoViewIfNeeded();

      const features = page.locator('[data-testid="feature-card"]');
      await expect(features).toHaveCount(5);
    });

    test("displays benefit-focused feature titles", async ({ page }) => {
      await expect(page.getByText("News that matters to you")).toBeVisible();
      await expect(page.getByText("Conversations, not monotone")).toBeVisible();
      await expect(page.getByText("Wake up to your podcast")).toBeVisible();
      await expect(page.getByText("Your podcast, your rules")).toBeVisible();
      await expect(page.getByText("Verify any story")).toBeVisible();
    });
  });

  test.describe("Video Intro Section", () => {
    test("displays video intro section", async ({ page }) => {
      // Wait for page to fully load
      await page.waitForLoadState("networkidle");
      const section = page.locator('[data-testid="video-intro-section"]');
      await expect(section).toBeVisible();
    });

    test("displays See PodForger in Action heading", async ({ page }) => {
      await page.waitForLoadState("networkidle");
      const section = page.locator('[data-testid="video-intro-section"]');
      await section.scrollIntoViewIfNeeded();
      await expect(page.getByRole("heading", { name: /See.*PodForger.*in Action/i })).toBeVisible();
    });

    test("displays Video Introduction badge", async ({ page }) => {
      await page.waitForLoadState("networkidle");
      const section = page.locator('[data-testid="video-intro-section"]');
      await section.scrollIntoViewIfNeeded();
      await expect(page.getByText("Video Introduction")).toBeVisible();
    });

    test("displays video element with correct source", async ({ page }) => {
      await page.waitForLoadState("networkidle");
      const section = page.locator('[data-testid="video-intro-section"]');
      await section.scrollIntoViewIfNeeded();
      const video = page.locator('[data-testid="video-intro-section"] video');
      await expect(video).toBeVisible();
      await expect(video).toHaveAttribute("src", "/assets/podforger-intro.mp4");
    });

    test("displays video controls", async ({ page }) => {
      await page.waitForLoadState("networkidle");
      const section = page.locator('[data-testid="video-intro-section"]');
      await section.scrollIntoViewIfNeeded();

      // Check for control buttons
      await expect(page.getByRole("button", { name: /play video/i })).toBeVisible();
      await expect(page.getByRole("button", { name: /unmute/i })).toBeVisible();
      await expect(page.getByRole("button", { name: /toggle fullscreen/i })).toBeVisible();
    });

    test("displays feature hints below video", async ({ page }) => {
      await page.waitForLoadState("networkidle");
      const section = page.locator('[data-testid="video-intro-section"]');
      await section.scrollIntoViewIfNeeded();
      await expect(section.getByText("Quick Setup")).toBeVisible();
      await expect(section.getByText("AI-Powered")).toBeVisible();
      await expect(section.getByText("Listen Anywhere")).toBeVisible();
    });

    test("can play and pause video", async ({ page }) => {
      await page.waitForLoadState("networkidle");
      const section = page.locator('[data-testid="video-intro-section"]');
      await section.scrollIntoViewIfNeeded();

      // Click play button
      const playButton = page.getByRole("button", { name: /play video/i });
      await playButton.click();

      // Should now show pause button
      await expect(page.getByRole("button", { name: /pause/i }).first()).toBeVisible();
    });
  });

  test.describe("Pricing Section", () => {
    test("displays pricing section", async ({ page }) => {
      const section = page.locator('[data-testid="pricing-section"]');
      await section.scrollIntoViewIfNeeded();
      await expect(section).toBeVisible();
    });

    test("does not display Enterprise card", async ({ page }) => {
      const section = page.locator('[data-testid="pricing-section"]');
      await section.scrollIntoViewIfNeeded();

      // Wait for pricing cards to load
      await page.waitForTimeout(1000);

      // Enterprise card should not be visible
      const enterpriseCard = page.locator('[data-testid="pricing-card-enterprise"]');
      await expect(enterpriseCard).not.toBeVisible();
    });

    test("does not display Trusted By section", async ({ page }) => {
      const section = page.locator('[data-testid="pricing-section"]');
      await section.scrollIntoViewIfNeeded();

      await expect(page.getByText("Trusted by creators worldwide")).not.toBeVisible();
    });
  });

  test.describe("Creator Mode Banner", () => {
    test("displays creator mode banner", async ({ page }) => {
      const banner = page.locator('[data-testid="creator-mode-banner"]');
      await banner.scrollIntoViewIfNeeded();
      await expect(banner).toBeVisible();
    });

    test("displays banner content", async ({ page }) => {
      await expect(page.getByText("Creator Mode Coming Soon")).toBeVisible();
      await expect(
        page.getByText("Full editorial control. Edit scripts, curate stories, publish anywhere.")
      ).toBeVisible();
    });

    test("opens email capture modal on Notify Me click", async ({ page }) => {
      const notifyButton = page.locator('[data-testid="creator-mode-notify-button"]');
      await notifyButton.scrollIntoViewIfNeeded();
      await notifyButton.click();

      const modal = page.locator('[data-testid="creator-mode-modal"]');
      await expect(modal).toBeVisible();
      await expect(page.getByText("Get Notified")).toBeVisible();
    });

    test("email capture form has required fields", async ({ page }) => {
      const notifyButton = page.locator('[data-testid="creator-mode-notify-button"]');
      await notifyButton.scrollIntoViewIfNeeded();
      await notifyButton.click();

      const emailInput = page.locator('[data-testid="creator-mode-email-input"]');
      await expect(emailInput).toBeVisible();
      await expect(emailInput).toHaveAttribute("type", "email");

      const submitButton = page.locator('[data-testid="creator-mode-submit-button"]');
      await expect(submitButton).toBeVisible();
    });

    test("can close modal with cancel button", async ({ page }) => {
      const notifyButton = page.locator('[data-testid="creator-mode-notify-button"]');
      await notifyButton.scrollIntoViewIfNeeded();
      await notifyButton.click();

      const modal = page.locator('[data-testid="creator-mode-modal"]');
      await expect(modal).toBeVisible();

      await page.getByRole("button", { name: "Cancel" }).click();
      await expect(modal).not.toBeVisible();
    });
  });

  test.describe("Page Structure", () => {
    test("sections appear in correct order", async ({ page }) => {
      // Wait for page to fully load
      await page.waitForLoadState("networkidle");

      // Get all section testids in order
      const heroSection = page.locator('[data-testid="hero-section"]');
      const videoIntroSection = page.locator('[data-testid="video-intro-section"]');
      const howItWorksSection = page.locator('[data-testid="how-it-works-section"]');
      const personasSection = page.locator('[data-testid="personas-section"]');
      const pricingSection = page.locator('[data-testid="pricing-section"]');
      const creatorModeBanner = page.locator('[data-testid="creator-mode-banner"]');

      // All sections should exist
      await expect(heroSection).toBeVisible();
      await expect(videoIntroSection).toBeVisible();
      await expect(howItWorksSection).toBeVisible();
      await expect(personasSection).toBeVisible();
      await expect(pricingSection).toBeVisible();
      await expect(creatorModeBanner).toBeVisible();

      // Verify order by comparing vertical positions
      const heroBox = await heroSection.boundingBox();
      const videoBox = await videoIntroSection.boundingBox();
      const howItWorksBox = await howItWorksSection.boundingBox();
      const personasBox = await personasSection.boundingBox();
      const pricingBox = await pricingSection.boundingBox();
      const creatorBox = await creatorModeBanner.boundingBox();

      expect(heroBox!.y).toBeLessThan(videoBox!.y);
      expect(videoBox!.y).toBeLessThan(howItWorksBox!.y);
      expect(howItWorksBox!.y).toBeLessThan(personasBox!.y);
      expect(personasBox!.y).toBeLessThan(pricingBox!.y);
      expect(pricingBox!.y).toBeLessThan(creatorBox!.y);
    });
  });

  test.describe("Accessibility", () => {
    test("main content has proper role and id", async ({ page }) => {
      const main = page.locator('main#main-content');
      await expect(main).toHaveAttribute("role", "main");
    });

    test("header has proper role", async ({ page }) => {
      const header = page.locator('[data-testid="public-header"]');
      await expect(header).toHaveAttribute("role", "banner");
    });

    test("navigation has proper aria-label", async ({ page }) => {
      const nav = page.locator('[aria-label="Main navigation"]');
      await expect(nav).toBeVisible();
    });
  });
});
