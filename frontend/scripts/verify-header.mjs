#!/usr/bin/env node

/**
 * Manual verification script for PublicHeader component
 * This script performs static analysis to verify the component implementation
 */

import { readFileSync } from 'fs';
import { join, dirname } from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const HEADER_PATH = join(__dirname, '../components/layout/PublicHeader.tsx');

console.log('🔍 Verifying PublicHeader component...\n');

try {
  const content = readFileSync(HEADER_PATH, 'utf-8');

  const checks = [
    {
      name: 'Client Component Directive',
      test: () => content.includes("'use client'"),
      reason: 'Must be a client component for useState',
    },
    {
      name: 'useState Import',
      test: () => content.includes('useState'),
      reason: 'Required for mobile menu state management',
    },
    {
      name: 'Mobile Menu State',
      test: () => content.includes('mobileMenuOpen') && content.includes('setMobileMenuOpen'),
      reason: 'Mobile menu state management',
    },
    {
      name: 'Microphone Icon',
      test: () => content.includes('MicIcon') || content.includes('Mic '),
      reason: 'Logo must include microphone icon',
    },
    {
      name: 'PodForger Branding',
      test: () => content.includes('PodForger'),
      reason: 'Brand name must be displayed',
    },
    {
      name: 'Features Link',
      test: () => content.includes('Features') && content.includes('#features'),
      reason: 'Navigation link to Features section',
    },
    {
      name: 'Pricing Link',
      test: () => content.includes('Pricing') && content.includes('#pricing'),
      reason: 'Navigation link to Pricing section',
    },
    {
      name: 'Demo Link',
      test: () => content.includes('Demo') && content.includes('#demo'),
      reason: 'Navigation link to Demo section',
    },
    {
      name: 'ThemeToggle Integration',
      test: () => content.includes('ThemeToggle'),
      reason: 'Theme toggle component must be integrated',
    },
    {
      name: 'Log In Button',
      test: () => content.includes('Log In') && content.includes('/auth/login'),
      reason: 'Login button linking to auth page',
    },
    {
      name: 'Sign Up Button',
      test: () => content.includes('Sign Up') && content.includes('/auth/register'),
      reason: 'Sign up button linking to registration',
    },
    {
      name: 'Sticky Header',
      test: () => content.includes('sticky') && content.includes('top-0'),
      reason: 'Header must stick to top of viewport',
    },
    {
      name: 'Backdrop Blur',
      test: () => content.includes('backdrop-blur'),
      reason: 'Glass morphism effect for modern look',
    },
    {
      name: 'Desktop Navigation Hidden on Mobile',
      test: () => content.includes('hidden md:flex'),
      reason: 'Desktop nav must be hidden on mobile',
    },
    {
      name: 'Mobile Menu Button',
      test: () => content.includes('md:hidden') && content.includes('MenuIcon'),
      reason: 'Hamburger menu button for mobile',
    },
    {
      name: 'Hamburger/Close Icon Toggle',
      test: () => content.includes('MenuIcon') && content.includes('XIcon'),
      reason: 'Menu button icon changes based on state',
    },
    {
      name: 'Smooth Scroll Handler',
      test: () => content.includes('handleSmoothScroll') && content.includes("behavior: 'smooth'"),
      reason: 'Smooth scrolling to anchor sections',
    },
    {
      name: 'Mobile Menu Conditional Render',
      test: () => content.includes('mobileMenuOpen &&'),
      reason: 'Mobile menu only renders when open',
    },
    {
      name: 'Mobile Menu Close on Link Click',
      test: () => content.includes('setMobileMenuOpen(false)'),
      reason: 'Mobile menu should close when navigation link clicked',
    },
    {
      name: 'ARIA Label for Menu Button',
      test: () => content.includes('aria-label') && (content.includes('Toggle menu') || content.includes('Open menu')),
      reason: 'Accessibility: menu button must have aria-label',
    },
    {
      name: 'ARIA Expanded Attribute',
      test: () => content.includes('aria-expanded'),
      reason: 'Accessibility: indicate menu state to screen readers',
    },
    {
      name: 'Mobile Menu Test ID',
      test: () => content.includes('data-testid="mobile-menu"'),
      reason: 'E2E testing: mobile menu must have test identifier',
    },
  ];

  let passed = 0;
  let failed = 0;

  checks.forEach((check) => {
    const result = check.test();
    if (result) {
      console.log(`✅ ${check.name}`);
      passed++;
    } else {
      console.log(`❌ ${check.name}`);
      console.log(`   Reason: ${check.reason}\n`);
      failed++;
    }
  });

  console.log(`\n${'='.repeat(60)}`);
  console.log(`📊 Results: ${passed}/${checks.length} checks passed`);
  console.log(`${'='.repeat(60)}\n`);

  if (failed === 0) {
    console.log('🎉 All verification checks passed!');
    console.log('✅ PublicHeader component meets specification requirements.\n');
    process.exit(0);
  } else {
    console.log(`⚠️  ${failed} check(s) failed.`);
    console.log('Please review and fix the issues above.\n');
    process.exit(1);
  }
} catch (_error) {
  console.error('❌ Error reading PublicHeader.tsx:');
  process.exit(1);
}
