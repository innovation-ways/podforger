#!/usr/bin/env python3
"""
Investigate "Most Popular" badge and podcast cards layout issues
"""

from playwright.sync_api import sync_playwright
import sys

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)  # Use headful for debugging
        page = browser.new_page()

        try:
            # Navigate to the landing page
            print("Navigating to http://localhost:3000...")
            page.goto('http://localhost:3000')
            page.wait_for_load_state('networkidle')

            # Enable dark mode
            print("Enabling dark mode...")
            theme_toggle = page.get_by_test_id('theme-toggle')
            if theme_toggle.is_visible():
                theme_toggle.click()
                page.wait_for_timeout(1000)  # Wait for theme transition

            # Navigate to pricing section
            print("Navigating to pricing section...")
            page.locator('a[href="/#pricing"]').first.click()
            page.wait_for_timeout(1000)

            # Take screenshot of pricing section
            print("Taking screenshot of pricing section...")
            page.screenshot(path='/tmp/most_popular_investigation.png')

            # Check if "Most Popular" badge exists and get its position
            most_popular = page.locator('text=Most Popular').first
            if most_popular.is_visible():
                box = most_popular.bounding_box()
                print(f"✓ 'Most Popular' badge found at position: {box}")

                # Get the parent card to see if badge is within bounds
                parent = most_popular.locator('xpath=ancestor::div[@data-pricing-card="true"]').first
                if parent.is_visible():
                    parent_box = parent.bounding_box()
                    print(f"  Parent card position: {parent_box}")

                    if box and parent_box:
                        # Check if badge top is above parent top (truncated)
                        if box['y'] < parent_box['y']:
                            print(f"  ⚠️  ISSUE: Badge is truncated! Badge top ({box['y']}) is above card top ({parent_box['y']})")
                        else:
                            print(f"  ✓ Badge is within card bounds")
            else:
                print("✗ 'Most Popular' badge not found!")

            # Navigate to Listen Now section
            print("\nNavigating to Listen Now section...")
            page.locator('a[href="/#explore"]').first.click()
            page.wait_for_timeout(1000)

            # Take screenshot of Listen Now section
            print("Taking screenshot of Listen Now section...")
            page.screenshot(path='/tmp/listen_now_investigation.png')

            # Check podcast cards
            print("Checking podcast cards...")
            cards = page.get_by_test_id('podcast-card').all()
            print(f"Found {len(cards)} podcast cards")

            for i, card in enumerate(cards[:3]):  # Check first 3 cards
                if card.is_visible():
                    box = card.bounding_box()
                    print(f"  Card {i+1} position: {box}")

                    # Check if there's a featured badge
                    featured = card.locator('text=Featured').first
                    if featured.is_visible():
                        featured_box = featured.bounding_box()
                        print(f"    Featured badge position: {featured_box}")

                        if featured_box and box:
                            # Check if badge is above card top (truncated)
                            if featured_box['y'] < box['y']:
                                print(f"    ⚠️  ISSUE: Featured badge is truncated! Badge top ({featured_box['y']}) is above card top ({box['y']})")
                            else:
                                print(f"    ✓ Featured badge is within card bounds")

            # Get carousel container info
            carousel = page.get_by_test_id('podcast-carousel').first
            if carousel.is_visible():
                carousel_classes = carousel.get_attribute('class')
                print(f"\nCarousel classes: {carousel_classes}")

                if 'pt-2' in carousel_classes:
                    print("  ✓ Carousel has pt-2 class")
                else:
                    print("  ✗ Carousel missing pt-2 class!")

            print("\nScreenshots saved:")
            print("  - /tmp/most_popular_investigation.png")
            print("  - /tmp/listen_now_investigation.png")

        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            page.screenshot(path='/tmp/error_screenshot.png')
            raise
        finally:
            browser.close()

if __name__ == '__main__':
    main()
