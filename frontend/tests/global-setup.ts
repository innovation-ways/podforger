import { startMockServer } from './mocks/server';

export default async function globalSetup() {
  // Start MSW server before all tests
  startMockServer();
  console.log('✅ MSW mock server started');
}
