"""
Playwright script to replicate the podcast edit issue with caster references.
"""
from playwright.sync_api import sync_playwright
import time

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        # Enable console logging to capture errors
        page.on("console", lambda msg: print(f"CONSOLE [{msg.type}]: {msg.text}"))
        page.on("pageerror", lambda err: print(f"PAGE ERROR: {err}"))

        print("=" * 60)
        print("Step 1: Navigate to login page")
        print("=" * 60)
        page.goto('http://localhost:3000/auth/signin')
        page.wait_for_load_state('networkidle')
        page.screenshot(path='/tmp/01_login_page.png', full_page=True)
        print("Screenshot saved: /tmp/01_login_page.png")

        print("\n" + "=" * 60)
        print("Step 2: Fill login credentials and submit")
        print("=" * 60)

        # Fill email
        email_input = page.locator('input[type="email"], input[name="email"], input#email')
        if email_input.count() > 0:
            email_input.first.fill('sergio.gaspar@innovation-ways.com')
            print("Filled email field")
        else:
            print("Could not find email input")

        # Fill password
        password_input = page.locator('input[type="password"], input[name="password"], input#password')
        if password_input.count() > 0:
            password_input.first.fill('Jobe.4ever.123')
            print("Filled password field")
        else:
            print("Could not find password input")

        page.screenshot(path='/tmp/02_filled_form.png', full_page=True)

        # Click submit button
        submit_button = page.locator('button[type="submit"], button:has-text("Sign in"), button:has-text("Log in")')
        if submit_button.count() > 0:
            submit_button.first.click()
            print("Clicked submit button")
        else:
            print("Could not find submit button")

        # Wait for navigation after login
        page.wait_for_load_state('networkidle')
        time.sleep(2)  # Additional wait for auth
        page.screenshot(path='/tmp/03_after_login.png', full_page=True)
        print(f"Current URL after login: {page.url}")
        print("Screenshot saved: /tmp/03_after_login.png")

        print("\n" + "=" * 60)
        print("Step 3: Navigate to podcast edit page")
        print("=" * 60)
        page.goto('http://localhost:3000/dashboard/podcasts/9')
        page.wait_for_load_state('networkidle')
        time.sleep(2)
        page.screenshot(path='/tmp/04_podcast_page.png', full_page=True)
        print(f"Current URL: {page.url}")
        print("Screenshot saved: /tmp/04_podcast_page.png")

        # Get page content to check for errors
        content = page.content()
        if "not found" in content.lower() or "error" in content.lower():
            print("Found potential error in page content")

        print("\n" + "=" * 60)
        print("Step 4: Look for edit button and click it")
        print("=" * 60)

        # Try to find and click the edit button
        edit_buttons = page.locator('button:has-text("Edit"), a:has-text("Edit"), [aria-label*="edit"], [data-testid*="edit"]')
        print(f"Found {edit_buttons.count()} potential edit buttons")

        if edit_buttons.count() > 0:
            edit_buttons.first.click()
            print("Clicked edit button")
            page.wait_for_load_state('networkidle')
            time.sleep(2)

        page.screenshot(path='/tmp/05_edit_mode.png', full_page=True)
        print("Screenshot saved: /tmp/05_edit_mode.png")

        print("\n" + "=" * 60)
        print("Step 5: Check for caster/host/guest sections")
        print("=" * 60)

        # Look for caster-related elements
        caster_elements = page.locator('[class*="caster"], [class*="host"], [class*="guest"], [data-testid*="caster"]')
        print(f"Found {caster_elements.count()} caster-related elements")

        # Look for any form elements
        form_elements = page.locator('form')
        print(f"Found {form_elements.count()} form elements")

        # Try to find a save/update button
        save_buttons = page.locator('button:has-text("Save"), button:has-text("Update"), button[type="submit"]')
        print(f"Found {save_buttons.count()} save/update buttons")

        if save_buttons.count() > 0:
            print("\nAttempting to save to trigger the error...")
            save_buttons.first.click()
            page.wait_for_load_state('networkidle')
            time.sleep(3)
            page.screenshot(path='/tmp/06_after_save.png', full_page=True)
            print("Screenshot saved: /tmp/06_after_save.png")

        # Final page state
        print("\n" + "=" * 60)
        print("Final Page Analysis")
        print("=" * 60)
        print(f"Final URL: {page.url}")

        # Look for error messages
        error_elements = page.locator('[class*="error"], [role="alert"], .toast-error, [class*="toast"]')
        print(f"Found {error_elements.count()} error-related elements")

        # Get page HTML for analysis
        html_content = page.content()
        if "Caster reference" in html_content:
            print("Found 'Caster reference' in page content - error confirmed!")
        if "not found" in html_content:
            print("Found 'not found' in page content")

        browser.close()
        print("\nTest completed. Check screenshots in /tmp/")

if __name__ == "__main__":
    main()
