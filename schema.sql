-- Smart Library database schema (SQLite)
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL,
    email         TEXT    NOT NULL UNIQUE,
    phone         TEXT    NOT NULL DEFAULT '',
    password_hash TEXT    NOT NULL,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS books (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    title         TEXT    NOT NULL,
    author        TEXT    NOT NULL,
    category      TEXT    NOT NULL,             -- display name, e.g. "AI"
    category_slug TEXT    NOT NULL,             -- matches catalogue.html?category=...
    description   TEXT    NOT NULL DEFAULT '',
    color         TEXT    NOT NULL DEFAULT '#6c4ab6',   -- cover colour used by dashboard
    icon          TEXT    NOT NULL DEFAULT '📘',        -- cover emoji used by dashboard
    price         REAL    NOT NULL DEFAULT 0 CHECK (price >= 0),  -- EGP
    pdf_url       TEXT                              -- link used by the catalogue reader
);
CREATE INDEX IF NOT EXISTS idx_books_category ON books(category_slug);

-- "My Books" list (many-to-many: users <-> books)
CREATE TABLE IF NOT EXISTS user_books (
    user_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    book_id  INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    added_at TEXT    NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (user_id, book_id)
);

-- "Favorite List" (many-to-many: users <-> books)
CREATE TABLE IF NOT EXISTS favorites (
    user_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    book_id  INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    added_at TEXT    NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (user_id, book_id)
);

-- Payment history (saved records only, no real payment processing)
CREATE TABLE IF NOT EXISTS payments (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    book_id    INTEGER REFERENCES books(id) ON DELETE SET NULL,
    title      TEXT    NOT NULL,
    amount     REAL    NOT NULL CHECK (amount >= 0),
    status     TEXT    NOT NULL DEFAULT 'completed'
                       CHECK (status IN ('completed', 'pending', 'failed')),
    created_at TEXT    NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_payments_user ON payments(user_id);
