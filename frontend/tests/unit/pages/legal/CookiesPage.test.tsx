/**
 * Cookie Policy Page Tests
 *
 * Tests for the public-facing Cookie Policy page
 * ensuring content is properly rendered and accessible.
 */

import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import CookiesPage from '@/app/cookies/page';

describe('CookiesPage', () => {
  it('should render the Cookie Policy heading', () => {
    render(<CookiesPage />);

    expect(screen.getByRole('heading', { level: 1, name: /cookie policy/i })).toBeInTheDocument();
  });

  it('should display the last updated date', () => {
    render(<CookiesPage />);

    expect(screen.getByText(/last updated:/i)).toBeInTheDocument();
  });

  it('should render all major sections', () => {
    render(<CookiesPage />);

    // Check for major section headings
    expect(screen.getByRole('heading', { name: /what are cookies\?/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /types of cookies we use/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /third-party cookies/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /managing your cookie preferences/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /similar technologies/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /updates to this policy/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /contact us/i })).toBeInTheDocument();
  });

  it('should have navigation links to other legal pages', () => {
    render(<CookiesPage />);

    // Check for links to Privacy and Terms pages
    expect(screen.getByRole('link', { name: /privacy/i })).toHaveAttribute('href', '/privacy');
    expect(screen.getByRole('link', { name: /terms/i })).toHaveAttribute('href', '/terms');
  });

  it('should have a back to home link', () => {
    render(<CookiesPage />);

    expect(screen.getByRole('link', { name: /back to home/i })).toHaveAttribute('href', '/');
  });

  it('should have contact email links', () => {
    render(<CookiesPage />);

    const emailLinks = screen.getAllByRole('link', { name: /privacy@podforger\.ai/i });
    expect(emailLinks.length).toBeGreaterThan(0);
    expect(emailLinks[0]).toHaveAttribute('href', 'mailto:privacy@podforger.com');
  });

  it('should render cookie type sections', () => {
    render(<CookiesPage />);

    expect(screen.getByRole('heading', { name: /essential cookies/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /functional cookies/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /analytics cookies/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /marketing cookies/i })).toBeInTheDocument();
  });

  it('should render essential cookies table', () => {
    render(<CookiesPage />);

    // Check for table headers
    expect(screen.getAllByRole('columnheader', { name: /cookie/i }).length).toBeGreaterThan(0);
    expect(screen.getAllByRole('columnheader', { name: /purpose/i }).length).toBeGreaterThan(0);
    expect(screen.getAllByRole('columnheader', { name: /duration/i }).length).toBeGreaterThan(0);

    // Check for specific cookies
    expect(screen.getByText('next-auth.session-token')).toBeInTheDocument();
    expect(screen.getByText('next-auth.csrf-token')).toBeInTheDocument();
  });

  it('should render functional cookies information', () => {
    render(<CookiesPage />);

    expect(screen.getByText('theme')).toBeInTheDocument();
    expect(screen.getByText(/light\/dark mode preference/i)).toBeInTheDocument();
  });

  it('should render third-party cookie information', () => {
    render(<CookiesPage />);

    expect(screen.getByText(/stripe:/i)).toBeInTheDocument();
    expect(screen.getByText(/google:/i)).toBeInTheDocument();
  });

  it('should have links to third-party privacy policies', () => {
    render(<CookiesPage />);

    expect(screen.getByRole('link', { name: /view stripe's privacy policy/i })).toHaveAttribute(
      'href',
      'https://stripe.com/privacy'
    );
    expect(screen.getByRole('link', { name: /view google's privacy policy/i })).toHaveAttribute(
      'href',
      'https://policies.google.com/privacy'
    );
  });

  it('should have links to browser cookie management instructions', () => {
    render(<CookiesPage />);

    expect(screen.getByRole('link', { name: /google chrome/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /mozilla firefox/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /safari/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /microsoft edge/i })).toBeInTheDocument();
  });

  it('should explain similar technologies', () => {
    render(<CookiesPage />);

    expect(screen.getByText(/local storage:/i)).toBeInTheDocument();
    expect(screen.getByText(/session storage:/i)).toBeInTheDocument();
  });
});
