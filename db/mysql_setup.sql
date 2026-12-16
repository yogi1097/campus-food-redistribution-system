-- ============================================================================
--  After Hours Food Service: one-time MySQL setup
--  Run this ONCE in MySQL Workbench while connected as root (or another admin).
--
--  BEFORE RUNNING: replace CHANGE_ME_TO_A_STRONG_PASSWORD (it appears twice) with
--  a password of your choice, and put the SAME password in .streamlit/secrets.toml.
--
--  The app creates its own tables and demo data the first time it starts.
-- ============================================================================

CREATE DATABASE IF NOT EXISTS after_hours
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

-- The app signs in as this account, never as root. It can only touch the after_hours database.
CREATE USER IF NOT EXISTS 'after_hours_app'@'localhost' IDENTIFIED BY 'CHANGE_ME_TO_A_STRONG_PASSWORD';
CREATE USER IF NOT EXISTS 'after_hours_app'@'127.0.0.1' IDENTIFIED BY 'CHANGE_ME_TO_A_STRONG_PASSWORD';

GRANT ALL PRIVILEGES ON after_hours.* TO 'after_hours_app'@'localhost';
GRANT ALL PRIVILEGES ON after_hours.* TO 'after_hours_app'@'127.0.0.1';
FLUSH PRIVILEGES;

-- Quick check: this should list the two accounts.
SELECT user, host FROM mysql.user WHERE user = 'after_hours_app';
