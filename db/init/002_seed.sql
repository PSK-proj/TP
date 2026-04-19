INSERT INTO users (email, password_hash, role)
VALUES
    ('admin@tplab.local', 'admin1234', 'admin'),
    ('support@tplab.local', 'support1234', 'support'),
    ('user1@tplab.local', 'user1234', 'user'),
    ('user2@tplab.local', 'user2234', 'user')
ON CONFLICT (email) DO NOTHING;

INSERT INTO tickets (owner_id, title, body, status)
SELECT id, 'Nie działa eksport PDF', 'Przycisk eksportu nie odpowiada.', 'open'
FROM users
WHERE email = 'user1@tplab.local';

INSERT INTO tickets (owner_id, title, body, status)
SELECT id, 'Błąd logowania mobilnego', 'Aplikacja zwraca kod 500 po wpisaniu kodu 2FA.', 'open'
FROM users
WHERE email = 'user1@tplab.local';

INSERT INTO tickets (owner_id, title, body, status)
SELECT id, 'Raport CRM pokazuje niepełne dane', 'W raporcie kwartalnym brakuje części rekordów.', 'open'
FROM users
WHERE email = 'user2@tplab.local';
