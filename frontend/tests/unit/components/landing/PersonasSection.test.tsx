/**
 * PersonasSection Unit Tests (F091)
 */

import React from 'react';
import { render, screen } from '@testing-library/react';
import { PersonasSection } from '@/components/landing/PersonasSection';

describe('PersonasSection', () => {
  it('renders the section with correct heading', () => {
    render(<PersonasSection />);
    expect(screen.getByRole('heading', { name: 'Perfect For You' })).toBeInTheDocument();
  });

  it('renders section description', () => {
    render(<PersonasSection />);
    expect(
      screen.getByText(/Whether you're commuting, working, or just curious/)
    ).toBeInTheDocument();
  });

  it('renders 3 persona cards', () => {
    render(<PersonasSection />);
    const cards = screen.getAllByTestId('persona-card');
    expect(cards).toHaveLength(3);
  });

  it('displays The Commuter persona', () => {
    render(<PersonasSection />);
    expect(screen.getByText('The Commuter')).toBeInTheDocument();
    expect(screen.getByText(/Catch up on the drive/)).toBeInTheDocument();
    expect(screen.getByText('Tech news during your commute')).toBeInTheDocument();
  });

  it('displays The Busy Professional persona', () => {
    render(<PersonasSection />);
    expect(screen.getByText('The Busy Professional')).toBeInTheDocument();
    expect(screen.getByText(/Stay informed, save time/)).toBeInTheDocument();
    expect(screen.getByText('Key updates without endless reading')).toBeInTheDocument();
  });

  it('displays The Curious Mind persona', () => {
    render(<PersonasSection />);
    expect(screen.getByText('The Curious Mind')).toBeInTheDocument();
    expect(screen.getByText(/Explore new topics/)).toBeInTheDocument();
    expect(screen.getByText(/Discover stories you'd never have time to read/)).toBeInTheDocument();
  });

  it('applies custom className when provided', () => {
    render(<PersonasSection className="custom-class" />);
    const section = screen.getByTestId('personas-section');
    expect(section).toHaveClass('custom-class');
  });

  it('has the correct test id', () => {
    render(<PersonasSection />);
    expect(screen.getByTestId('personas-section')).toBeInTheDocument();
  });
});
