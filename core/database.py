import sqlite3
import os
from core.constants import DB_PATH


def get_conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.executescript("""
    -- Note giornaliere
    CREATE TABLE IF NOT EXISTS notes (
        id      INTEGER PRIMARY KEY AUTOINCREMENT,
        date    TEXT NOT NULL UNIQUE,
        content TEXT NOT NULL DEFAULT '',
        updated TEXT NOT NULL DEFAULT (datetime('now'))
    );

    -- Diario personale (protetto da password)
    CREATE TABLE IF NOT EXISTS diary (
        id      INTEGER PRIMARY KEY AUTOINCREMENT,
        date    TEXT NOT NULL UNIQUE,
        content TEXT NOT NULL DEFAULT '',
        mood    INTEGER DEFAULT 3,
        updated TEXT NOT NULL DEFAULT (datetime('now'))
    );

    -- To-do list
    CREATE TABLE IF NOT EXISTS todos (
        id       INTEGER PRIMARY KEY AUTOINCREMENT,
        title    TEXT NOT NULL,
        done     INTEGER NOT NULL DEFAULT 0,
        priority INTEGER NOT NULL DEFAULT 1,
        due_date TEXT,
        created  TEXT NOT NULL DEFAULT (datetime('now'))
    );

    -- Scadenze
    CREATE TABLE IF NOT EXISTS deadlines (
        id       INTEGER PRIMARY KEY AUTOINCREMENT,
        title    TEXT NOT NULL,
        due_date TEXT NOT NULL,
        category TEXT DEFAULT 'Generale',
        done     INTEGER NOT NULL DEFAULT 0,
        notes    TEXT DEFAULT '',
        created  TEXT NOT NULL DEFAULT (datetime('now'))
    );

    -- Pagamenti programmati
    CREATE TABLE IF NOT EXISTS payments (
        id        INTEGER PRIMARY KEY AUTOINCREMENT,
        title     TEXT NOT NULL,
        amount    REAL NOT NULL,
        due_date  TEXT NOT NULL,
        recurrent INTEGER NOT NULL DEFAULT 0,
        period    TEXT DEFAULT 'mensile',
        done      INTEGER NOT NULL DEFAULT 0,
        notes     TEXT DEFAULT ''
    );

    -- Raccolte lista spesa (ogni raccolta ha un nome)
    CREATE TABLE IF NOT EXISTS shopping_lists (
        id      INTEGER PRIMARY KEY AUTOINCREMENT,
        name    TEXT NOT NULL,
        created TEXT NOT NULL DEFAULT (datetime('now'))
    );

    -- Articoli dentro ogni lista spesa
    CREATE TABLE IF NOT EXISTS shopping_items (
        id       INTEGER PRIMARY KEY AUTOINCREMENT,
        list_id  INTEGER NOT NULL REFERENCES shopping_lists(id) ON DELETE CASCADE,
        name     TEXT NOT NULL,
        category TEXT DEFAULT 'Altro',
        qty      TEXT DEFAULT '1',
        done     INTEGER NOT NULL DEFAULT 0,
        done_at  TEXT
    );

    -- Impegni unificati (studio, lavoro, personale)
    CREATE TABLE IF NOT EXISTS impegni (
        id       INTEGER PRIMARY KEY AUTOINCREMENT,
        title    TEXT NOT NULL,
        tipo     TEXT NOT NULL DEFAULT 'Personale',
        date     TEXT NOT NULL,
        start_h  TEXT DEFAULT '',
        end_h    TEXT DEFAULT '',
        location TEXT DEFAULT '',
        notes    TEXT DEFAULT '',
        recurrent INTEGER NOT NULL DEFAULT 0,
        color    TEXT DEFAULT '#534AB7'
    );

    -- Calendario eventi (sync iCloud)
    CREATE TABLE IF NOT EXISTS calendar_events (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        title       TEXT NOT NULL,
        date        TEXT NOT NULL,
        start_h     TEXT DEFAULT '',
        end_h       TEXT DEFAULT '',
        all_day     INTEGER NOT NULL DEFAULT 0,
        location    TEXT DEFAULT '',
        notes       TEXT DEFAULT '',
        icloud_uid  TEXT DEFAULT '',
        color       TEXT DEFAULT '#185FA5',
        created     TEXT NOT NULL DEFAULT (datetime('now'))
    );

    -- Registro esami
    CREATE TABLE IF NOT EXISTS exams (
        id       INTEGER PRIMARY KEY AUTOINCREMENT,
        subject  TEXT NOT NULL,
        credits  INTEGER NOT NULL DEFAULT 6,
        grade    REAL,
        passed   INTEGER NOT NULL DEFAULT 0,
        date     TEXT,
        notes    TEXT DEFAULT ''
    );

    -- Tracker abitudini
    CREATE TABLE IF NOT EXISTS habits (
        id     INTEGER PRIMARY KEY AUTOINCREMENT,
        name   TEXT NOT NULL,
        icon   TEXT DEFAULT 'star',
        color  TEXT DEFAULT '#1D9E75',
        active INTEGER NOT NULL DEFAULT 1
    );
    CREATE TABLE IF NOT EXISTS habit_logs (
        id       INTEGER PRIMARY KEY AUTOINCREMENT,
        habit_id INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
        date     TEXT NOT NULL,
        UNIQUE(habit_id, date)
    );

    -- Letture (file o link, raggruppate per categoria)
    CREATE TABLE IF NOT EXISTS books (
        id       INTEGER PRIMARY KEY AUTOINCREMENT,
        title    TEXT NOT NULL,
        author   TEXT DEFAULT '',
        category TEXT DEFAULT 'Altro',
        status   TEXT DEFAULT 'da_leggere',
        source_type TEXT DEFAULT 'manuale',
        file_path   TEXT DEFAULT '',
        link        TEXT DEFAULT '',
        rating   INTEGER,
        notes    TEXT DEFAULT ''
    );

    -- Watchlist film/serie
    CREATE TABLE IF NOT EXISTS watchlist (
        id     INTEGER PRIMARY KEY AUTOINCREMENT,
        title  TEXT NOT NULL,
        kind   TEXT DEFAULT 'film',
        status TEXT DEFAULT 'da_vedere',
        rating INTEGER,
        notes  TEXT DEFAULT ''
    );

    -- Segnalibri link
    CREATE TABLE IF NOT EXISTS bookmarks (
        id      INTEGER PRIMARY KEY AUTOINCREMENT,
        title   TEXT NOT NULL,
        url     TEXT NOT NULL,
        tags    TEXT DEFAULT '',
        created TEXT NOT NULL DEFAULT (datetime('now'))
    );

    -- Impostazioni app (chiave-valore)
    CREATE TABLE IF NOT EXISTS app_settings (
        key   TEXT PRIMARY KEY,
        value TEXT
    );
    """)
    conn.commit()
    conn.close()
    print("[DB] Database inizializzato correttamente.")


