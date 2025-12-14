"""Script to replicate the episode display issue"""
from playwright.sync_api import sync_playwright
import time

def test_episode_display():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        # Navigate to login page
        print("Navigating to login page...")
        page.goto('http://localhost:3000/auth/signin')
        page.wait_for_load_state('networkidle')

        # Take screenshot of login page
        page.screenshot(path='/tmp/01_login_page.png', full_page=True)
        print("Screenshot saved: /tmp/01_login_page.png")

        # Fill in login credentials
        print("Logging in...")
        page.fill('input[name="email"]', 'sergio.gaspar@innovation-ways.com')
        page.fill('input[name="password"]', 'Jobe.4ever.123')

        # Click sign in button
        page.click('button[type="submit"]')

        # Wait for navigation to complete
        page.wait_for_load_state('networkidle')
        time.sleep(2)  # Additional wait for auth to complete

        # Take screenshot after login
        page.screenshot(path='/tmp/02_after_login.png', full_page=True)
        print(f"After login URL: {page.url}")
        print("Screenshot saved: /tmp/02_after_login.png")

        # Navigate to My Podcasts / Library
        print("Navigating to My Podcasts...")
        page.goto('http://localhost:3000/dashboard/library')
        page.wait_for_load_state('networkidle')
        time.sleep(2)

        # Take screenshot of library page
        page.screenshot(path='/tmp/03_library_page.png', full_page=True)
        print("Screenshot saved: /tmp/03_library_page.png")

        # Print page content to understand structure
        content = page.content()

        # Look for podcast cards with episode counts
        print("\n--- Looking for podcasts and episode counts ---")

        # Find all podcast-related elements
        podcast_cards = page.locator('[class*="podcast"], [class*="card"]').all()
        print(f"Found {len(podcast_cards)} potential podcast card elements")

        # Look for Innovation Ways Podcast
        innovation_podcast = page.locator('text=Innovation Ways Podcast').first
        if innovation_podcast.is_visible():
            print("Found 'Innovation Ways Podcast'")
            # Get parent card to see episode count
            parent = innovation_podcast.locator('xpath=ancestor::*[contains(@class, "card") or contains(@class, "podcast")]').first
            if parent.count() > 0:
                card_text = parent.inner_text()
                print(f"Card content:\n{card_text[:500]}")

        # Look for any element showing "9 episodes" or episode counts
        episode_counts = page.locator('text=/\\d+\\s*episode/i').all()
        print(f"\nFound {len(episode_counts)} episode count elements:")
        for i, elem in enumerate(episode_counts):
            try:
                text = elem.inner_text()
                print(f"  {i+1}. {text}")
            except:
                pass

        # Click on Innovation Ways Podcast
        print("\n--- Clicking on Innovation Ways Podcast ---")
        page.click('text=Innovation Ways Podcast')
        page.wait_for_load_state('networkidle')
        time.sleep(2)

        # Take screenshot of podcast detail page
        page.screenshot(path='/tmp/04_podcast_detail.png', full_page=True)
        print(f"Podcast detail URL: {page.url}")
        print("Screenshot saved: /tmp/04_podcast_detail.png")

        # Count episodes on the detail page
        print("\n--- Counting episodes on detail page ---")

        # Look for episode elements
        episode_elements = page.locator('[class*="episode"]').all()
        print(f"Found {len(episode_elements)} elements with 'episode' in class")

        # Look for episode cards/items
        episode_cards = page.locator('[class*="EpisodeCard"], [class*="episode-card"], [data-testid*="episode"]').all()
        print(f"Found {len(episode_cards)} episode card elements")

        # Look for any list items that might be episodes
        list_items = page.locator('article, [role="listitem"], [class*="item"]').all()
        print(f"Found {len(list_items)} potential list items")

        # Get page content for debugging
        page_text = page.inner_text('body')
        print(f"\n--- Page text (first 2000 chars) ---\n{page_text[:2000]}")

        browser.close()
        print("\nTest complete!")

if __name__ == "__main__":
    test_episode_display()
