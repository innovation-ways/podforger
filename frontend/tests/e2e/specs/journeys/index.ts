/**
 * Journey Tests Index
 *
 * This directory contains user journey E2E tests that verify
 * complete user flows through the application.
 *
 * Journeys:
 * - auth.spec.ts: Login, logout, session management
 * - podcast-creation.spec.ts: Podcast wizard, management, library
 * - episode-playback.spec.ts: Episode viewing, audio player, segments
 * - subscription-upgrade.spec.ts: Plan display, upgrade flow, billing
 * - schedule-management.spec.ts: Schedule CRUD, calendar, run history
 * - settings.spec.ts: Profile, notifications, account security
 *
 * All tests use:
 * - Real frontend → Real backend → Real database
 * - Direct database manipulation via DatabaseFixture
 * - External API mocks (Stripe, Tavily, Brevo, TTS)
 */

export {};
