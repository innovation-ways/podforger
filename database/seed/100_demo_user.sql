-- ============================================================================
-- 100_demo_user.sql - Demo User Account (OPTIONAL)
-- ============================================================================
-- Purpose: Creates a demo user for development/testing
-- Idempotent: Uses ON CONFLICT DO NOTHING - safe to run multiple times
-- Dependencies: None
--
-- DEMO CREDENTIALS:
--   Email: demo@podforger.local
--   Password: demo123
--
-- WARNING: This creates a user with a known password!
--          DO NOT run this in production environments.
-- ============================================================================

-- Demo User Account
-- Password is bcrypt hash of "demo123"
INSERT INTO users (
    email,
    hashed_password,
    is_active,
    is_verified,
    is_superuser,
    first_name,
    last_name,
    role,
    timezone,
    country,
    preferred_language,
    created_date,
    updated_date
) VALUES (
    'demo@podforger.local',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4.S6uCmKr4EYi8Wy',
    true,
    true,
    false,
    'Demo',
    'User',
    'user',
    'UTC',
    'US',
    'en',
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
) ON CONFLICT (email) DO NOTHING;

-- Demo Admin Account (optional - useful for testing admin features)
-- Password is bcrypt hash of "admin123"
INSERT INTO users (
    email,
    hashed_password,
    is_active,
    is_verified,
    is_superuser,
    first_name,
    last_name,
    role,
    timezone,
    country,
    preferred_language,
    created_date,
    updated_date
) VALUES (
    'admin@podforger.local',
    '$2b$12$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi',
    true,
    true,
    true,
    'Admin',
    'User',
    'admin',
    'UTC',
    'US',
    'en',
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
) ON CONFLICT (email) DO NOTHING;

-- ============================================================================
-- Verification Query
-- ============================================================================
SELECT
    user_id,
    email,
    first_name,
    last_name,
    role,
    is_active,
    is_verified,
    is_superuser
FROM users
WHERE email LIKE '%@podforger.local'
ORDER BY user_id;

-- ============================================================================
-- Demo Credentials Reference
-- ============================================================================
-- Demo User:
--   Email: demo@podforger.local
--   Password: demo123
--
-- Admin User:
--   Email: admin@podforger.local
--   Password: password
-- ============================================================================
