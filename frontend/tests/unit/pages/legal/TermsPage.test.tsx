/**
 * Terms of Service Page Tests
 *
 * Tests for the public-facing Terms of Service page
 * ensuring content is properly rendered and accessible.
 */

import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import TermsPage from '@/app/terms/page';

describe('TermsPage', () => {
  it('should render the Terms of Service heading', () => {
    render(<TermsPage />);

    expect(screen.getByRole('heading', { level: 1, name: /terms of service/i })).toBeInTheDocument();
  });

  it('should display the last updated date', () => {
    render(<TermsPage />);

    expect(screen.getByText(/last updated:/i)).toBeInTheDocument();
  });

  it('should render all major sections', () => {
    render(<TermsPage />);

    // Check for major section headings
    expect(screen.getByRole('heading', { name: /agreement to terms/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /description of service/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /account registration/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /subscription and payments/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /acceptable use policy/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /content and intellectual property/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /third-party content and services/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /disclaimers/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /limitation of liability/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /indemnification/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /termination/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /dispute resolution/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /changes to terms/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /general provisions/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /contact us/i })).toBeInTheDocument();
  });

  it('should have navigation links to other legal pages', () => {
    render(<TermsPage />);

    // Check for links to Privacy and Cookies pages
    expect(screen.getByRole('link', { name: /privacy/i })).toHaveAttribute('href', '/privacy');
    expect(screen.getByRole('link', { name: /cookies/i })).toHaveAttribute('href', '/cookies');
  });

  it('should have a back to home link', () => {
    render(<TermsPage />);

    expect(screen.getByRole('link', { name: /back to home/i })).toHaveAttribute('href', '/');
  });

  it('should have contact email links', () => {
    render(<TermsPage />);

    const emailLinks = screen.getAllByRole('link', { name: /legal@podforger\.ai/i });
    expect(emailLinks.length).toBeGreaterThan(0);
    expect(emailLinks[0]).toHaveAttribute('href', 'mailto:legal@podforger.com');
  });

  it('should render service description list', () => {
    render(<TermsPage />);

    expect(screen.getByText(/create automated podcast episodes/i)).toBeInTheDocument();
    expect(screen.getByText(/generate multi-speaker audio/i)).toBeInTheDocument();
  });

  it('should render acceptable use policy restrictions', () => {
    render(<TermsPage />);

    expect(screen.getByText(/violate any applicable laws/i)).toBeInTheDocument();
    expect(screen.getByText(/infringe on the intellectual property/i)).toBeInTheDocument();
  });

  it('should render billing information', () => {
    render(<TermsPage />);

    // Check for billing-related content
    expect(screen.getByRole('heading', { name: /free and paid plans/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /billing/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /cancellation/i })).toBeInTheDocument();
  });

  it('should render intellectual property sections', () => {
    render(<TermsPage />);

    expect(screen.getByRole('heading', { name: /your content/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /generated content/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /podforger intellectual property/i })).toBeInTheDocument();
  });

  it('should render disclaimer text', () => {
    render(<TermsPage />);

    expect(screen.getByText(/the service is provided "as is"/i)).toBeInTheDocument();
  });
});
