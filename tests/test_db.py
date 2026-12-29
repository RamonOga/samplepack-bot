"""Тесты слоя данных (in-memory SQLite)."""

import db as db_module


def test_schema_created(conn):
    tables = {
        row["name"]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    }
    assert {"settings", "files", "download_log"} <= tables


def test_ensure_settings_single_row(conn):
    db_module.ensure_settings(conn, "o1", "-1001", "https://t.me/c", 7)
    db_module.ensure_settings(conn, "o1-new", "-1002", "https://t.me/c2", 8)
    rows = conn.execute("SELECT * FROM settings").fetchall()
    assert len(rows) == 1
    # o1_text перезаписывается из env при каждом вызове (как channel/admin)
    assert rows[0]["o1_text"] == "o1-new"
    # channel/admin обновляются из env
    assert rows[0]["channel_id"] == "-1002"
    assert rows[0]["admin_id"] == 8


def test_ensure_settings_overwrites_existing_o1_text(conn):
    # Имитация старого поведения: строка уже существует со старым o1_text в БД.
    db_module.ensure_settings(conn, "old-o1", "-1001", "https://t.me/c", 7)
    # Повторный вызов с новым значением env должен перезаписать o1_text.
    db_module.ensure_settings(conn, "new-o1", "-1002", "https://t.me/c2", 8)
    row = conn.execute("SELECT * FROM settings WHERE id = 1").fetchone()
    assert row["o1_text"] == "new-o1"
    assert row["channel_id"] == "-1002"
    assert row["admin_id"] == 8


def test_make_unique_slug(conn):
    first = db_module.make_unique_slug(conn, "Мой Пак")
    assert first == "moy-pak"
    db_module.add_file(conn, first, "Мой Пак", "описание", "/tmp/a.zip", 10)
    second = db_module.make_unique_slug(conn, "Мой Пак")
    assert second == "moy-pak-2"


def test_add_and_get_file(conn):
    fid = db_module.add_file(conn, "slug-1", "Label", "Description", "/tmp/f.zip", 123)
    row = db_module.get_file_by_id(conn, fid)
    assert row["slug"] == "slug-1"
    assert row["active"] == 1
    assert db_module.get_file_by_slug(conn, "slug-1")["id"] == fid
    assert db_module.get_file_by_slug(conn, "missing") is None


def test_list_active_files_only_active(conn):
    db_module.add_file(conn, "a", "A", "", "/tmp/a.zip", 1)
    db_module.add_file(conn, "b", "B", "", "/tmp/b.zip", 2)
    db_module.add_file(conn, "c", "C", "", "/tmp/c.zip", 3)
    rows = db_module.list_files(conn)
    assert len(rows) == 3
    db_module.set_file_active(conn, rows[0]["id"], False)
    active = db_module.list_active_files(conn)
    assert len(active) == 2
    assert {r["slug"] for r in active} == {"b", "c"}


def test_delete_file_returns_path(conn):
    fid = db_module.add_file(conn, "x", "X", "", "/tmp/x.zip", 5)
    path = db_module.delete_file(conn, fid)
    assert path == "/tmp/x.zip"
    assert db_module.get_file_by_id(conn, fid) is None
    assert db_module.delete_file(conn, 9999) is None


def test_download_log(conn):
    fid = db_module.add_file(conn, "y", "Y", "", "/tmp/y.zip", 5)
    db_module.log_download(conn, user_id=1, file_id=fid, ok=True)
    db_module.log_download(conn, user_id=1, file_id=fid, ok=False)
    assert db_module.count_downloads(conn) == 2
    row = conn.execute("SELECT ok FROM download_log ORDER BY id").fetchone()
    assert row["ok"] == 1
