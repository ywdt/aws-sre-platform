import time
from uuid import uuid4

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, Response
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

from runtime import database, depth, log, tracer
from store import reserve

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
calls = Counter("ticket_requests", "Eligible responses", ["result"])
for result in ("good", "bad"):
    calls.labels(result)
seconds = Histogram("ticket_http_seconds", "Eligible duration",
                    buckets=(.005, .01, .025, .05, .1, .2, .3, .5, 1, 2, 5))
prop = TraceContextTextMapPropagator()


@app.middleware("http")
async def telemetry(request, call_next):
    if not request.url.path.startswith("/api/"):
        return await call_next(request)
    cid = request.headers.get("x-request-id", "")[:80] or str(uuid4())
    request.state.cid = cid
    start = time.monotonic()
    with tracer.start_as_current_span(request.method, context=prop.extract(request.headers)) as span:
        try:
            response = await call_next(request)
        except Exception as exc:
            log("exception", cid, error=type(exc).__name__)
            response = Response(status_code=503)
        status = response.status_code
        span.set_attribute("http.response.status_code", status)
        if status < 400 or status >= 500 or status == 429:
            calls.labels("good" if status < 400 else "bad").inc()
            seconds.observe(time.monotonic() - start)
        response.headers["x-request-id"] = cid
        response.headers["x-trace-id"] = f"{span.get_span_context().trace_id:032x}"
        log("http", cid, status=status)
        return response


@app.get("/")
def home():
    return FileResponse("frontend/index.html")


@app.get("/health")
@app.get("/startup")
def health():
    return {"up": True}


@app.get("/ready")
def ready():
    try:
        with database() as q:
            q("SELECT 1 FROM tickets LIMIT 1")
    except Exception:
        raise HTTPException(503)
    return health()


@app.get("/metrics")
def metrics():
    try:
        with database() as q:
            depth.set(q("SELECT count(*) FROM reservations WHERE state='pending'").fetchone()[0])
    except Exception:
        depth.set(float("nan"))
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/api/tickets")
def tickets():
    with database() as q:
        return [dict(id=i, title=t, stock=n) for i, t, n in q("SELECT * FROM tickets ORDER BY id")]




@app.post("/api/reservations/{ticket}", status_code=202)
def book(ticket: int, request: Request, idempotency_key: str = Header(min_length=1, max_length=100)):
    carrier = {}
    prop.inject(carrier)
    try:
        with database() as q:
            return {"id": reserve(q, ticket, idempotency_key, carrier["traceparent"], request.state.cid)}
    except KeyError:
        raise HTTPException(404)
    except ValueError:
        raise HTTPException(409)


@app.get("/api/status/{rid}")
def status(rid: str):
    with database() as q:
        row = q("SELECT state FROM reservations WHERE id=%s", (rid,)).fetchone()
        if not row:
            raise HTTPException(404)
        return {"state": row[0]}
