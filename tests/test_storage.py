from pathlib import Path

from otad.storage import Storage


def test_storage_init_and_user_auth(tmp_path: Path):
    db = tmp_path / "t.sqlite3"
    s = Storage(db)
    s.init_db()
    s.ensure_user("u1", "pw1", ["Admin", "Viewer"])
    user = s.authenticate("u1", "pw1")
    assert user is not None
    assert user.username == "u1"
    assert "Admin" in user.roles

