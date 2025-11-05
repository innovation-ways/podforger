import { stopMockServer } from './mocks/server';

export default async function globalTeardown() {
  // Stop MSW server after all tests
  stopMockServer();
  console.log('✅ MSW mock server stopped');
}
