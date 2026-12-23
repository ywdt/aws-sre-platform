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
    assert len(set(pool.map(submit, range(204)))) == 102
    assert list(pool.map(consume, range(102))).count("confirmed") == 100
