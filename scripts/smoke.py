import json
import time
import uuid
from urllib.request import Request, urlopen


def call(path, key=None):
    req = Request("http://127.0.0.1:18080/api/" + path)
    if key:
        req.method = "POST"
        req.add_header("Idempotency-Key", key)
    with urlopen(req, timeout=5) as response:
        assert response.headers["x-trace-id"]
        return json.load(response)


assert call("tickets")
token = str(uuid.uuid4())
job = call("reservations/1", token)
assert job == call("reservations/1", token)
for _ in range(30):
    state = call("status/" + job["id"])["state"]
    if state in ("confirmed", "sold_out"):
        print(state)
        break
    time.sleep(1)
else:
    raise TimeoutError("worker did not finish")
