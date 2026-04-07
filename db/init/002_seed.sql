INSERT INTO users (email, password_hash, role)
VALUES
    ('admin@tplab.local', 'seeded-admin-password-hash', 'admin'),
    ('support@tplab.local', 'seeded-support-password-hash', 'support'),
    ('user1@tplab.local', 'seeded-user-password-hash', 'user')
ON CONFLICT (email) DO NOTHING;

INSERT INTO tickets (owner_id, title, body, status)
VALUES
    (3, 'Nie działa eksport PDF', 'Przycisk eksportu nie odpowiada.', 'open'),
    (3, 'Błąd logowania mobilnego', 'Aplikacja zwraca kod 500 po wpisaniu kodu 2FA.', 'open')
ON CONFLICT DO NOTHING;
