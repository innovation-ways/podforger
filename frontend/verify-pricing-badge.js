// Verify the Most Popular badge is fully visible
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
  console.log('Scrolling to pricing section...');
  await page.evaluate(() => {
    const section = document.querySelector('[data-testid="pricing-section"]');
    if (section) {
      section.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  });
  await page.waitForTimeout(1000);

  // Take screenshot
  const screenshotPath = '/mnt/c/dev/podforger/.claude/skills/webapp-testing/pricing_badge_verification.png';
  await page.screenshot({ path: screenshotPath });
  console.log(`Screenshot saved to: ${screenshotPath}`);

  // Check overflow properties
  console.log('\n=== Checking Overflow Properties ===');
  const overflowData = await page.evaluate(() => {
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
  });

  if (overflowData.error) {
    console.log(`ERROR: ${overflowData.error}`);
    await browser.close();
    process.exit(1);
  }

  console.log(`Card overflow: ${overflowData.card.overflow}`);
  console.log(`Card has 'overflow-visible' class: ${overflowData.card.hasOverflowVisible}`);
  console.log(`Main overflow: ${overflowData.main.overflow}`);
  console.log(`Main has 'overflow-x-hidden' class: ${overflowData.main.hasOverflowXHidden}`);

  // Check badge visibility
  console.log('\n=== Checking Badge Visibility ===');
  const badgeData = await page.evaluate(() => {
    const card = document.querySelector('[data-testid="pricing-card-pro"]');
    if (!card) return { error: 'Card not found' };

    const badge = card.querySelector('div.absolute.-top-5');
    if (!badge) return { error: 'Badge not found' };

    const badgeRect = badge.getBoundingClientRect();
    const cardRect = card.getBoundingClientRect();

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
      badgeExtendsAboveCard,
      badgeFullyVisible,
      distanceAboveCard: cardRect.top - badgeRect.top
    };
  });

  if (badgeData.error) {
    console.log(`ERROR: ${badgeData.error}`);
    await browser.close();
    process.exit(1);
  }

  console.log(`Badge text: '${badgeData.badge.text}'`);
  console.log(`Badge top: ${badgeData.badge.top.toFixed(2)}px`);
  console.log(`Badge height: ${badgeData.badge.height.toFixed(2)}px`);
  console.log(`Card top: ${badgeData.card.top.toFixed(2)}px`);
  console.log(`Badge extends above card: ${badgeData.badgeExtendsAboveCard}`);
  console.log(`Distance above card: ${badgeData.distanceAboveCard.toFixed(2)}px`);
  console.log(`Badge fully visible in viewport: ${badgeData.badgeFullyVisible}`);

  await browser.close();

  // Determine success
  console.log('\n=== RESULTS ===');
  let success = true;

  if (overflowData.card.overflow !== 'visible') {
    console.log('❌ FAIL: Card overflow is not "visible"');
    success = false;
  } else {
    console.log('✅ PASS: Card has overflow: visible');
  }

  if (!overflowData.main.hasOverflowXHidden) {
    console.log('❌ FAIL: Main element does not have "overflow-x-hidden" class');
    success = false;
  } else {
    console.log('✅ PASS: Main element has overflow-x-hidden');
  }

  if (!badgeData.badgeFullyVisible) {
    console.log('❌ FAIL: Badge is not fully visible (clipped)');
    success = false;
  } else {
    console.log('✅ PASS: Badge is fully visible');
  }

  if (!badgeData.badgeExtendsAboveCard) {
    console.log('❌ FAIL: Badge does not extend above card');
    success = false;
  } else {
    console.log('✅ PASS: Badge extends above card');
  }

  if (success) {
    console.log('\n🎉 ALL CHECKS PASSED! The "Most Popular" badge is fully visible.');
    process.exit(0);
  } else {
    console.log('\n💥 SOME CHECKS FAILED. See details above.');
    process.exit(1);
  }
})();
