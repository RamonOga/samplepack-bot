"""Слой данных: SQLite.

Схема соответствует PLAN.md:

    settings(id, o1_text, channel_id, channel_url, admin_id)   # одна строка
    files(id, slug, button_label, description_o2, archive_path,
          size_bytes, active, created_at)
    download_log(id, user_id, file_id, ts, ok)                 # аналитика (опц.)

Все функции принимают sqlite3.Connection, поэтому слой легко тестировать на
in-memory БД и мокать в хендлерах.
"""

from __future__ import annotations

import sqlite3

from slug import slugify

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    o1_text TEXT NOT NULL DEFAULT '',
    channel_id TEXT NOT NULL DEFAULT '',
    channel_url TEXT NOT NULL DEFAULT '',
    admin_id INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,
    button_label TEXT NOT NULL,
    description_o2 TEXT NOT NULL DEFAULT '',
    archive_path TEXT NOT NULL,
    size_bytes INTEGER NOT NULL DEFAULT 0,
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS download_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    file_id INTEGER NOT NULL,
    ts TEXT NOT NULL DEFAULT (datetime('now')),
    ok INTEGER NOT NULL DEFAULT 0
);
"""


def connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.commit()


def ensure_settings(
    conn: sqlite3.Connection,
    o1_text: str,
    channel_id: str,
    channel_url: str,
    admin_id: int,
) -> None:
    """Завести единственную строку настроек (id=1), синхронизировав её с env.

    o1_text берётся из env только при первом создании; в дальнейшем сохраняется
    значение из БД. channel_id/channel_url/admin_id обновляются из env при каждом
    старте, т.к. это конфигурация деплоя.
    """
    row = conn.execute("SELECT * FROM settings WHERE id = 1").fetchone()
    if row is None:
        conn.execute(
            "INSERT INTO settings (id, o1_text, channel_id, channel_url, admin_id)"
            " VALUES (1, ?, ?, ?, ?)",
            (o1_text, channel_id, channel_url, admin_id),
        )
    else:
        new_o1 = row["o1_text"] if row["o1_text"] else o1_text
        conn.execute(
            "UPDATE settings SET o1_text = ?, channel_id = ?, channel_url = ?,"
            " admin_id = ? WHERE id = 1",
            (new_o1, channel_id, channel_url, admin_id),
        )
    conn.commit()


def get_settings(conn: sqlite3.Connection) -> sqlite3.Row:
    return conn.execute("SELECT * FROM settings WHERE id = 1").fetchone()


def make_unique_slug(conn: sqlite3.Connection, name: str) -> str:
    """Slug из названия с гарантией уникальности (добавляет -2, -3, ...)."""
    base = slugify(name)
    candidate = base
    suffix = 2
    while get_file_by_slug(conn, candidate) is not None:
        candidate = f"{base}-{suffix}"
        suffix += 1
    return candidate


def add_file(
    conn: sqlite3.Connection,
    slug: str,
    button_label: str,
    description_o2: str,
    archive_path: str,
    size_bytes: int,
) -> int:
    cur = conn.execute(
        "INSERT INTO files (slug, button_label, description_o2, archive_path,"
        " size_bytes, active) VALUES (?, ?, ?, ?, ?, 1)",
        (slug, button_label, description_o2, archive_path, size_bytes),
    )
    conn.commit()
    return int(cur.lastrowid)


def get_file_by_slug(conn: sqlite3.Connection, slug: str) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM files WHERE slug = ?", (slug,)).fetchone()


def get_file_by_id(conn: sqlite3.Connection, file_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM files WHERE id = ?", (file_id,)).fetchone()


def list_active_files(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    rows = conn.execute(
        "SELECT * FROM files WHERE active = 1 ORDER BY created_at, id"
    ).fetchall()
    return list(rows)


def list_files(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    rows = conn.execute("SELECT * FROM files ORDER BY created_at, id").fetchall()
    return list(rows)


def set_file_active(conn: sqlite3.Connection, file_id: int, active: bool) -> None:
    conn.execute(
        "UPDATE files SET active = ? WHERE id = ?", (1 if active else 0, file_id)
    )
    conn.commit()


def delete_file(conn: sqlite3.Connection, file_id: int) -> str | None:
    """Удалить запись; вернуть путь архива (его удаление с диска — на вызывающем)."""
    row = get_file_by_id(conn, file_id)
    if row is None:
        return None
    conn.execute("DELETE FROM files WHERE id = ?", (file_id,))
    conn.commit()
    return str(row["archive_path"])


def log_download(conn: sqlite3.Connection, user_id: int, file_id: int, ok: bool) -> None:
    conn.execute(
        "INSERT INTO download_log (user_id, file_id, ok) VALUES (?, ?, ?)",
        (user_id, file_id, 1 if ok else 0),
    )
    conn.commit()


def count_downloads(conn: sqlite3.Connection) -> int:
    row = conn.execute("SELECT COUNT(*) AS c FROM download_log").fetchone()
    return int(row["c"]) if row else 0
