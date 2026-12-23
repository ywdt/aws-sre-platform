from uuid import uuid4


def initialize(query):
    query("""CREATE TABLE IF NOT EXISTS tickets(
        id integer PRIMARY KEY, title text NOT NULL,
        stock integer NOT NULL CHECK(stock>=0))""")
    query("""CREATE TABLE IF NOT EXISTS reservations(
        id text PRIMARY KEY, token text UNIQUE NOT NULL,
        ticket integer REFERENCES tickets(id) NOT NULL,
        state text NOT NULL, context text NOT NULL, correlation text NOT NULL,
        created timestamp DEFAULT CURRENT_TIMESTAMP)""")
    query("CREATE INDEX IF NOT EXISTS pending ON reservations(created) WHERE state='pending'")
    query("INSERT INTO tickets VALUES(1,'Night Train',100),(2,'Sunday Jazz',80) ON CONFLICT DO NOTHING")


def reserve(query, ticket, token, context, correlation):
    if not query("SELECT id FROM tickets WHERE id=%s", (ticket,)).fetchone():
        raise KeyError(ticket)
    query("""INSERT INTO reservations(id,token,ticket,state,context,correlation)
             VALUES (%s,%s,%s,'pending',%s,%s) ON CONFLICT(token) DO NOTHING""",
          (str(uuid4()), token, ticket, context, correlation))
    rid, original = query("SELECT id,ticket FROM reservations WHERE token=%s", (token,)).fetchone()
    if original != ticket:
        raise ValueError("idempotency conflict")
    return rid


def process(query, lock=" FOR UPDATE SKIP LOCKED", claimed=None):
    row = query("""SELECT id,ticket,context,correlation FROM reservations
                   WHERE state='pending' ORDER BY created LIMIT 1""" + lock).fetchone()
    if not row:
        return
    rid, ticket, context, correlation = row
    if claimed is not None:
        claimed.append(rid)
    updated = query("UPDATE tickets SET stock=stock-1 WHERE id=%s AND stock>0", (ticket,))
    state = "confirmed" if updated.rowcount else "sold_out"
    query("UPDATE reservations SET state=%s WHERE id=%s", (state, rid))
    return state, context, correlation
