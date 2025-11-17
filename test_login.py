#!/usr/bin/env python3
"""Quick test script to verify login functionality."""
import asyncio
from playwright.async_api import async_playwright


async def test_login():
    """Test login with provided credentials."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()

        print("Navigating to login page...")
        await page.goto("http://localhost:3000/auth/login")

        print("Waiting for page to load...")
        await page.wait_for_load_state("networkidle")

        print("Filling in credentials...")
        # Fill in email
        await page.fill('input[name="email"], input[type="email"]', "test_smg_2@test.com")

        # Fill in password
        await page.fill('input[name="password"], input[type="password"]', "Test.123.smg.456")

        print("Submitting form...")
        # Click login button
        await page.click('button[type="submit"]')

        # Wait for navigation or error message
        try:
            # Wait for either successful redirect or error message
            await page.wait_for_url("http://localhost:3000/podcasts", timeout=5000)
            print("✅ Login successful! Redirected to podcasts page")
            success = True
        except Exception as e:
            # Check if there's an error message
            error_element = await page.query_selector('[role="alert"], .error, .text-red-500')
            if error_element:
                error_text = await error_element.inner_text()
                print(f"❌ Login failed with error: {error_text}")
            else:
                # Check current URL
                current_url = page.url
                print(f"❌ Login did not redirect as expected. Current URL: {current_url}")
            success = False

        # Take a screenshot for debugging
        await page.screenshot(path="/mnt/c/dev/podforger/login_test_screenshot.png")
        print("Screenshot saved to login_test_screenshot.png")

        await browser.close()
        return success


if __name__ == "__main__":
    success = asyncio.run(test_login())
    exit(0 if success else 1)
