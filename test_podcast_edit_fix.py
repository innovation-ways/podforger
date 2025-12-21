"""
Playwright script to verify the podcast edit fix.
Tests that hosts and guests are now properly displayed and saved.
"""
from playwright.sync_api import sync_playwright
import time
import json

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        # Enable console logging to capture errors
        errors = []
        page.on("console", lambda msg: print(f"CONSOLE [{msg.type}]: {msg.text}") if msg.type == "error" else None)
        page.on("pageerror", lambda err: errors.append(str(err)))

        print("=" * 60)
        print("Step 1: Login")
        print("=" * 60)
        page.goto('http://localhost:3000/auth/signin')
        page.wait_for_load_state('networkidle')

        # Fill credentials
        page.fill('input[type="email"], input[name="email"], input#email', 'sergio.gaspar@innovation-ways.com')
        page.fill('input[type="password"], input[name="password"], input#password', 'Jobe.4ever.123')
        page.click('button[type="submit"]')

        page.wait_for_load_state('networkidle')
        time.sleep(2)
        print(f"Logged in, URL: {page.url}")
        page.screenshot(path='/tmp/fix_01_after_login.png')

        print("\n" + "=" * 60)
        print("Step 2: Navigate to podcast 9")
        print("=" * 60)
        page.goto('http://localhost:3000/dashboard/podcasts/9')
        page.wait_for_load_state('networkidle')
        time.sleep(2)
        print(f"Current URL: {page.url}")
        page.screenshot(path='/tmp/fix_02_podcast_page.png', full_page=True)

        print("\n" + "=" * 60)
        print("Step 3: Click Edit button")
        print("=" * 60)
        # Try to find and click edit button
        edit_button = page.locator('button:has-text("Edit"), a:has-text("Edit")')
        if edit_button.count() > 0:
            edit_button.first.click()
            print("Clicked edit button")
            page.wait_for_load_state('networkidle')
            time.sleep(2)
        else:
            print("No edit button found")

        page.screenshot(path='/tmp/fix_03_edit_mode.png', full_page=True)

        print("\n" + "=" * 60)
        print("Step 4: Check for host/guest display")
        print("=" * 60)

        # Look for caster-related text/elements
        page_content = page.content()

        # Check for host section
        host_section = page.locator('text=Host Caster, text=Host, [class*="host"]')
        print(f"Host-related elements found: {host_section.count()}")

        # Check for guest section
        guest_section = page.locator('text=Guest Caster, text=Guest, [class*="guest"]')
        print(f"Guest-related elements found: {guest_section.count()}")

        # Look for caster names that should be visible (from DB)
        # Patricia Wilson (host), Jamie Parker (host), Alex Sterling (guest), etc.
        caster_names = ["Patricia Wilson", "Jamie Parker", "Alex Sterling", "Madison Clark", "Tyler Brooks", "Ryan Mitchell"]
        found_casters = []
        for name in caster_names:
            if name in page_content:
                found_casters.append(name)
                print(f"  Found caster: {name}")

        if found_casters:
            print(f"\n  SUCCESS: Found {len(found_casters)} casters displayed!")
        else:
            print("\n  WARNING: No caster names found in the edit form")

        page.screenshot(path='/tmp/fix_04_caster_check.png', full_page=True)

        print("\n" + "=" * 60)
        print("Step 5: Try to save without changes")
        print("=" * 60)

        # Find and click save button
        save_button = page.locator('button:has-text("Save"), button[type="submit"]:has-text("Save")')
        if save_button.count() > 0:
            print("Found save button, clicking...")
            save_button.first.click()
            time.sleep(3)
            page.wait_for_load_state('networkidle')
            page.screenshot(path='/tmp/fix_05_after_save.png', full_page=True)

            # Check for error messages
            error_elements = page.locator('[class*="error"], [role="alert"], .toast-error, [class*="toast"]')
            print(f"Error elements found: {error_elements.count()}")

            if "Caster reference" in page.content() or "not found" in page.content().lower():
                print("  ERROR: Still seeing 'Caster reference not found' error!")
            else:
                print("  SUCCESS: No caster reference errors detected!")
        else:
            print("No save button found")

        print("\n" + "=" * 60)
        print("Summary")
        print("=" * 60)
        print(f"Page errors: {len(errors)}")
        for err in errors:
            print(f"  - {err}")
        print(f"Casters found: {found_casters}")

        print("\nScreenshots saved to /tmp/fix_*.png")
        browser.close()

if __name__ == "__main__":
    main()
