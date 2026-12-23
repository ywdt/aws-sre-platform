import os
import psycopg
from psycopg import sql
from runtime import database
from store import initialize

with psycopg.connect(user="postgres", dbname="postgres", password=os.environ["ADMIN"],
                     autocommit=True, connect_timeout=3) as conn:
    conn.execute("SELECT pg_advisory_lock(4321)")
    if not conn.execute("SELECT 1 FROM pg_roles WHERE rolname='tickets'").fetchone():
        conn.execute(sql.SQL("CREATE ROLE tickets LOGIN PASSWORD {}").format(
            sql.Literal(os.environ["PGPASSWORD"])))
    if not conn.execute("SELECT 1 FROM pg_database WHERE datname='tickets'").fetchone():
        conn.execute("CREATE DATABASE tickets OWNER tickets")
    with database() as query:
        initialize(query)
