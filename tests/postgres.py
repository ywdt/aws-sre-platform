from concurrent.futures import ThreadPoolExecutor
from runtime import database
from store import initialize, process, reserve


def submit(i):
    with database() as q:
        return reserve(q, 1, str(i // 2), "", "")


def consume(_):
    with database() as q:
        return process(q)[0]


with database() as q:
    initialize(q)
with ThreadPoolExecutor(8) as pool:
    results = list(pool.map(submit, range(204)))
    assert results[::2] == results[1::2]
    assert len(set(results)) == 102
    states = list(pool.map(consume, range(102)))
    assert states.count("confirmed") == 100
    assert states.count("sold_out") == 2
with database() as q:
    assert process(q) is None
    assert q("SELECT stock FROM tickets ORDER BY id").fetchall() == [(0,), (80,)]
    assert q("SELECT count(*) FROM reservations WHERE state='confirmed'").fetchone() == (100,)
print("Verified 102 unique reservations, 100 confirmed, 2 sold out, queue empty")
