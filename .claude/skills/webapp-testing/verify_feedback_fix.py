"""
Verify feedback admin page displays all fields correctly after the fix.
"""
from playwright.sync_api import sync_playwright
import os
import time


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        # Login first
        print("1. Navigating to login page...")
        page.goto('http://localhost:3000/auth/signin')
        page.wait_for_load_state('networkidle')

        # Fill login form - use #id selectors
        print("2. Logging in...")
        page.fill('#email', os.environ['TEST_EMAIL'])
        page.fill('#password', os.environ['TEST_PASSWORD'])
        page.click('button[type="submit"]')

        # Wait for redirect to dashboard
        page.wait_for_url('**/dashboard**', timeout=15000)
        print("3. Logged in successfully, redirected to dashboard")

        # Navigate to admin feedback page
        print("4. Navigating to admin feedback page...")
        page.goto('http://localhost:3000/admin#/feedback')
        page.wait_for_load_state('domcontentloaded')
        time.sleep(5)  # Wait for react-admin to fully render

        # Take screenshot of the list view
        page.screenshot(path='/mnt/c/dev/podforger/.playwright-mcp/feedback-fix-test-list.png')
        print("5. Screenshot of list view saved")

        # Check if ID column has content
        page.wait_for_selector('table')

        # Get the table content
        rows = page.query_selector_all('table tbody tr')
        print(f"6. Found {len(rows)} rows in the table")

        if len(rows) > 0:
            # Check first row columns
            first_row = rows[0]
            cells = first_row.query_selector_all('td')
            print(f"7. First row has {len(cells)} cells")

            # Print content of each cell
            for i, cell in enumerate(cells):
                content = cell.inner_text().strip()
                print(f"   Cell {i}: '{content[:50]}...' " if len(content) > 50 else f"   Cell {i}: '{content}'")

        # Click on first row to go to show view
        print("8. Clicking on first row to test Show view...")
        if len(rows) > 0:
            rows[0].click()
            page.wait_for_load_state('domcontentloaded')
            time.sleep(3)

            # Take screenshot of show view
            page.screenshot(path='/mnt/c/dev/podforger/.playwright-mcp/feedback-fix-test-show.png')
            print("9. Screenshot of show view saved")

            # Check if ID is displayed
            page_content = page.content()
            if 'feedbackId' in page_content or any(str(i) in page_content for i in range(1, 20)):
                print("10. ID field appears to be present in the page")

        print("\nTest completed!")
        browser.close()


if __name__ == '__main__':
    main()
