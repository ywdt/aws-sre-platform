import signal
import time
from threading import Event
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from runtime import database, log, tracer
from store import process

stop = Event()
jobs = Counter("ticket_jobs", "Processing attempts", ["result"])
for result in ("good", "bad"):
    jobs.labels(result)
elapsed = Histogram("job_seconds", "Job processing duration")
heartbeat = time.monotonic()
ready = False


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        ok = time.monotonic() - heartbeat < 20 and (self.path != "/ready" or ready)
        self.send_response(200 if ok else 503)
        self.send_header("Content-Type", CONTENT_TYPE_LATEST)
        self.end_headers()
        if self.path == "/metrics":
            self.wfile.write(generate_latest())

    def log_message(self, *args):
        pass


def main():
    global heartbeat, ready
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    server = ThreadingHTTPServer(("", 8080), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    while not stop.is_set():
        heartbeat = time.monotonic()
        claimed = []
        try:
            with database() as q:
                row = process(q, claimed=claimed)
            ready = True
        except Exception as exc:
            ready = False
            log("poll_error", error=type(exc).__name__)
            if claimed:
                jobs.labels("bad").inc()
            stop.wait(1)
            continue
        if not row:
            stop.wait(.5)
            continue
        state, parent, cid = row
        ctx = TraceContextTextMapPropagator().extract({"traceparent": parent})
        with tracer.start_as_current_span("completion", context=ctx):
            jobs.labels("good").inc()
            elapsed.observe(time.monotonic() - heartbeat)
            log(state, cid)
    server.shutdown()


if __name__ == "__main__":
    main()
