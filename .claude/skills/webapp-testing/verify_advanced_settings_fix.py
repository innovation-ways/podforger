"""
Verify Advanced Settings Fix (F095)

This script verifies that:
1. Advanced Settings section is positioned correctly (after Basic Information, before Cover Art)
2. The description_llm field saves to the database correctly
"""

from playwright.sync_api import sync_playwright
import os
import sys

TEST_EMAIL = os.environ['TEST_EMAIL']
TEST_PASSWORD = os.environ['TEST_PASSWORD']
PODCAST_ID = 13
TEST_TEXT = 'E2E Test: Emphasize tech trends, avoid politics. Professional tone.'

def main():
    print("🚀 Starting Advanced Settings verification...")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)  # headless=False to see what's happening
        page = browser.new_page()

        try:
            # Step 1: Login
            print("\n📝 Step 1: Logging in...")
            page.goto('http://localhost:3000/auth/signin')
            page.wait_for_load_state('networkidle')

            page.fill('#email', TEST_EMAIL)
            page.fill('#password', TEST_PASSWORD)
            page.click('button:has-text("Sign in")')
            page.wait_for_url('**/dashboard**', timeout=15000)
            print("✅ Login successful")

            # Step 2: Navigate to My Podcasts
            print("\n📝 Step 2: Navigating to My Podcasts...")
            page.goto('http://localhost:3000/dashboard/podcasts')
            page.wait_for_load_state('networkidle')

            # Step 3: Click on "Test short podcast"
            print("\n📝 Step 3: Opening 'Test short podcast'...")
            page.click(f'a[href*="/dashboard/podcasts/{PODCAST_ID}"]')
            page.wait_for_load_state('networkidle')
            print("✅ Podcast detail page loaded")

            # Step 4: Click Edit
            print("\n📝 Step 4: Opening edit form...")
            edit_button = page.locator('button:has-text("Edit"), a:has-text("Edit")').first
            edit_button.click()
            page.wait_for_load_state('networkidle')
            page.wait_for_selector('text=Edit Podcast', timeout=10000)
            print("✅ Edit form opened")

            # Step 5: Verify section order
            print("\n📝 Step 5: Verifying section order...")
            page.wait_for_timeout(1000)  # Wait for sections to render

            # Get all section headings
            sections = page.locator('h2, h3').all()
            section_texts = []
            for section in sections:
                text = section.text_content()
                if text and any(keyword in text.lower() for keyword in ['basic information', 'advanced settings', 'cover art', 'episode segments']):
                    section_texts.append(text.strip())

            print(f"   Found sections: {section_texts}")

            # Find indices
            basic_info_idx = next((i for i, s in enumerate(section_texts) if 'basic information' in s.lower()), -1)
            advanced_idx = next((i for i, s in enumerate(section_texts) if 'advanced settings' in s.lower()), -1)
            cover_art_idx = next((i for i, s in enumerate(section_texts) if 'cover art' in s.lower()), -1)
            episode_segments_idx = next((i for i, s in enumerate(section_texts) if 'episode segments' in s.lower()), -1)

            print(f"   Basic Information: index {basic_info_idx}")
            print(f"   Advanced Settings: index {advanced_idx}")
            print(f"   Cover Art: index {cover_art_idx}")
            print(f"   Episode Segments: index {episode_segments_idx}")

            # Verify order
            if basic_info_idx == -1:
                print("❌ FAIL: Basic Information section not found")
                sys.exit(1)
            if advanced_idx == -1:
                print("❌ FAIL: Advanced Settings section not found")
                sys.exit(1)
            if cover_art_idx == -1:
                print("❌ FAIL: Cover Art section not found")
                sys.exit(1)

            if advanced_idx < basic_info_idx:
                print(f"❌ FAIL: Advanced Settings (index {advanced_idx}) should be AFTER Basic Information (index {basic_info_idx})")
                sys.exit(1)

            if advanced_idx > cover_art_idx:
                print(f"❌ FAIL: Advanced Settings (index {advanced_idx}) should be BEFORE Cover Art (index {cover_art_idx})")
                sys.exit(1)

            print("✅ Section order is correct: Basic Information → Advanced Settings → Cover Art")

            # Step 6: Verify Advanced Settings is collapsed by default
            print("\n📝 Step 6: Verifying Advanced Settings is collapsed by default...")
            ai_field = page.locator('textarea[id="description_llm"]')

            if ai_field.is_visible():
                print("❌ FAIL: AI Generation Instructions field should NOT be visible by default (collapsed)")
                sys.exit(1)

            print("✅ Advanced Settings is collapsed by default")

            # Step 7: Expand Advanced Settings
            print("\n📝 Step 7: Expanding Advanced Settings...")
            advanced_button = page.locator('button:has-text("Advanced Settings")').first
            advanced_button.click()
            page.wait_for_timeout(500)  # Wait for animation

            # Verify field is now visible
            if not ai_field.is_visible():
                print("❌ FAIL: AI Generation Instructions field should be visible after expanding")
                sys.exit(1)

            print("✅ Advanced Settings expanded successfully")

            # Step 8: Add test text
            print("\n📝 Step 8: Adding test text to AI Generation Instructions...")
            ai_field.clear()
            ai_field.fill(TEST_TEXT)

            # Verify character counter
            char_counter = page.locator(f'text=/{len(TEST_TEXT)}.*5000/')
            if not char_counter.is_visible():
                print("⚠️  Warning: Character counter not found")
            else:
                print("✅ Character counter showing correctly")

            # Step 9: Save the podcast
            print("\n📝 Step 9: Saving podcast...")
            save_button = page.locator('button:has-text("Save Changes"), button[type="submit"]:has-text("Save")').first
            save_button.click()
            page.wait_for_load_state('networkidle')
            page.wait_for_timeout(2000)  # Wait for save to complete
            print("✅ Podcast saved")

            # Step 10: Reload page and reopen edit form
            print("\n📝 Step 10: Reloading page to verify persistence...")
            page.reload()
            page.wait_for_load_state('networkidle')

            # Reopen edit form
            edit_button_after_save = page.locator('button:has-text("Edit"), a:has-text("Edit")').first
            edit_button_after_save.click()
            page.wait_for_load_state('networkidle')
            page.wait_for_selector('text=Edit Podcast', timeout=10000)

            # Step 11: Expand Advanced Settings again
            print("\n📝 Step 11: Expanding Advanced Settings to verify persisted text...")
            advanced_button_after_save = page.locator('button:has-text("Advanced Settings")').first
            advanced_button_after_save.click()
            page.wait_for_timeout(500)

            # Step 12: Verify the text persisted
            ai_field_after_save = page.locator('textarea[id="description_llm"]')
            saved_value = ai_field_after_save.input_value()

            if saved_value != TEST_TEXT:
                print(f"❌ FAIL: Text did not persist correctly")
                print(f"   Expected: {TEST_TEXT}")
                print(f"   Got: {saved_value}")
                sys.exit(1)

            print("✅ Text persisted correctly to database")

            # Success!
            print("\n" + "="*60)
            print("🎉 ALL CHECKS PASSED! Both fixes are working 100%")
            print("="*60)
            print("\n✅ Fix 1: Advanced Settings positioned correctly")
            print("✅ Fix 2: description_llm saves to database")

        except Exception as e:
            print(f"\n❌ ERROR: {str(e)}")
            page.screenshot(path='/tmp/error_screenshot.png')
            print("Screenshot saved to /tmp/error_screenshot.png")
            sys.exit(1)
        finally:
            browser.close()

if __name__ == '__main__':
    main()
