/**
 * Admin Theme Tests
 *
 * Tests for theme configuration including:
 * - CSS @import rule validation (prevents MUI/emotion conflicts)
 * - Theme structure verification
 *
 * Note: These tests use file content analysis rather than direct imports
 * to avoid issues with react-admin/MUI module resolution in vitest.
 */

import fs from 'fs';
import path from 'path';

describe('Admin Theme', () => {
  let themeContent: string;

  beforeAll(() => {
    const themePath = path.join(process.cwd(), 'src/admin/theme.ts');
    themeContent = fs.readFileSync(themePath, 'utf-8');
  });

  // ============================================================================
  // CSS Import Rule Tests (Critical for MUI/emotion/Tailwind compatibility)
  // ============================================================================

  describe('MuiCssBaseline styleOverrides', () => {
    /**
     * CRITICAL: This test prevents the @import CSS error from returning.
     *
     * Background:
     * - MUI injects CSS via emotion at runtime after other CSS rules
     * - CSS @import rules MUST come before all other rules per CSS spec
     * - When MuiCssBaseline.styleOverrides contains @import, it gets injected
     *   at runtime in the middle of the stylesheet, breaking CSS parsing
     * - This causes: "@import rules can't be after other rules" error
     *
     * Solution:
     * - Load fonts via <link> tags in layout.tsx (works correctly)
     * - Never use @import in MuiCssBaseline.styleOverrides
     */

    test('should NOT contain @import url() for Google Fonts', () => {
      // Check for problematic @import pattern in the styleOverrides section
      // The styleOverrides is a template literal starting after "styleOverrides: `"

      // Find the MuiCssBaseline section
      const cssBaselineMatch = themeContent.match(/MuiCssBaseline:\s*\{[\s\S]*?styleOverrides:\s*`([\s\S]*?)`/);

      expect(cssBaselineMatch).not.toBeNull();

      if (cssBaselineMatch) {
        const styleOverridesContent = cssBaselineMatch[1];

        // Check for the actual problematic CSS @import syntax (not just in comments)
        // The regex matches @import followed by url( which is the problematic pattern
        expect(styleOverridesContent).not.toMatch(/@import\s+url\s*\(/i);

        // Also check for @import followed by quotes (another CSS import pattern)
        expect(styleOverridesContent).not.toMatch(/@import\s+['"][^'"]*fonts\.googleapis/i);

        // Check for any fonts.googleapis.com reference as actual CSS (not in comment)
        // Comments start with /* or //
        const nonCommentContent = styleOverridesContent.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/.*$/gm, '');
        expect(nonCommentContent).not.toContain('fonts.googleapis.com');
      }
    });

    test('should contain comment explaining font loading approach', () => {
      // Verify the comment exists that explains the solution
      const cssBaselineMatch = themeContent.match(/MuiCssBaseline:\s*\{[\s\S]*?styleOverrides:\s*`([\s\S]*?)`/);

      expect(cssBaselineMatch).not.toBeNull();

      if (cssBaselineMatch) {
        const styleOverridesContent = cssBaselineMatch[1];

        // The comment should explain fonts are loaded via <link> tags
        expect(styleOverridesContent).toContain('Fonts');
        expect(styleOverridesContent.toLowerCase()).toContain('link');
        expect(styleOverridesContent.toLowerCase()).toContain('@import');
        expect(styleOverridesContent.toLowerCase()).toContain('conflict');
      }
    });

    test('should still define CSS custom properties for fonts', () => {
      // Ensure --font-mono CSS variable is defined
      const cssBaselineMatch = themeContent.match(/MuiCssBaseline:\s*\{[\s\S]*?styleOverrides:\s*`([\s\S]*?)`/);

      expect(cssBaselineMatch).not.toBeNull();

      if (cssBaselineMatch) {
        const styleOverridesContent = cssBaselineMatch[1];

        // Should define the font variable
        expect(styleOverridesContent).toContain('--font-mono');
        expect(styleOverridesContent).toContain('JetBrains Mono');
      }
    });
  });

  // ============================================================================
  // Theme Structure Tests
  // ============================================================================

  describe('Theme Structure', () => {
    test('should export darkTheme', () => {
      expect(themeContent).toContain('export const darkTheme');
    });

    test('should export lightTheme', () => {
      expect(themeContent).toContain('export const lightTheme');
    });

    test('should export tokens', () => {
      expect(themeContent).toContain('export { tokens }');
    });

    test('should use createTheme from MUI', () => {
      expect(themeContent).toContain("createTheme");
      expect(themeContent).toContain("@mui/material/styles");
    });

    test('should define emerald color tokens', () => {
      expect(themeContent).toContain('emerald:');
      expect(themeContent).toContain('#10b981'); // emerald.500
    });

    test('should define slate color tokens', () => {
      expect(themeContent).toContain('slate:');
      expect(themeContent).toContain('#f8fafc'); // slate.50
    });

    test('should configure Sora font family', () => {
      expect(themeContent).toContain("Sora");
      expect(themeContent).toContain("fontFamily");
    });

    test('should configure JetBrains Mono for monospace', () => {
      expect(themeContent).toContain("JetBrains Mono");
      expect(themeContent).toContain("monospace");
    });
  });

  // ============================================================================
  // Component Overrides Tests
  // ============================================================================

  describe('Component Overrides', () => {
    test('should have getComponentOverrides function', () => {
      expect(themeContent).toContain('getComponentOverrides');
      expect(themeContent).toMatch(/getComponentOverrides\s*=\s*\(/);
    });

    test('should override MuiCssBaseline', () => {
      expect(themeContent).toContain('MuiCssBaseline:');
    });

    test('should override MuiButton', () => {
      expect(themeContent).toContain('MuiButton:');
    });

    test('should override MuiCard', () => {
      expect(themeContent).toContain('MuiCard:');
    });

    test('should override MuiPaper', () => {
      expect(themeContent).toContain('MuiPaper:');
    });

    test('should override MuiTableCell', () => {
      expect(themeContent).toContain('MuiTableCell:');
    });

    test('should override MuiTextField', () => {
      expect(themeContent).toContain('MuiTextField:');
    });
  });

  // ============================================================================
  // Token System Tests
  // ============================================================================

  describe('Design Tokens', () => {
    test('should define slate color palette', () => {
      // Check various slate color definitions
      expect(themeContent).toContain("50: '#f8fafc'");
      expect(themeContent).toContain("950: '#020617'");
    });

    test('should define emerald color palette', () => {
      expect(themeContent).toContain("500: '#10b981'");
      expect(themeContent).toContain("600: '#059669'");
    });

    test('should define amber color palette for warnings', () => {
      expect(themeContent).toContain("amber:");
      expect(themeContent).toContain("#f59e0b");
    });

    test('should define rose color palette for errors', () => {
      expect(themeContent).toContain("rose:");
      expect(themeContent).toContain("#f43f5e");
    });

    test('should define sky color palette for info', () => {
      expect(themeContent).toContain("sky:");
      expect(themeContent).toContain("#0ea5e9");
    });
  });
});
