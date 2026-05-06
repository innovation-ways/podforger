/**
 * HowItWorksSection Unit Tests (F091)
 */

import React from 'react';
import { render, screen } from '@testing-library/react';
import { HowItWorksSection } from '@/components/landing/HowItWorksSection';

describe('HowItWorksSection', () => {
  it('renders the section with correct heading', () => {
    render(<HowItWorksSection />);
    expect(screen.getByRole('heading', { name: 'How It Works' })).toBeInTheDocument();
  });

  it('renders 3 steps', () => {
    render(<HowItWorksSection />);
    const steps = screen.getAllByTestId('how-it-works-step');
    expect(steps).toHaveLength(3);
  });

  it('displays step titles correctly', () => {
    render(<HowItWorksSection />);
    expect(screen.getByText('Choose Your Topics')).toBeInTheDocument();
    expect(screen.getByText('We Gather & Curate')).toBeInTheDocument();
    expect(screen.getByText('Listen Anywhere')).toBeInTheDocument();
  });

  it('displays step descriptions correctly', () => {
    render(<HowItWorksSection />);
    expect(screen.getByText('Pick news categories and interests that matter to you')).toBeInTheDocument();
    expect(screen.getByText('AI finds and curates relevant stories daily')).toBeInTheDocument();
    expect(screen.getByText('Episodes ready when you are, on any device')).toBeInTheDocument();
  });

  it('has correct section id for navigation', () => {
    render(<HowItWorksSection />);
    const section = screen.getByTestId('how-it-works-section');
    expect(section).toHaveAttribute('id', 'how-it-works');
  });

  it('applies custom className when provided', () => {
    render(<HowItWorksSection className="custom-class" />);
    const section = screen.getByTestId('how-it-works-section');
    expect(section).toHaveClass('custom-class');
  });

  it('renders step numbers 1, 2, 3', () => {
    render(<HowItWorksSection />);
    expect(screen.getByText('1')).toBeInTheDocument();
    expect(screen.getByText('2')).toBeInTheDocument();
    expect(screen.getByText('3')).toBeInTheDocument();
  });
});