def setting_get(key, default=None):
    try:
        conn = get_conn()
        row = conn.execute(
            "SELECT value FROM app_settings WHERE key=?", (key,)).fetchone()
        conn.close()
        return row["value"] if row else default
    except Exception:
        return default


def setting_set(key, value):
    conn = get_conn()
    conn.execute(
        "INSERT INTO app_settings(key,value) VALUES(?,?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, str(value)))
    conn.commit()
    conn.close()


def run_migrations():
    """Indici e fix schema — eseguiti ad ogni avvio, idempotenti."""
    conn = get_conn()
    migrations = [
        "CREATE INDEX IF NOT EXISTS idx_notes_date ON notes(date)",
        "CREATE INDEX IF NOT EXISTS idx_diary_date ON diary(date)",
        "CREATE INDEX IF NOT EXISTS idx_todos_done ON todos(done)",
        "CREATE INDEX IF NOT EXISTS idx_deadlines_done_date ON deadlines(done, due_date)",
        "CREATE INDEX IF NOT EXISTS idx_payments_done ON payments(done)",
        "CREATE INDEX IF NOT EXISTS idx_impegni_date ON impegni(date)",
        "CREATE INDEX IF NOT EXISTS idx_calendar_date ON calendar_events(date)",
        "CREATE INDEX IF NOT EXISTS idx_habit_logs ON habit_logs(habit_id, date)",
        "CREATE INDEX IF NOT EXISTS idx_shopping_items_list ON shopping_items(list_id, done)",
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_calendar_uid "
        "ON calendar_events(icloud_uid) WHERE icloud_uid != ''",
    ]

    # Schema fixes — ALTER TABLE idempotenti
    schema_fixes = [
        ("books", "category",    "TEXT DEFAULT 'Altro'"),
        ("books", "source_type", "TEXT DEFAULT 'manuale'"),
        ("books", "file_path",   "TEXT DEFAULT ''"),
        ("books", "link",        "TEXT DEFAULT ''"),
    ]
    for table, col, typedef in schema_fixes:
        try:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {typedef}")
        except Exception:
            pass  # colonna già esiste

    for sql in migrations:
        try:
            conn.execute(sql)
        except Exception:
            pass
    conn.commit()
    conn.close()
