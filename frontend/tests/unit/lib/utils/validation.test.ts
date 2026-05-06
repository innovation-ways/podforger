/**
 * Unit Tests: Validation Schemas
 *
 * Tests for Zod validation schemas used in forms.
 * Part of password reset flow fix.
 */

import { describe, it, expect } from 'vitest';
import {
  registerSchema,
  loginSchema,
  resetPasswordSchema,
  newPasswordSchema
} from '@/lib/utils/validation';

describe('Validation Schemas', () => {
  describe('resetPasswordSchema (forgot password - email only)', () => {
    it('accepts valid email', () => {
      const result = resetPasswordSchema.safeParse({ email: 'test@example.com' });
      expect(result.success).toBe(true);
    });

    it('rejects empty email', () => {
      const result = resetPasswordSchema.safeParse({ email: '' });
      expect(result.success).toBe(false);
      if (!result.success) {
        expect(result.error.issues[0].message).toBe('Email is required');
      }
    });

    it('rejects invalid email format', () => {
      const result = resetPasswordSchema.safeParse({ email: 'invalid-email' });
      expect(result.success).toBe(false);
      if (!result.success) {
        expect(result.error.issues[0].message).toBe('Invalid email format');
      }
    });

    it('rejects email without domain', () => {
      const result = resetPasswordSchema.safeParse({ email: 'test@' });
      expect(result.success).toBe(false);
    });

    it('rejects email without @ symbol', () => {
      const result = resetPasswordSchema.safeParse({ email: 'testexample.com' });
      expect(result.success).toBe(false);
    });
  });

  describe('newPasswordSchema (set new password with token)', () => {
    const validPassword = 'SecurePass1!';

    it('accepts valid password and matching confirmation', () => {
      const result = newPasswordSchema.safeParse({
        password: validPassword,
        confirmPassword: validPassword,
      });
      expect(result.success).toBe(true);
    });

    it('rejects password shorter than 12 characters', () => {
      const result = newPasswordSchema.safeParse({
        password: 'Short1Pwd!a',
        confirmPassword: 'Short1Pwd!a',
      });
      expect(result.success).toBe(false);
      if (!result.success) {
        expect(result.error.issues[0].message).toContain('at least 12 characters');
      }
    });

    it('rejects password without uppercase letter', () => {
      const result = newPasswordSchema.safeParse({
        password: 'lowercase1!pwd',
        confirmPassword: 'lowercase1!pwd',
      });
      expect(result.success).toBe(false);
      if (!result.success) {
        expect(result.error.issues[0].message).toContain('uppercase letter');
      }
    });

    it('rejects password without number', () => {
      const result = newPasswordSchema.safeParse({
        password: 'NoNumbersAbcd',
        confirmPassword: 'NoNumbersAbcd',
      });
      expect(result.success).toBe(false);
      if (!result.success) {
        expect(result.error.issues[0].message).toContain('number');
      }
    });

    it('accepts password without special character (no longer required)', () => {
      const result = newPasswordSchema.safeParse({
        password: 'NoSpecial1Abc',
        confirmPassword: 'NoSpecial1Abc',
      });
      expect(result.success).toBe(true);
    });

    it('rejects mismatched passwords', () => {
      const result = newPasswordSchema.safeParse({
        password: validPassword,
        confirmPassword: 'DifferentPass1!',
      });
      expect(result.success).toBe(false);
      if (!result.success) {
        expect(result.error.issues[0].message).toContain("don't match");
      }
    });

    it('accepts various valid password formats', () => {
      const validPasswords = [
        'Password1234!a',
        'MySecurePass12',
        'Test123456789',
        'ComplexPassword9',
        'ValidPass1abcd',
      ];

      for (const password of validPasswords) {
        const result = newPasswordSchema.safeParse({
          password,
          confirmPassword: password,
        });
        expect(result.success).toBe(true);
      }
    });

    it('requires same 12-char minimum as backend ResetPasswordRequest schema', () => {
      // Backend MIN_PASSWORD_LENGTH = 12 in app/schemas/constants.py
      // This test ensures frontend and backend stay in sync
      const elevenChars = newPasswordSchema.safeParse({
        password: 'Abcdefgh1!a',
        confirmPassword: 'Abcdefgh1!a',
      });
      expect(elevenChars.success).toBe(false);

      const twelveChars = newPasswordSchema.safeParse({
        password: 'Abcdefgh1!ab',
        confirmPassword: 'Abcdefgh1!ab',
      });
      expect(twelveChars.success).toBe(true);
    });

    it('validates password strength requirements independently', () => {
      // Test each requirement independently
      const testCases = [
        { password: 'short1Pwd!a', error: '12 characters' },      // Too short (11 chars)
        { password: 'nouppercase1!pwd', error: 'uppercase' },     // No uppercase
        { password: 'NOLOWERCASE1!a', error: '' },                // Has uppercase but also lowercase implied via regex
        { password: 'NoNumbersAbcde', error: 'number' },          // No number
      ];

      for (const { password, error } of testCases) {
        if (error) {
          const result = newPasswordSchema.safeParse({
            password,
            confirmPassword: password,
          });
          expect(result.success).toBe(false);
        }
      }
    });
  });

  describe('loginSchema', () => {
    it('accepts valid email and password', () => {
      const result = loginSchema.safeParse({
        email: 'test@example.com',
        password: 'anypassword',
      });
      expect(result.success).toBe(true);
    });

    it('rejects empty email', () => {
      const result = loginSchema.safeParse({
        email: '',
        password: 'anypassword',
      });
      expect(result.success).toBe(false);
    });

    it('rejects empty password', () => {
      const result = loginSchema.safeParse({
        email: 'test@example.com',
        password: '',
      });
      expect(result.success).toBe(false);
    });
  });

  describe('registerSchema', () => {
    const validData = {
      email: 'test@example.com',
      password: 'SecurePass1234',
      confirmPassword: 'SecurePass1234',
    };

    it('accepts valid registration data', () => {
      const result = registerSchema.safeParse(validData);
      expect(result.success).toBe(true);
    });

    it('requires 12 character minimum for registration password', () => {
      const result = registerSchema.safeParse({
        ...validData,
        password: 'Short1!',
        confirmPassword: 'Short1!',
      });
      expect(result.success).toBe(false);
      if (!result.success) {
        expect(result.error.issues[0].message).toContain('12 characters');
      }
    });

    it('rejects mismatched passwords in registration', () => {
      const result = registerSchema.safeParse({
        ...validData,
        confirmPassword: 'Different123!',
      });
      expect(result.success).toBe(false);
      if (!result.success) {
        expect(result.error.issues[0].message).toContain("don't match");
      }
    });
  });
});
