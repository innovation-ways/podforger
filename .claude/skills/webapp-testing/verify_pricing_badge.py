#!/usr/bin/env python3
"""Verify the Most Popular badge is fully visible on the pricing section"""

from playwright.sync_api import sync_playwright
import sys

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        # Navigate and wait for page to load
        print("Navigating to http://localhost:3000...")
        page.goto('http://localhost:3000')
        page.wait_for_load_state('networkidle')
        print("Page loaded")

        # Scroll to pricing section
        print("Scrolling to pricing section...")
        page.evaluate("""() => {
            const section = document.querySelector('[data-testid="pricing-section"]');
            if (section) {
                section.scrollIntoView({ behavior: 'smooth', block: 'center' });
            }
        }""")
        page.wait_for_timeout(1000)

        # Take screenshot
        screenshot_path = '/mnt/c/dev/podforger/.claude/skills/webapp-testing/pricing_badge_verification.png'
        page.screenshot(path=screenshot_path)
        print(f"Screenshot saved to: {screenshot_path}")

        # Check overflow properties
        print("\n=== Checking Overflow Properties ===")
        overflow_data = page.evaluate("""() => {
            const card = document.querySelector('[data-testid="pricing-card-pro"]');
            const main = document.querySelector('main');

            if (!card) return { error: 'Card not found' };

            const cardStyles = window.getComputedStyle(card);
            const mainStyles = window.getComputedStyle(main);

            return {
                card: {
                    overflow: cardStyles.overflow,
                    classes: card.className,
                    hasOverflowVisible: card.className.includes('overflow-visible')
                },
                main: {
                    overflow: mainStyles.overflow,
                    classes: main.className,
                    hasOverflowXHidden: main.className.includes('overflow-x-hidden')
                }
            };
        }""")

        if 'error' in overflow_data:
            print(f"ERROR: {overflow_data['error']}")
            browser.close()
            return 1

        print(f"Card overflow: {overflow_data['card']['overflow']}")
        print(f"Card has 'overflow-visible' class: {overflow_data['card']['hasOverflowVisible']}")
        print(f"Main overflow: {overflow_data['main']['overflow']}")
        print(f"Main has 'overflow-x-hidden' class: {overflow_data['main']['hasOverflowXHidden']}")

        # Check badge visibility
        print("\n=== Checking Badge Visibility ===")
        badge_data = page.evaluate("""() => {
            const card = document.querySelector('[data-testid="pricing-card-pro"]');
            if (!card) return { error: 'Card not found' };

            const badge = card.querySelector('div.absolute.-top-5');
            if (!badge) return { error: 'Badge not found' };

            const badgeRect = badge.getBoundingClientRect();
            const cardRect = card.getBoundingClientRect();

            // Check if badge is clipped
            const viewportHeight = window.innerHeight;
            const badgeFullyVisible = badgeRect.top >= 0 && badgeRect.bottom <= viewportHeight;
            const badgeExtendsAboveCard = badgeRect.top < cardRect.top;

            return {
                badge: {
                    top: badgeRect.top,
                    bottom: badgeRect.bottom,
                    height: badgeRect.height,
                    text: badge.textContent.trim()
                },
                card: {
                    top: cardRect.top
                },
                badgeExtendsAboveCard: badgeExtendsAboveCard,
                badgeFullyVisible: badgeFullyVisible,
                distanceAboveCard: cardRect.top - badgeRect.top
            };
        }""")

        if 'error' in badge_data:
            print(f"ERROR: {badge_data['error']}")
            browser.close()
            return 1

        print(f"Badge text: '{badge_data['badge']['text']}'")
        print(f"Badge top: {badge_data['badge']['top']:.2f}px")
        print(f"Badge height: {badge_data['badge']['height']:.2f}px")
        print(f"Card top: {badge_data['card']['top']:.2f}px")
        print(f"Badge extends above card: {badge_data['badgeExtendsAboveCard']}")
        print(f"Distance above card: {badge_data['distanceAboveCard']:.2f}px")
        print(f"Badge fully visible in viewport: {badge_data['badgeFullyVisible']}")

        browser.close()

        # Determine success
        print("\n=== RESULTS ===")
        success = True

        if overflow_data['card']['overflow'] != 'visible':
            print("❌ FAIL: Card overflow is not 'visible'")
            success = False
        else:
            print("✅ PASS: Card has overflow: visible")

        if not overflow_data['main']['hasOverflowXHidden']:
            print("❌ FAIL: Main element does not have 'overflow-x-hidden' class")
            success = False
        else:
            print("✅ PASS: Main element has overflow-x-hidden")

        if not badge_data['badgeFullyVisible']:
            print("❌ FAIL: Badge is not fully visible (clipped)")
            success = False
        else:
            print("✅ PASS: Badge is fully visible")

        if not badge_data['badgeExtendsAboveCard']:
            print("❌ FAIL: Badge does not extend above card")
            success = False
        else:
            print("✅ PASS: Badge extends above card")

        if success:
            print("\n🎉 ALL CHECKS PASSED! The 'Most Popular' badge is fully visible.")
            return 0
        else:
            print("\n💥 SOME CHECKS FAILED. See details above.")
            return 1

if __name__ == '__main__':
    sys.exit(main())
