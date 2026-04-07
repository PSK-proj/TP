INSERT INTO users (email, password_hash, role)
VALUES
    ('admin@tplab.local', 'admin1234', 'admin'),
    ('support@tplab.local', 'support1234', 'support'),
    ('user1@tplab.local', 'user1234', 'user')
ON CONFLICT (email) DO NOTHING;

INSERT INTO tickets (owner_id, title, body, status)
VALUES
    (3, 'Nie działa eksport PDF', 'Przycisk eksportu nie odpowiada.', 'open'),
    (3, 'Błąd logowania mobilnego', 'Aplikacja zwraca kod 500 po wpisaniu kodu 2FA.', 'open')
ON CONFLICT DO NOTHING;
