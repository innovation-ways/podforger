-- Create Langfuse database
-- This script runs automatically when PostgreSQL container initializes

-- Create langfuse database if it doesn't exist
SELECT 'CREATE DATABASE langfuse'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'langfuse')\gexec

-- Grant privileges to podforger user
GRANT ALL PRIVILEGES ON DATABASE langfuse TO podforger;
