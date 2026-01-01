"""
Investigate the "Listen Now" section on the landing page
"""
from playwright.sync_api import sync_playwright
import json

def investigate_listen_now():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        # Enable console logging
        console_messages = []
        page.on("console", lambda msg: console_messages.append({
            "type": msg.type,
            "text": msg.text
        }))

        # Track network requests
        network_requests = []
        page.on("request", lambda request: network_requests.append({
            "url": request.url,
            "method": request.method
        }))

        network_responses = []
        page.on("response", lambda response: network_responses.append({
            "url": response.url,
            "status": response.status,
            "ok": response.ok
        }))

        print("Navigating to http://localhost:3000/...")
        page.goto('http://localhost:3000/')

        # Wait for network to settle
        page.wait_for_load_state('networkidle')
        page.wait_for_timeout(2000)  # Additional wait for any delayed rendering

        # Take screenshot
        print("Taking screenshot...")
        page.screenshot(path='/tmp/landing_page.png', full_page=True)

        # Find the "Listen Now" section
        print("\n=== Inspecting 'Listen Now' Section ===")

        # Try to find the section by common patterns
        listen_now_heading = page.locator('text=/Listen Now/i').first
        if listen_now_heading.is_visible():
            print("✓ Found 'Listen Now' heading")

            # Get the parent section
            section = listen_now_heading.locator('xpath=ancestor::section | xpath=ancestor::div[@class]').first

            # Check for error message
            error_message = page.locator('text=/Unable to load podcasts/i')
            if error_message.is_visible():
                print("✗ ERROR MESSAGE FOUND: 'Unable to load podcasts at this time'")
            else:
                print("✓ No error message visible")

            # Check for podcast cards
            podcast_cards = page.locator('[data-testid*="podcast"], .podcast-card, article').all()
            print(f"Found {len(podcast_cards)} potential podcast elements")

        else:
            print("✗ Could not find 'Listen Now' heading")

        # Print network activity related to podcasts
        print("\n=== Network Activity ===")
        podcast_requests = [r for r in network_requests if 'podcast' in r['url'].lower()]
        print(f"Found {len(podcast_requests)} podcast-related requests:")
        for req in podcast_requests:
            print(f"  {req['method']} {req['url']}")

        podcast_responses = [r for r in network_responses if 'podcast' in r['url'].lower()]
        print(f"\nFound {len(podcast_responses)} podcast-related responses:")
        for resp in podcast_responses:
            status_icon = "✓" if resp['ok'] else "✗"
            print(f"  {status_icon} {resp['status']} {resp['url']}")

        # Print console messages
        print("\n=== Console Messages ===")
        if console_messages:
            for msg in console_messages:
                print(f"  [{msg['type']}] {msg['text']}")
        else:
            print("  No console messages")

        # Get the HTML content of the Listen Now section
        print("\n=== HTML Content ===")
        try:
            section_html = page.locator('text=/Listen Now/i').locator('xpath=ancestor::section | xpath=ancestor::div[@class]').first.inner_html()
            print(f"Section HTML length: {len(section_html)} characters")
            # Print first 500 chars
            print(section_html[:500])
        except Exception as e:
            print(f"Could not extract section HTML: {e}")

        browser.close()

        print("\n=== Investigation Complete ===")
        print("Screenshot saved to: /tmp/landing_page.png")

if __name__ == "__main__":
    investigate_listen_now()
