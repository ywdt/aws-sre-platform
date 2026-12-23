import json
import os
from contextlib import contextmanager

import psycopg
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from prometheus_client import Histogram, Gauge

provider = TracerProvider()
if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(timeout=2)))
trace.set_tracer_provider(provider)
tracer = trace.get_tracer("tickets")
duration = Histogram("db_query_seconds", "Database statement time")
depth = Gauge("queue_depth", "Pending jobs")


def log(event, correlation="", **fields):
    tid = trace.get_current_span().get_span_context().trace_id
    print(json.dumps(dict(event=event, correlation=correlation, trace_id=f"{tid:032x}", **fields)))


@contextmanager
def database():
    with psycopg.connect(connect_timeout=2, options="-c statement_timeout=3000") as conn:
        def query(sql, args=()):
            with duration.time(), tracer.start_as_current_span(sql.split()[0]):
                return conn.execute(sql, args)
        yield query
