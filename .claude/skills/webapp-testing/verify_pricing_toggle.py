#!/usr/bin/env python3
"""Verify the pricing section displays correctly with visible badge and toggle"""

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
        print("\nScrolling to pricing section...")
        page.evaluate("""() => {
            const section = document.querySelector('[data-testid="pricing-section"]');
            if (section) {
                section.scrollIntoView({ behavior: 'smooth', block: 'center' });
            }
        }""")
        page.wait_for_timeout(1000)

        # Take full screenshot
        screenshot_path = '/mnt/c/dev/podforger/.claude/skills/webapp-testing/pricing_complete_verification.png'
        page.screenshot(path=screenshot_path, full_page=False)
        print(f"Screenshot saved to: {screenshot_path}")

        # Check "Most Popular" badge visibility
        print("\n=== Checking 'Most Popular' Badge ===")
        badge_data = page.evaluate("""() => {
            const card = document.querySelector('[data-testid="pricing-card-pro"]');
            if (!card) return { error: 'Pro card not found' };

            const badge = card.querySelector('div.absolute.-top-5');
            if (!badge) return { error: 'Badge not found' };

            const badgeRect = badge.getBoundingClientRect();
            const cardRect = card.getBoundingClientRect();
            const viewportHeight = window.innerHeight;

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
                badgeExtendsAboveCard: badgeRect.top < cardRect.top,
                badgeFullyVisible: badgeRect.top >= 0 && badgeRect.bottom <= viewportHeight
            };
        }""")

        if 'error' in badge_data:
            print(f"❌ ERROR: {badge_data['error']}")
            browser.close()
            return 1

        print(f"Badge text: '{badge_data['badge']['text']}'")
        print(f"Badge extends above card: {badge_data['badgeExtendsAboveCard']}")
        print(f"Badge fully visible: {badge_data['badgeFullyVisible']}")

        # Check billing interval toggle visibility and styling
        print("\n=== Checking Billing Interval Toggle ===")
        toggle_data = page.evaluate("""() => {
            const toggle = document.querySelector('[data-testid="billing-interval-toggle"]');
            if (!toggle) return { error: 'Toggle container not found' };

            const switchButton = toggle.querySelector('[role="switch"]');
            if (!switchButton) return { error: 'Switch button not found' };

            const monthlyLabel = toggle.querySelector('[data-testid="billing-toggle-monthly-label"]');
            const annualLabel = toggle.querySelector('[data-testid="billing-toggle-annual-label"]');
            const savingsBadge = toggle.querySelector('[data-testid="billing-savings-badge"]');

            const switchStyles = window.getComputedStyle(switchButton);
            const switchRect = switchButton.getBoundingClientRect();

            return {
                toggle: {
                    visible: toggle.offsetWidth > 0 && toggle.offsetHeight > 0
                },
                switch: {
                    visible: switchRect.width > 0 && switchRect.height > 0,
                    width: switchRect.width,
                    height: switchRect.height,
                    background: switchStyles.background,
                    isAnnual: switchButton.getAttribute('aria-checked') === 'true'
                },
                labels: {
                    monthlyVisible: monthlyLabel ? monthlyLabel.offsetWidth > 0 : false,
                    annualVisible: annualLabel ? annualLabel.offsetWidth > 0 : false,
                    monthlyText: monthlyLabel ? monthlyLabel.textContent.trim() : null,
                    annualText: annualLabel ? annualLabel.textContent.trim() : null
                },
                savingsBadge: {
                    visible: savingsBadge ? savingsBadge.offsetWidth > 0 : false,
                    text: savingsBadge ? savingsBadge.textContent.trim() : null
                }
            };
        }""")

        if 'error' in toggle_data:
            print(f"❌ ERROR: {toggle_data['error']}")
            browser.close()
            return 1

        print(f"Toggle visible: {toggle_data['toggle']['visible']}")
        print(f"Switch visible: {toggle_data['switch']['visible']}")
        print(f"Switch size: {toggle_data['switch']['width']:.0f}x{toggle_data['switch']['height']:.0f}px")
        print(f"Switch state (annual): {toggle_data['switch']['isAnnual']}")
        print(f"Monthly label: '{toggle_data['labels']['monthlyText']}' (visible: {toggle_data['labels']['monthlyVisible']})")
        print(f"Annual label: '{toggle_data['labels']['annualText']}' (visible: {toggle_data['labels']['annualVisible']})")
        print(f"Savings badge: '{toggle_data['savingsBadge']['text']}' (visible: {toggle_data['savingsBadge']['visible']})")

        # Test toggle interaction
        print("\n=== Testing Toggle Interaction ===")
        print("Clicking toggle switch...")
        page.click('[role="switch"]')
        page.wait_for_timeout(500)

        toggle_state_after = page.evaluate("""() => {
            const switchButton = document.querySelector('[role="switch"]');
            return switchButton.getAttribute('aria-checked') === 'true';
        }""")
        print(f"Toggle state after click (annual): {toggle_state_after}")

        browser.close()

        # Results
        print("\n=== VERIFICATION RESULTS ===")
        success = True

        # Badge checks
        if not badge_data['badgeFullyVisible']:
            print("❌ FAIL: 'Most Popular' badge is not fully visible")
            success = False
        else:
            print("✅ PASS: 'Most Popular' badge is fully visible")

        if not badge_data['badgeExtendsAboveCard']:
            print("❌ FAIL: Badge does not extend above card")
            success = False
        else:
            print("✅ PASS: Badge extends above card")

        # Toggle checks
        if not toggle_data['toggle']['visible']:
            print("❌ FAIL: Toggle container is not visible")
            success = False
        else:
            print("✅ PASS: Toggle container is visible")

        if not toggle_data['switch']['visible']:
            print("❌ FAIL: Toggle switch is not visible")
            success = False
        else:
            print("✅ PASS: Toggle switch is visible")

        if not toggle_data['labels']['monthlyVisible'] or not toggle_data['labels']['annualVisible']:
            print("❌ FAIL: Toggle labels are not visible")
            success = False
        else:
            print("✅ PASS: Toggle labels are visible")

        if not toggle_data['savingsBadge']['visible']:
            print("❌ FAIL: Savings badge is not visible")
            success = False
        else:
            print("✅ PASS: Savings badge is visible")

        # Interaction check
        if toggle_data['switch']['isAnnual'] == toggle_state_after:
            print("❌ FAIL: Toggle did not change state on click")
            success = False
        else:
            print("✅ PASS: Toggle changes state on click")

        if success:
            print('\n🎉 ALL CHECKS PASSED! Pricing section is fully functional.')
            return 0
        else:
            print('\n💥 SOME CHECKS FAILED. See details above.')
            return 1

if __name__ == '__main__':
    sys.exit(main())
