import { setupServer } from 'msw/node';
import { handlers } from './handlers';

// Setup MSW server for Node.js environment (Playwright tests)
export const server = setupServer(...handlers);

// Start server before all tests
export function startMockServer() {
  server.listen({
    onUnhandledRequest: 'warn', // Warn on unhandled requests to catch missing mocks
  });
}

// Stop server after all tests
export function stopMockServer() {
  server.close();
}

// Reset handlers and state between tests
export function resetMockServer() {
  server.resetHandlers();
}
