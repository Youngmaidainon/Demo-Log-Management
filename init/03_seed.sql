-- ============================================================
-- 03_seed.sql — Default users + sample alert rule
-- ============================================================
-- NOTE: Passwords are bcrypt hashes. Default passwords:
--   admin  → "admin"
--   viewer_a → "viewer"
--   viewer_b → "viewer"
-- Generate new hashes with: python -c "from passlib.hash import bcrypt; print(bcrypt.hash('YOUR_PASSWORD'))"

-- ──────────────────────────────────────────────────────────
-- Default users
-- ──────────────────────────────────────────────────────────
INSERT INTO users (username, password_hash, role, tenant) VALUES
    ('admin',    '$2b$12$au7CTs2.3Hx8ck3qS3SjYObk0hlsNDJdSbMOtv5oioXMx17cYTYlm', 'admin',  '*'),
    ('viewer_a', '$2b$12$2c8EF1nn/FSKkdvLZOvnne/Z5b4ZbhTI2Eab57HTzyNRtcQw7uQm2', 'viewer', 'demoA'),
    ('viewer_b', '$2b$12$2c8EF1nn/FSKkdvLZOvnne/Z5b4ZbhTI2Eab57HTzyNRtcQw7uQm2', 'viewer', 'demoB')
ON CONFLICT (username) DO NOTHING;

SELECT create_tenant_schema('demoA');
SELECT create_tenant_schema('demoB');

-- ──────────────────────────────────────────────────────────
-- Default alert rule: >5 failed logins from same IP in 5 min
-- ──────────────────────────────────────────────────────────
INSERT INTO alert_rules (name, description, event_type, group_by_field, window_minutes, threshold, severity, enabled)
VALUES (
    'Brute Force Detection',
    'Triggers when more than 5 failed login attempts are detected from the same source IP within a 5-minute window.',
    'login_failed',
    'src_ip',
    5,
    5,
    8,
    TRUE
)
ON CONFLICT DO NOTHING;
