"""Offline fault drill. Run with PYTHONPATH=. python3 tests/recovery.py."""
import sqlite3
import tempfile
import time
from applications.store import initialize, process, reserve

with tempfile.TemporaryDirectory() as folder:
    path = folder + "/lab.sqlite"
    db = sqlite3.connect(path)

    def query(sql, args=()):
        return db.execute(sql.replace("%s", "?"), args)

    with db:
        initialize(query)
        reserve(query, 1, "replay", "", "")
    db.execute("""CREATE TEMP TRIGGER fail BEFORE UPDATE ON reservations
                  BEGIN SELECT RAISE(ABORT,'interrupted'); END""")
    start = time.perf_counter()
    try:
        with db:
            process(query, "")
    except sqlite3.IntegrityError as exc:
        assert str(exc) == "interrupted"
    else:
        raise AssertionError("fault did not fire")
    db.close()
    db = sqlite3.connect(path)
    assert query("SELECT stock FROM tickets WHERE id=1").fetchone() == (100,)
    with db:
        assert process(query, "")[0] == "confirmed"
    assert query("SELECT stock FROM tickets WHERE id=1").fetchone() == (99,)
    assert process(query, "") is None
    print(f"SQLite abort to verified retry {(time.perf_counter()-start)*1000:.3f} ms")
    db.close()
