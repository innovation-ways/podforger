#!/usr/bin/env python3
"""
Design audit script to capture screenshots of all major views
to identify design inconsistencies across the PodForger frontend.
"""

from playwright.sync_api import sync_playwright
import os

TEST_EMAIL = os.environ['TEST_EMAIL']
TEST_PASSWORD = os.environ['TEST_PASSWORD']

# Create output directory for screenshots
OUTPUT_DIR = "/tmp/podforger_design_audit"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def main():
    with sync_playwright() as p:
        # Launch browser in headless mode
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1920, "height": 1080},
            color_scheme="dark"  # Test dark mode
        )
        page = context.new_page()

        print("=" * 60)
        print("PODFORGER DESIGN AUDIT - CAPTURING SCREENSHOTS")
        print("=" * 60)

        # 1. Login page (before authentication)
        print("\n1. Capturing login page...")
        page.goto("http://localhost:3000/auth/signin")
        page.wait_for_load_state("networkidle")
        page.screenshot(path=f"{OUTPUT_DIR}/01_login_page.png", full_page=True)
        print(f"   Saved: {OUTPUT_DIR}/01_login_page.png")

        # Get login card styles
        print("   Inspecting login card styles...")
        login_card = page.locator("[class*='card']").first
        if login_card.count() > 0:
            card_html = login_card.evaluate("el => el.outerHTML")
            print(f"   Login card found, checking styles...")

        # 2. Perform login
        print("\n2. Logging in...")
        page.fill("input[name='email'], input[type='email']", TEST_EMAIL)
        page.fill("input[name='password'], input[type='password']", TEST_PASSWORD)
        page.click("button[type='submit']")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(2000)  # Wait for redirect

        # 3. Dashboard
        print("\n3. Capturing dashboard...")
        page.goto("http://localhost:3000/dashboard")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1000)
        page.screenshot(path=f"{OUTPUT_DIR}/02_dashboard.png", full_page=True)
        print(f"   Saved: {OUTPUT_DIR}/02_dashboard.png")

        # 4. Library page
        print("\n4. Capturing library page...")
        page.goto("http://localhost:3000/dashboard/library")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1000)
        page.screenshot(path=f"{OUTPUT_DIR}/03_library.png", full_page=True)
        print(f"   Saved: {OUTPUT_DIR}/03_library.png")

        # 5. Episodes page
        print("\n5. Capturing episodes page...")
        page.goto("http://localhost:3000/dashboard/episodes")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1000)
        page.screenshot(path=f"{OUTPUT_DIR}/04_episodes.png", full_page=True)
        print(f"   Saved: {OUTPUT_DIR}/04_episodes.png")

        # 6. Schedules page
        print("\n6. Capturing schedules page...")
        page.goto("http://localhost:3000/dashboard/schedules")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1000)
        page.screenshot(path=f"{OUTPUT_DIR}/05_schedules.png", full_page=True)
        print(f"   Saved: {OUTPUT_DIR}/05_schedules.png")

        # 7. Settings page
        print("\n7. Capturing settings page...")
        page.goto("http://localhost:3000/dashboard/settings")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1000)
        page.screenshot(path=f"{OUTPUT_DIR}/06_settings.png", full_page=True)
        print(f"   Saved: {OUTPUT_DIR}/06_settings.png")

        # 8. Upgrade page
        print("\n8. Capturing upgrade page...")
        page.goto("http://localhost:3000/dashboard/upgrade")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1000)
        page.screenshot(path=f"{OUTPUT_DIR}/07_upgrade.png", full_page=True)
        print(f"   Saved: {OUTPUT_DIR}/07_upgrade.png")

        # 9. Notifications page
        print("\n9. Capturing notifications page...")
        page.goto("http://localhost:3000/dashboard/notifications")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1000)
        page.screenshot(path=f"{OUTPUT_DIR}/08_notifications.png", full_page=True)
        print(f"   Saved: {OUTPUT_DIR}/08_notifications.png")

        # 10. Usage page
        print("\n10. Capturing usage page...")
        page.goto("http://localhost:3000/usage")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1000)
        page.screenshot(path=f"{OUTPUT_DIR}/09_usage.png", full_page=True)
        print(f"   Saved: {OUTPUT_DIR}/09_usage.png")

        print("\n" + "=" * 60)
        print("DESIGN AUDIT COMPLETE")
        print(f"Screenshots saved to: {OUTPUT_DIR}")
        print("=" * 60)

        browser.close()

if __name__ == "__main__":
    main()
