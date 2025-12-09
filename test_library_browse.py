"""
Playwright script to replicate the Browse tab error in Library page.
"""
from playwright.sync_api import sync_playwright
import sys

def test_library_browse():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        # Capture console errors
        errors = []
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: errors.append(str(err)))

        print("1. Navigating to login page...")
        page.goto("http://localhost:3000/auth/signin")
        page.wait_for_load_state("networkidle")

        print("2. Logging in...")
        page.fill('input[name="email"]', 'sergio.gaspar@innovation-ways.com')
        page.fill('input[name="password"]', 'Jobe.4ever.123')
        page.click('button[type="submit"]')

        # Wait for redirect after login
        page.wait_for_url("**/dashboard**", timeout=15000)
        print(f"3. Logged in, current URL: {page.url}")

        print("4. Navigating to Library Browse tab...")
        page.goto("http://localhost:3000/dashboard/library?tab=browse")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(3000)  # Wait for React to render

        # Take screenshot
        page.screenshot(path="/tmp/library_browse_before_fix.png", full_page=True)
        print("5. Screenshot saved to /tmp/library_browse_before_fix.png")

        # Check for runtime error in page content
        page_content = page.content()
        has_error = "Cannot read properties of undefined" in page_content or "TypeError" in page_content

        if has_error:
            print("\n*** ERROR DETECTED: Runtime TypeError found on page ***")
            print("The 'Cannot read properties of undefined' error is present.")
        else:
            print("\n*** No visible error detected on page ***")

        # Check console errors
        if errors:
            print("\nConsole errors captured:")
            for err in errors:
                print(f"  - {err}")

        browser.close()

        # Return exit code based on whether error was found
        return 1 if has_error else 0

if __name__ == "__main__":
    sys.exit(test_library_browse())
