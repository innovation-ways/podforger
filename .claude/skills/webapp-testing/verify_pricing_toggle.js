// Verify the pricing section displays correctly with visible badge and toggle
const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();

  // Navigate and wait
  console.log('Navigating to http://localhost:3000...');
  await page.goto('http://localhost:3000');
  await page.waitForLoadState('networkidle');
  console.log('Page loaded');

  // Scroll to pricing section
  console.log('\nScrolling to pricing section...');
  await page.evaluate(() => {
    const section = document.querySelector('[data-testid="pricing-section"]');
    if (section) {
      section.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  });
  await page.waitForTimeout(1000);

  // Take screenshot
  const screenshotPath = '/mnt/c/dev/podforger/.claude/skills/webapp-testing/pricing_complete_verification.png';
  await page.screenshot({ path: screenshotPath });
  console.log(`Screenshot saved to: ${screenshotPath}`);

  // Check "Most Popular" badge visibility
  console.log('\n=== Checking "Most Popular" Badge ===');
  const badgeData = await page.evaluate(() => {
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
  });

  if (badgeData.error) {
    console.log(`❌ ERROR: ${badgeData.error}`);
    await browser.close();
    process.exit(1);
  }

  console.log(`Badge text: '${badgeData.badge.text}'`);
  console.log(`Badge extends above card: ${badgeData.badgeExtendsAboveCard}`);
  console.log(`Badge fully visible: ${badgeData.badgeFullyVisible}`);

  // Check billing interval toggle visibility and styling
  console.log('\n=== Checking Billing Interval Toggle ===');
  const toggleData = await page.evaluate(() => {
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
  });

  if (toggleData.error) {
    console.log(`❌ ERROR: ${toggleData.error}`);
    await browser.close();
    process.exit(1);
  }

  console.log(`Toggle visible: ${toggleData.toggle.visible}`);
  console.log(`Switch visible: ${toggleData.switch.visible}`);
  console.log(`Switch size: ${toggleData.switch.width.toFixed(0)}x${toggleData.switch.height.toFixed(0)}px`);
  console.log(`Switch state (annual): ${toggleData.switch.isAnnual}`);
  console.log(`Switch background: ${toggleData.switch.background}`);
  console.log(`Monthly label: '${toggleData.labels.monthlyText}' (visible: ${toggleData.labels.monthlyVisible})`);
  console.log(`Annual label: '${toggleData.labels.annualText}' (visible: ${toggleData.labels.annualVisible})`);
  console.log(`Savings badge: '${toggleData.savingsBadge.text}' (visible: ${toggleData.savingsBadge.visible})`);

  // Test toggle interaction
  console.log('\n=== Testing Toggle Interaction ===');
  console.log('Clicking toggle switch...');
  await page.click('[role="switch"]');
  await page.waitForTimeout(500);

  const toggleStateAfter = await page.evaluate(() => {
    const switchButton = document.querySelector('[role="switch"]');
    return switchButton.getAttribute('aria-checked') === 'true';
  });
  console.log(`Toggle state after click (annual): ${toggleStateAfter}`);

  await browser.close();

  // Results
  console.log('\n=== VERIFICATION RESULTS ===');
  let success = true;

  // Badge checks
  if (!badgeData.badgeFullyVisible) {
    console.log('❌ FAIL: "Most Popular" badge is not fully visible');
    success = false;
  } else {
    console.log('✅ PASS: "Most Popular" badge is fully visible');
  }

  if (!badgeData.badgeExtendsAboveCard) {
    console.log('❌ FAIL: Badge does not extend above card');
    success = false;
  } else {
    console.log('✅ PASS: Badge extends above card');
  }

  // Toggle checks
  if (!toggleData.toggle.visible) {
    console.log('❌ FAIL: Toggle container is not visible');
    success = false;
  } else {
    console.log('✅ PASS: Toggle container is visible');
  }

  if (!toggleData.switch.visible) {
    console.log('❌ FAIL: Toggle switch is not visible');
    success = false;
  } else {
    console.log('✅ PASS: Toggle switch is visible');
  }

  if (!toggleData.labels.monthlyVisible || !toggleData.labels.annualVisible) {
    console.log('❌ FAIL: Toggle labels are not visible');
    success = false;
  } else {
    console.log('✅ PASS: Toggle labels are visible');
  }

  if (!toggleData.savingsBadge.visible) {
    console.log('❌ FAIL: Savings badge is not visible');
    success = false;
  } else {
    console.log('✅ PASS: Savings badge is visible');
  }

  // Interaction check
  if (toggleData.switch.isAnnual === toggleStateAfter) {
    console.log('❌ FAIL: Toggle did not change state on click');
    success = false;
  } else {
    console.log('✅ PASS: Toggle changes state on click');
  }

  if (success) {
    console.log('\n🎉 ALL CHECKS PASSED! Pricing section is fully functional.');
    process.exit(0);
  } else {
    console.log('\n💥 SOME CHECKS FAILED. See details above.');
    process.exit(1);
  }
})();
