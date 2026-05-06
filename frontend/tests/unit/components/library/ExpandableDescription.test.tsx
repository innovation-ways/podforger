/**
 * Unit tests for ExpandableDescription component
 * Tests truncation detection, popup functionality, and accessibility
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import React from 'react';
import { ExpandableDescription } from '@/components/library/ExpandableDescription';

// Mock the dialog component to make testing easier
vi.mock('@/components/ui/dialog', () => ({
  Dialog: ({ children, open }: { children: React.ReactNode; open: boolean }) => (
    <div data-testid="dialog" style={{ display: open ? 'block' : 'none' }}>
      {children}
    </div>
  ),
  DialogContent: ({ children }: { children: React.ReactNode }) => (
    <div data-testid="dialog-content">{children}</div>
  ),
  DialogHeader: ({ children }: { children: React.ReactNode }) => (
    <div data-testid="dialog-header">{children}</div>
  ),
  DialogTitle: ({ children }: { children: React.ReactNode }) => (
    <h2 data-testid="dialog-title">{children}</h2>
  ),
  DialogDescription: ({ children, asChild }: { children: React.ReactNode; asChild?: boolean }) => {
    if (asChild && React.isValidElement(children)) {
      return children;
    }
    return <div data-testid="dialog-description">{children}</div>;
  },
}));

describe('ExpandableDescription', () => {
  const shortText = 'This is a short description that fits easily.';
  const longText =
    'Your daily digest of the latest technology news, AI breakthroughs, and software engineering trends. Join Alex, Jordan, and Sam as they explore what\'s shaping the future of tech. This podcast covers everything from cutting-edge machine learning algorithms and deep learning frameworks to the latest developments in cloud computing infrastructure, cybersecurity threats and solutions, web3 and blockchain innovations, modern devops practices and tools, software engineering best practices, startup ecosystem updates, and programming language developments. We dive deep into technical topics while keeping discussions accessible and engaging for both experts and enthusiasts in the technology field.';

  beforeEach(() => {
    // Mock scrollHeight and clientHeight to simulate truncation
    Object.defineProperty(HTMLElement.prototype, 'scrollHeight', {
      configurable: true,
      value: 100,
    });
    Object.defineProperty(HTMLElement.prototype, 'clientHeight', {
      configurable: true,
      value: 100,
    });
  });

  afterEach(() => {
    vi.clearAllMocks();
  });

  it('renders the description text', () => {
    render(<ExpandableDescription text={shortText} />);
    expect(screen.getByText(shortText)).toBeInTheDocument();
  });

  it('does not show read more button when text is not truncated', () => {
    // Mock no truncation (scrollHeight === clientHeight)
    Object.defineProperty(HTMLElement.prototype, 'scrollHeight', {
      configurable: true,
      value: 50,
    });
    Object.defineProperty(HTMLElement.prototype, 'clientHeight', {
      configurable: true,
      value: 50,
    });

    render(<ExpandableDescription text={shortText} />);

    const button = screen.queryByLabelText('Read full description');
    expect(button).not.toBeInTheDocument();
  });

  it('shows read more button when text is truncated', () => {
    // Mock truncation (scrollHeight > clientHeight)
    Object.defineProperty(HTMLElement.prototype, 'scrollHeight', {
      configurable: true,
      value: 200,
    });
    Object.defineProperty(HTMLElement.prototype, 'clientHeight', {
      configurable: true,
      value: 72,
    });

    const { rerender } = render(<ExpandableDescription text={longText} />);

    // Force a rerender to trigger the useEffect
    rerender(<ExpandableDescription text={longText} />);

    waitFor(() => {
      const button = screen.getByLabelText('Read full description');
      expect(button).toBeInTheDocument();
      expect(button).toHaveTextContent('...');
      expect(button).toHaveTextContent('read more');
    });
  });

  it('opens dialog when read more button is clicked', async () => {
    // Mock truncation
    Object.defineProperty(HTMLElement.prototype, 'scrollHeight', {
      configurable: true,
      value: 200,
    });
    Object.defineProperty(HTMLElement.prototype, 'clientHeight', {
      configurable: true,
      value: 72,
    });

    const { rerender } = render(<ExpandableDescription text={longText} dialogTitle="Test Title" />);

    // Force a rerender to trigger the useEffect
    rerender(<ExpandableDescription text={longText} dialogTitle="Test Title" />);

    await waitFor(() => {
      const button = screen.getByLabelText('Read full description');
      expect(button).toBeInTheDocument();
    });

    const button = screen.getByLabelText('Read full description');
    fireEvent.click(button);

    await waitFor(() => {
      const dialog = screen.getByTestId('dialog');
      expect(dialog).toHaveStyle({ display: 'block' });
      expect(screen.getByTestId('dialog-title')).toHaveTextContent('Test Title');
      expect(screen.getByText(longText)).toBeInTheDocument();
    });
  });

  it('applies custom className to description text', () => {
    const customClass = 'custom-test-class';
    const { container } = render(
      <ExpandableDescription text={shortText} className={customClass} />
    );

    const paragraph = container.querySelector('p');
    expect(paragraph).toHaveClass(customClass);
    expect(paragraph).toHaveClass('text-muted-foreground');
    expect(paragraph).toHaveClass('line-clamp-3');
  });

  it('uses default dialog title when not provided', async () => {
    // Mock truncation
    Object.defineProperty(HTMLElement.prototype, 'scrollHeight', {
      configurable: true,
      value: 200,
    });
    Object.defineProperty(HTMLElement.prototype, 'clientHeight', {
      configurable: true,
      value: 72,
    });

    const { rerender } = render(<ExpandableDescription text={longText} />);
    rerender(<ExpandableDescription text={longText} />);

    await waitFor(() => {
      const button = screen.getByLabelText('Read full description');
      fireEvent.click(button);
    });

    await waitFor(() => {
      expect(screen.getByTestId('dialog-title')).toHaveTextContent('Description');
    });
  });

  it('button has correct styling classes', async () => {
    // Mock truncation
    Object.defineProperty(HTMLElement.prototype, 'scrollHeight', {
      configurable: true,
      value: 200,
    });
    Object.defineProperty(HTMLElement.prototype, 'clientHeight', {
      configurable: true,
      value: 72,
    });

    const { rerender } = render(<ExpandableDescription text={longText} />);
    rerender(<ExpandableDescription text={longText} />);

    await waitFor(() => {
      const button = screen.getByLabelText('Read full description');
      expect(button).toHaveClass('text-emerald-500');
      expect(button).toHaveClass('hover:text-emerald-400');
      expect(button).toHaveClass('cursor-pointer');
    });
  });

  it('preserves whitespace in dialog description', async () => {
    const textWithNewlines = 'Line 1\n\nLine 2\n\nLine 3';

    // Mock truncation
    Object.defineProperty(HTMLElement.prototype, 'scrollHeight', {
      configurable: true,
      value: 200,
    });
    Object.defineProperty(HTMLElement.prototype, 'clientHeight', {
      configurable: true,
      value: 72,
    });

    const { rerender } = render(<ExpandableDescription text={textWithNewlines} />);
    rerender(<ExpandableDescription text={textWithNewlines} />);

    await waitFor(() => {
      const button = screen.getByLabelText('Read full description');
      fireEvent.click(button);
    });

    await waitFor(() => {
      const description = screen.getByText(textWithNewlines);
      expect(description).toHaveClass('whitespace-pre-wrap');
    });
  });
});
