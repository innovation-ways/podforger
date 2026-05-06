/**
 * Privacy Policy Page Tests
 *
 * Tests for the public-facing Privacy Policy page
 * ensuring content is properly rendered and accessible.
 */

import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import PrivacyPage from '@/app/privacy/page';

describe('PrivacyPage', () => {
  it('should render the Privacy Policy heading', () => {
    render(<PrivacyPage />);

    expect(screen.getByRole('heading', { level: 1, name: /privacy policy/i })).toBeInTheDocument();
  });

  it('should display the last updated date', () => {
    render(<PrivacyPage />);

    expect(screen.getByText(/last updated:/i)).toBeInTheDocument();
  });

  it('should render all major sections', () => {
    render(<PrivacyPage />);

    // Check for major section headings
    expect(screen.getByRole('heading', { name: /introduction/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /information we collect/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /how we use your information/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /data security/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /data sharing and third parties/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /your rights and choices/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /data retention/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /children's privacy/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /international data transfers/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /changes to this policy/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /contact us/i })).toBeInTheDocument();
  });

  it('should have navigation links to other legal pages', () => {
    render(<PrivacyPage />);

    // Check for links to Terms and Cookies pages
    expect(screen.getByRole('link', { name: /terms/i })).toHaveAttribute('href', '/terms');
    expect(screen.getByRole('link', { name: /cookies/i })).toHaveAttribute('href', '/cookies');
  });

  it('should have a back to home link', () => {
    render(<PrivacyPage />);

    expect(screen.getByRole('link', { name: /back to home/i })).toHaveAttribute('href', '/');
  });

  it('should have contact email links', () => {
    render(<PrivacyPage />);

    const emailLinks = screen.getAllByRole('link', { name: /privacy@podforger\.ai/i });
    expect(emailLinks.length).toBeGreaterThan(0);
    expect(emailLinks[0]).toHaveAttribute('href', 'mailto:privacy@podforger.com');
  });

  it('should render personal information collection list', () => {
    render(<PrivacyPage />);

    expect(screen.getByText(/name and email address/i)).toBeInTheDocument();
    expect(screen.getByText(/account credentials/i)).toBeInTheDocument();
    expect(screen.getByText(/payment information/i)).toBeInTheDocument();
  });

  it('should render security measures list', () => {
    render(<PrivacyPage />);

    expect(screen.getByText(/encryption of data in transit/i)).toBeInTheDocument();
    expect(screen.getByText(/secure authentication/i)).toBeInTheDocument();
  });

  it('should render user rights list', () => {
    render(<PrivacyPage />);

    expect(screen.getByText(/access:/i)).toBeInTheDocument();
    expect(screen.getByText(/correction:/i)).toBeInTheDocument();
    expect(screen.getByText(/deletion:/i)).toBeInTheDocument();
    expect(screen.getByText(/portability:/i)).toBeInTheDocument();
  });
});
