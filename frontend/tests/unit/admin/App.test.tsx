/**
 * Admin App Component Tests
 *
 * Tests for the main Admin app component including:
 * - Emotion cache configuration for CSS ordering
 * - Proper provider wrapping
 * - Theme synchronization
 *
 * Note: These tests use static file analysis rather than runtime DOM manipulation
 * to avoid jsdom limitations and ensure consistent test behavior.
 */

import fs from 'fs';
import path from 'path';

describe('Admin App Configuration', () => {
  // ============================================================================
  // App.tsx Source Code Pattern Tests
  // ============================================================================

  describe('App.tsx Code Patterns', () => {
    let appContent: string;

    beforeAll(() => {
      const appPath = path.join(process.cwd(), 'src/admin/App.tsx');
      appContent = fs.readFileSync(appPath, 'utf-8');
    });

    /**
     * CRITICAL: These tests verify the emotion cache configuration pattern
     * that prevents the @import CSS ordering error.
     *
     * Background:
     * - When MUI/emotion injects CSS at runtime, it may inject after Tailwind CSS
     * - This causes @import rules (if any) to appear after other CSS rules
     * - Using insertionPoint in emotion cache controls WHERE styles are injected
     * - The insertionPoint must be at the beginning of <head> to ensure correct order
     */

    test('should import CacheProvider from @emotion/react', () => {
      // Verify imports
      expect(appContent).toContain("CacheProvider");
      expect(appContent).toContain("@emotion/react");
    });

    test('should import createCache from @emotion/cache', () => {
      expect(appContent).toContain("createCache");
      expect(appContent).toContain("@emotion/cache");
    });

    test('should import EmotionCache type', () => {
      expect(appContent).toContain("EmotionCache");
    });

    test('should use insertionPoint in createCache', () => {
      // The cache should be created with insertionPoint
      expect(appContent).toContain("insertionPoint");
      expect(appContent).toContain("createCache({");

      // Verify insertionPoint is used as a parameter
      expect(appContent).toMatch(/createCache\s*\(\s*\{[\s\S]*?insertionPoint[\s\S]*?\}\s*\)/);
    });

    test('should have singleton pattern for emotion cache', () => {
      // Should have singleton variable
      expect(appContent).toContain("emotionCacheSingleton");
      expect(appContent).toContain("let emotionCacheSingleton");

      // Should have null initialization
      expect(appContent).toMatch(/emotionCacheSingleton[\s\S]*?=\s*null/);
    });

    test('should have getOrCreateEmotionCache function', () => {
      expect(appContent).toContain("getOrCreateEmotionCache");
      expect(appContent).toMatch(/function\s+getOrCreateEmotionCache/);
    });

    test('should check for existing singleton before creating new cache', () => {
      // Should return early if singleton exists
      expect(appContent).toMatch(/if\s*\(\s*emotionCacheSingleton\s*\)/);
      expect(appContent).toContain("return emotionCacheSingleton");
    });

    test('should create style element with data-emotion-insertion-point attribute', () => {
      // Should create style element with insertion point marker
      expect(appContent).toContain("data-emotion-insertion-point");
      expect(appContent).toContain("setAttribute");
    });

    test('should query for existing insertion point before creating new one', () => {
      // Should check for existing insertion point
      expect(appContent).toContain('querySelector');
      expect(appContent).toContain('style[data-emotion-insertion-point]');
    });

    test('should insert at beginning of head', () => {
      // Should use insertBefore with firstChild
      expect(appContent).toContain('insertBefore');
      expect(appContent).toContain('document.head.firstChild');
    });

    test('should wrap Admin component with CacheProvider', () => {
      // CacheProvider should wrap Admin
      expect(appContent).toContain("<CacheProvider");
      expect(appContent).toContain("</CacheProvider>");
    });

    test('should use useLayoutEffect for cache initialization', () => {
      // Should use useLayoutEffect (not useEffect) for DOM manipulation
      expect(appContent).toContain("useLayoutEffect");

      // Should import useLayoutEffect
      expect(appContent).toMatch(/import\s*\{[^}]*useLayoutEffect[^}]*\}/);
    });

    test('should not render until emotionCache is ready', () => {
      // Should check for emotionCache before rendering
      expect(appContent).toContain("!emotionCache");
      expect(appContent).toContain("return null");

      // Should have a condition that checks both mounted and emotionCache
      expect(appContent).toMatch(/!mounted\s*\|\|\s*!emotionCache|!emotionCache\s*\|\|\s*!mounted/);
    });

    test('should use admin-mui as cache key', () => {
      expect(appContent).toContain("'admin-mui'");
    });

    test('should have emotionCache state variable', () => {
      expect(appContent).toContain("emotionCache");
      expect(appContent).toMatch(/useState<EmotionCache\s*\|\s*null>/);
      expect(appContent).toContain("setEmotionCache");
    });
  });

  // ============================================================================
  // Admin Layout Font Loading Tests
  // ============================================================================

  describe('Admin Layout Font Loading', () => {
    let layoutContent: string;

    beforeAll(() => {
      const layoutPath = path.join(process.cwd(), 'app/admin/layout.tsx');
      layoutContent = fs.readFileSync(layoutPath, 'utf-8');
    });

    test('should load fonts via link tag in admin layout', () => {
      // Should use <link> for fonts, not @import in CSS
      expect(layoutContent).toContain('<link');
      expect(layoutContent).toContain('fonts.googleapis.com');
      expect(layoutContent).toContain('Sora');
      expect(layoutContent).toContain('JetBrains+Mono');
    });

    test('should use rel="stylesheet" for font link', () => {
      expect(layoutContent).toContain('rel="stylesheet"');
    });

    test('should NOT have actual @import CSS statements', () => {
      // Remove comments and string literals that might contain "@import"
      // We only care about actual CSS @import statements, not mentions in comments

      // Check for CSS @import syntax: @import url(...) or @import "..."
      const hasActualImport = layoutContent.match(/@import\s+(url\s*\(|['"])/i);
      expect(hasActualImport).toBeNull();
    });

    test('should export AdminLayout function', () => {
      expect(layoutContent).toContain('export default function AdminLayout');
    });

    test('should have proper TypeScript typing for children prop', () => {
      expect(layoutContent).toContain('children: React.ReactNode');
    });
  });

  // ============================================================================
  // Insertion Point Logic Tests
  // ============================================================================

  describe('Insertion Point Pattern', () => {
    let appContent: string;

    beforeAll(() => {
      const appPath = path.join(process.cwd(), 'src/admin/App.tsx');
      appContent = fs.readFileSync(appPath, 'utf-8');
    });

    test('should have comment explaining the insertion point purpose', () => {
      // Should have explanatory comments
      expect(appContent.toLowerCase()).toContain('insertion');
      expect(appContent.toLowerCase()).toMatch(/(css|style|emotion)/);
    });

    test('should create element if not found', () => {
      // Should handle the case where insertion point doesn't exist
      expect(appContent).toContain('document.createElement');
      expect(appContent).toContain("'style'");
    });

    test('should assign cache to singleton after creation', () => {
      // Should save to singleton
      expect(appContent).toContain('emotionCacheSingleton = createCache');
    });
  });
});
