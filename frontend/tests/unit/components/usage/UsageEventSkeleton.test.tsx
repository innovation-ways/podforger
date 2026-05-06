/**
 * F094: UsageEventSkeleton Unit Tests
 */

import { describe, it, expect } from 'vitest';
import { screen } from '@testing-library/react';
import { renderWithProviders } from '@tests/utils/test-utils';
import { UsageEventSkeleton } from '@/components/usage/UsageEventSkeleton';

describe('UsageEventSkeleton', () => {
  it('should render default number of skeleton items', () => {
    renderWithProviders(<UsageEventSkeleton />);

    const skeletons = screen.getAllByTestId('usage-event-skeleton');
    expect(skeletons).toHaveLength(5);
  });

  it('should render specified number of skeleton items', () => {
    renderWithProviders(<UsageEventSkeleton count={3} />);

    const skeletons = screen.getAllByTestId('usage-event-skeleton');
    expect(skeletons).toHaveLength(3);
  });

  it('should render single skeleton item when count is 1', () => {
    renderWithProviders(<UsageEventSkeleton count={1} />);

    const skeletons = screen.getAllByTestId('usage-event-skeleton');
    expect(skeletons).toHaveLength(1);
  });

  it('should have correct structure for skeleton item', () => {
    renderWithProviders(<UsageEventSkeleton count={1} />);

    const skeleton = screen.getByTestId('usage-event-skeleton');
    expect(skeleton).toBeInTheDocument();
    expect(skeleton).toHaveClass('animate-pulse');
  });
});
