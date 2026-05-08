"""
Verify F099 Side Panel Fixes:
1. CRON expression shows human-readable format
2. Podcast Settings link goes to /podcasts/{id}
"""

from playwright.sync_api import sync_playwright
import os
import time

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={'width': 1280, 'height': 800})
        page = context.new_page()

        print("=" * 60)
        print("F099 Side Panel Fixes Verification")
        print("=" * 60)

        # Login
        print("\n[1/4] Logging in...")
        page.goto('http://localhost:3000/login')
        page.wait_for_load_state('networkidle')

        page.locator('input[type="email"]').fill(os.environ['TEST_EMAIL'])
        page.locator('input[type="password"]').fill(os.environ['TEST_PASSWORD'])
        page.locator('button[type="submit"]').click()
        page.wait_for_url('**/dashboard**', timeout=15000)
        print("  ✓ Login successful")

        # Navigate to schedules
        print("\n[2/4] Navigating to schedules...")
        page.goto('http://localhost:3000/dashboard/schedules')
        page.wait_for_load_state('networkidle')
        time.sleep(2)
        print("  ✓ Schedules page loaded")

        # Click on a schedule event card
        print("\n[3/4] Clicking on schedule event...")

        # Find and click an event card using force click to bypass child element interception
        event_cards = page.locator('[data-testid="schedule-event-card"]')
        if event_cards.count() > 0:
            event_cards.first.click(force=True)
            print(f"  ✓ Found {event_cards.count()} event cards, clicked first one")
        else:
            # Try alternative selector with force click
            event_btns = page.locator('button').filter(has_text='Innov')
            if event_btns.count() > 0:
                event_btns.first.click(force=True)
                print(f"  ✓ Found {event_btns.count()} events, clicked first one")
            else:
                print("  ⚠ No event cards found")
                browser.close()
                return

        # Wait for side panel
        time.sleep(1)
        page.screenshot(path='/tmp/side_panel_open.png', full_page=True)
        print("  Screenshot: /tmp/side_panel_open.png")

        # Check for side panel
        print("\n[4/4] Verifying side panel content...")

        side_panel = page.get_by_test_id('schedule-side-panel')
        if side_panel.count() > 0:
            print("  ✓ Side panel opened")

            # Get the panel content
            panel_text = side_panel.inner_text()

            # Check for human-readable schedule format
            if 'Weekly' in panel_text or 'Daily' in panel_text or 'Monthly' in panel_text or 'Weekdays' in panel_text:
                print("  ✓ CRON format is human-readable (found Weekly/Daily/Monthly)")
                # Find the actual schedule text
                schedule_line = [line for line in panel_text.split('\n') if 'Schedule' in line or 'at' in line]
                for line in schedule_line[:3]:
                    if 'at' in line.lower():
                        print(f"    Format: {line.strip()}")
            elif '* *' in panel_text:
                print("  ❌ CRON format still shows raw expression")
            else:
                print("  ? Could not determine CRON format")

            # Check Podcast Settings link
            settings_link = page.get_by_test_id('settings-link')
            if settings_link.count() > 0:
                href = settings_link.get_attribute('href')
                print(f"  Podcast Settings link: {href}")
                if href and href.startswith('/podcasts/') and '/settings' not in href:
                    print("  ✓ Link correctly points to /podcasts/{id}")
                elif href and '/dashboard/library' in href:
                    print("  ❌ Link still points to old dashboard path")
                else:
                    print(f"  ? Link format: {href}")
        else:
            print("  ⚠ Side panel not found")

        # Take final screenshot
        page.screenshot(path='/tmp/side_panel_final.png', full_page=True)

        print("\n" + "=" * 60)
        print("VERIFICATION COMPLETE")
        print("=" * 60)
        print("\nScreenshots:")
        print("  - /tmp/side_panel_open.png")
        print("  - /tmp/side_panel_final.png")

        browser.close()

if __name__ == '__main__':
    main()
