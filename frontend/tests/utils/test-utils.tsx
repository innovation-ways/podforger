/**
 * Test Utilities for React Testing Library
 *
 * Provides a custom render function that wraps components with necessary providers.
 * This ensures tests run with the same context as the application.
 */

import { ReactElement, ReactNode } from 'react';
import { render, RenderOptions } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

/**
 * Custom QueryClient configuration for tests
 * - Disables retries to make tests fail fast
 * - Disables cache to ensure test isolation
 */
const createTestQueryClient = () =>
  new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
        gcTime: 0,
        staleTime: 0,
      },
      mutations: {
        retry: false,
      },
    },
  });

/**
 * All providers that components need during tests
 *
 * Add new providers here as they are created in the application:
 * - AuthContext/AuthProvider
 * - ThemeContext/ThemeProvider
 * - Router context
 */
interface AllProvidersProps {
  children: ReactNode;
  queryClient?: QueryClient;
}

const AllProviders = ({ children, queryClient }: AllProvidersProps) => {
  const client = queryClient || createTestQueryClient();

  return (
    <QueryClientProvider client={client}>
      {children}
    </QueryClientProvider>
  );
};

/**
 * Custom render options
 */
interface CustomRenderOptions extends Omit<RenderOptions, 'wrapper'> {
  queryClient?: QueryClient;
}

/**
 * Custom render function that wraps components with providers
 *
 * @example
 * ```tsx
 * import { render, screen } from '@tests/utils/test-utils'
 *
 * test('renders component', () => {
 *   render(<MyComponent />)
 *   expect(screen.getByText('Hello')).toBeInTheDocument()
 * })
 * ```
 */
const customRender = (
  ui: ReactElement,
  options?: CustomRenderOptions
) => {
  const { queryClient, ...renderOptions } = options || {};

  return render(ui, {
    wrapper: ({ children }) => (
      <AllProviders queryClient={queryClient}>
        {children}
      </AllProviders>
    ),
    ...renderOptions,
  });
};

/**
 * Re-export everything from React Testing Library
 * This allows tests to import everything from one place:
 * import { render, screen, fireEvent } from '@tests/utils/test-utils'
 */
export * from '@testing-library/react';
export { customRender as render, createTestQueryClient };
