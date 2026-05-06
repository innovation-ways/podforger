#!/usr/bin/env python3
"""
Verify Sample Podcasts Section fixes:
1. Uniform card heights
2. Properly sized cover images (not truncated)
3. "more" link inline with description
4. Pointer cursor on hover
5. Modal with About section and Casters
"""

from playwright.sync_api import sync_playwright
import time

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 900})

        print("1. Navigating to landing page...")
        page.goto('http://localhost:3000')
        page.wait_for_load_state('networkidle')

        print("2. Scrolling to Listen Now section...")
        # Find and scroll to the "Listen Now" section
        listen_now = page.locator('text=Listen Now').first
        listen_now.scroll_into_view_if_needed()
        page.wait_for_timeout(1000)

        print("3. Taking screenshot of podcast cards...")
        page.screenshot(path='/tmp/sample_podcasts_section.png', full_page=False)
        print("   Screenshot saved to /tmp/sample_podcasts_section.png")

        # Check for podcast cards
        podcast_cards = page.locator('[data-testid="podcast-card"]')
        card_count = podcast_cards.count()
        print(f"   Found {card_count} podcast cards")

        # Check for "more" buttons
        more_buttons = page.locator('[data-testid="show-more-button"]')
        more_count = more_buttons.count()
        print(f"   Found {more_count} 'more' buttons")

        if more_count > 0:
            print("4. Checking cursor style on 'more' button hover...")
            first_more = more_buttons.first
            # Get computed cursor style
            cursor = first_more.evaluate("el => getComputedStyle(el).cursor")
            print(f"   Cursor style: {cursor}")
            if cursor == "pointer":
                print("   ✓ Cursor is pointer on hover")
            else:
                print("   ✗ Cursor is not pointer")

            print("5. Clicking 'more' button to open modal...")
            first_more.click()
            page.wait_for_timeout(500)

            # Check if modal opened
            modal = page.locator('[data-testid="podcast-info-modal"]')
            if modal.is_visible():
                print("   ✓ Modal opened successfully")

                # Take screenshot of modal
                page.screenshot(path='/tmp/podcast_modal.png')
                print("   Screenshot saved to /tmp/podcast_modal.png")

                # Check for About section
                about_section = page.locator('text=About')
                if about_section.is_visible():
                    print("   ✓ About section visible")
                else:
                    print("   ✗ About section not found")

                # Check for Hosts section
                hosts_section = page.locator('text=Hosts')
                if hosts_section.is_visible():
                    print("   ✓ Hosts section visible")
                else:
                    print("   ✗ Hosts section not found")

                # Check for caster avatars
                caster_avatars = page.locator('[data-testid^="caster-avatar-"]')
                caster_count = caster_avatars.count()
                print(f"   Found {caster_count} caster avatars")

                if caster_count > 0:
                    print("6. Clicking first caster avatar to see popover...")
                    caster_avatars.first.click()
                    page.wait_for_timeout(500)

                    # Take screenshot with popover
                    page.screenshot(path='/tmp/caster_popover.png')
                    print("   Screenshot saved to /tmp/caster_popover.png")
                else:
                    print("   No casters found - API may not have casters data yet")

                # Check for Latest Episode section
                latest_ep = page.locator('text=Latest Episode')
                if latest_ep.is_visible():
                    print("   ✓ Latest Episode section visible")

                # Check for Play button
                play_btn = page.locator('[data-testid="modal-play-button"]')
                if play_btn.is_visible():
                    print("   ✓ Play button visible")
            else:
                print("   ✗ Modal did not open")
        else:
            print("   No 'more' buttons found")

        print("\n7. Verifying card heights...")
        if card_count >= 2:
            # Get heights of first two cards
            heights = []
            for i in range(min(card_count, 2)):
                card = podcast_cards.nth(i)
                box = card.bounding_box()
                if box:
                    heights.append(box['height'])
                    print(f"   Card {i+1} height: {box['height']}px")

            if len(heights) == 2:
                if abs(heights[0] - heights[1]) < 5:  # Allow 5px tolerance
                    print("   ✓ Cards have uniform height")
                else:
                    print(f"   ✗ Cards have different heights: {heights[0]}px vs {heights[1]}px")

        print("\nDone! Check screenshots in /tmp/")
        browser.close()

if __name__ == "__main__":
    main()
