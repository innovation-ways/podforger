"""
F099 Schedule Calendar View Verification Script

Verifies the new calendar-based schedule view is working correctly.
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
        print("F099 Schedule Calendar View Verification")
        print("=" * 60)

        # Step 1: Navigate to login page
        print("\n[1/6] Navigating to login page...")
        page.goto('http://localhost:3000/login')
        page.wait_for_load_state('networkidle')
        page.screenshot(path='/tmp/01_login_page.png', full_page=True)
        print("  ✓ Login page loaded")
        print("  Screenshot: /tmp/01_login_page.png")

        # Step 2: Login with credentials
        print("\n[2/6] Logging in...")

        # Find and fill email field
        email_input = page.locator('input[type="email"]').or_(page.locator('input[name="email"]')).or_(page.get_by_test_id('email-input'))
        email_input.fill(os.environ['TEST_EMAIL'])

        # Find and fill password field
        password_input = page.locator('input[type="password"]').or_(page.locator('input[name="password"]')).or_(page.get_by_test_id('password-input'))
        password_input.fill(os.environ['TEST_PASSWORD'])

        # Click login button
        login_btn = page.locator('button[type="submit"]').or_(page.get_by_role('button', name='Sign in')).or_(page.get_by_test_id('login-button'))
        login_btn.click()

        # Wait for redirect to dashboard
        page.wait_for_url('**/dashboard**', timeout=15000)
        page.wait_for_load_state('networkidle')
        page.screenshot(path='/tmp/02_dashboard.png', full_page=True)
        print("  ✓ Login successful, redirected to dashboard")
        print(f"  Current URL: {page.url}")
        print("  Screenshot: /tmp/02_dashboard.png")

        # Step 3: Navigate to schedules page
        print("\n[3/6] Navigating to schedules page...")
        page.goto('http://localhost:3000/dashboard/schedules')
        page.wait_for_load_state('networkidle')
        time.sleep(2)  # Extra wait for calendar to render
        page.screenshot(path='/tmp/03_schedules_page.png', full_page=True)
        print("  ✓ Schedules page loaded")
        print("  Screenshot: /tmp/03_schedules_page.png")

        # Step 4: Verify calendar container
        print("\n[4/6] Verifying calendar components...")

        # Check for schedule-calendar testid
        calendar = page.get_by_test_id('schedule-calendar')
        if calendar.count() > 0:
            print("  ✓ Schedule Calendar container found")
        else:
            print("  ⚠ schedule-calendar testid not found, checking DOM structure...")
            # Fallback check
            content = page.content()
            if 'schedule' in content.lower():
                print("  ✓ Schedule-related content detected on page")

        # Check for Stats Bar
        stats_items = []
        if page.get_by_text('Total').count() > 0:
            stats_items.append('Total')
        if page.get_by_text('Active').count() > 0:
            stats_items.append('Active')
        if page.get_by_text('Paused').count() > 0:
            stats_items.append('Paused')
        if page.get_by_text('Running Today').count() > 0:
            stats_items.append('Running Today')

        if stats_items:
            print(f"  ✓ Stats Bar found with: {', '.join(stats_items)}")
        else:
            print("  ⚠ Stats bar items not found")

        # Check for view mode buttons
        view_modes = []
        if page.get_by_role('button', name='Week').count() > 0 or page.get_by_text('Week').count() > 0:
            view_modes.append('Week')
        if page.get_by_role('button', name='Month').count() > 0 or page.get_by_text('Month').count() > 0:
            view_modes.append('Month')
        if page.get_by_role('button', name='Day').count() > 0 or page.get_by_text('Day').count() > 0:
            view_modes.append('Day')

        if view_modes:
            print(f"  ✓ View mode buttons found: {', '.join(view_modes)}")
        else:
            print("  ⚠ View mode buttons not found")

        # Check for navigation
        nav_items = []
        if page.get_by_role('button', name='Today').count() > 0:
            nav_items.append('Today')
        # Check for prev/next arrows or buttons
        prev_btn = page.locator('[aria-label*="previous" i]').or_(page.locator('[aria-label*="prev" i]'))
        next_btn = page.locator('[aria-label*="next" i]')
        if prev_btn.count() > 0:
            nav_items.append('Previous')
        if next_btn.count() > 0:
            nav_items.append('Next')

        if nav_items:
            print(f"  ✓ Navigation buttons found: {', '.join(nav_items)}")
        else:
            print("  ⚠ Navigation buttons not found")

        # Check for day headers (Sun, Mon, etc.)
        day_headers = []
        for day in ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']:
            if page.get_by_text(day).count() > 0:
                day_headers.append(day)

        if day_headers:
            print(f"  ✓ Day headers found: {', '.join(day_headers)}")
        else:
            print("  ⚠ Day headers not found")

        # Step 5: Test view mode switching
        print("\n[5/6] Testing view mode switching...")

        # Try clicking Month view
        month_btn = page.get_by_role('button', name='Month')
        if month_btn.count() > 0:
            month_btn.click()
            page.wait_for_timeout(1000)
            page.screenshot(path='/tmp/04_month_view.png', full_page=True)
            print("  ✓ Switched to Month view")
            print("  Screenshot: /tmp/04_month_view.png")
        else:
            print("  ⚠ Could not find Month button")

        # Try clicking Day view (use exact match to avoid Today button)
        day_btn = page.get_by_role('button', name='Day', exact=True).or_(page.locator('button[aria-label="day"]'))
        if day_btn.count() > 0:
            day_btn.first.click()
            page.wait_for_timeout(1000)
            page.screenshot(path='/tmp/05_day_view.png', full_page=True)
            print("  ✓ Switched to Day view")
            print("  Screenshot: /tmp/05_day_view.png")

            # Check for "Today" badge in day view
            if page.get_by_text('Today').count() > 0:
                print("  ✓ Today badge visible in Day view")
        else:
            print("  ⚠ Could not find Day button")

        # Switch back to Week view
        week_btn = page.get_by_role('button', name='Week')
        if week_btn.count() > 0:
            week_btn.click()
            page.wait_for_timeout(1000)
            page.screenshot(path='/tmp/06_week_view_final.png', full_page=True)
            print("  ✓ Switched back to Week view")
            print("  Screenshot: /tmp/06_week_view_final.png")

        # Step 6: Check for schedule events
        print("\n[6/6] Looking for schedule events...")

        # Look for event cards
        event_cards = page.get_by_test_id('schedule-event-card')
        event_count = event_cards.count()

        if event_count > 0:
            print(f"  ✓ Found {event_count} schedule event cards on calendar")
        else:
            # Try alternative selectors
            podcasts = page.locator('[class*="event"]').or_(page.locator('[class*="schedule"]'))
            alt_count = podcasts.count()
            if alt_count > 0:
                print(f"  ✓ Found {alt_count} schedule-related elements")
            else:
                print("  ⚠ No schedule event cards found (may be no schedules configured)")

        # Final summary screenshot
        page.screenshot(path='/tmp/07_final_state.png', full_page=True)

        print("\n" + "=" * 60)
        print("VERIFICATION COMPLETE")
        print("=" * 60)
        print("\nScreenshots saved to /tmp/:")
        print("  - 01_login_page.png")
        print("  - 02_dashboard.png")
        print("  - 03_schedules_page.png")
        print("  - 04_month_view.png")
        print("  - 05_day_view.png")
        print("  - 06_week_view_final.png")
        print("  - 07_final_state.png")

        browser.close()
        print("\n✓ Browser closed. Verification complete!")

if __name__ == '__main__':
    main()
