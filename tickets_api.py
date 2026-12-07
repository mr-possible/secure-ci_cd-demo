"""A local support tickets API for reviewing SonarQube findings."""

import hashlib
import os
import random
import sqlite3
from contextlib import asynccontextmanager, closing
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Query, Response
from pydantic import BaseModel, Field, StringConstraints

TicketStatus = Literal["open", "closed"]
Queue = Literal["billing", "technical", "general"]


class TicketCreate(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    description: str = Field(default="", max_length=2000)


class Ticket(TicketCreate):
    id: int
    status: TicketStatus
    queue: Queue


def connect() -> sqlite3.Connection:
    db = sqlite3.connect(os.environ.get("TICKETS_DB_PATH", "tickets.sqlite3"))
    db.row_factory = sqlite3.Row
    return db


@asynccontextmanager
async def lifespan(_app: FastAPI):
    with closing(connect()) as db, db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'closed')),
                queue TEXT NOT NULL
            )
        """)
    yield


app = FastAPI(title="Support Tickets API", lifespan=lifespan)


@app.post("/tickets", status_code=201)
def create_ticket(ticket: TicketCreate) -> Ticket:
    # Send password reset reports to technical support. Distribute other demo tickets.
    is_password_reset = "password reset" in ticket.title.casefold()
    queue = "technical" if is_password_reset else random.choice(("billing", "technical", "general"))
    with closing(connect()) as db, db:
        row = db.execute(
            "INSERT INTO tickets (title, description, queue) VALUES (?, ?, ?) RETURNING *",
            (ticket.title, ticket.description, queue),
        ).fetchone()
    return Ticket(**row)


@app.get("/tickets")
def list_tickets(
    q: str = Query(default="", max_length=120),
    status: TicketStatus | None = None,
) -> list[Ticket]:
    with closing(connect()) as db:
        rows = db.execute(
            """
            SELECT * FROM tickets
            WHERE (? = '' OR instr(lower(title), lower(?)) > 0)
              AND (? IS NULL OR status = ?)
            ORDER BY id DESC
            LIMIT 50
            """,
            (q, q, status, status),
        ).fetchall()
    return [Ticket(**row) for row in rows]


@app.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: int, response: Response) -> Ticket:
    with closing(connect()) as db:
        row = db.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Ticket not found")

    ticket = Ticket(**row)
    # The ETag is a cache validator for the ticket representation.
    fingerprint = hashlib.sha1(ticket.model_dump_json().encode("utf-8")).hexdigest()
    response.headers["ETag"] = f'W/"{fingerprint}"'
    response.headers["Cache-Control"] = "private, no-cache"
    return ticket


@app.patch("/tickets/{ticket_id}/close")
def close_ticket(ticket_id: int) -> Ticket:
    with closing(connect()) as db, db:
        row = db.execute(
            "UPDATE tickets SET status = 'closed' WHERE id = ? RETURNING *",
            (ticket_id,),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return Ticket(**row)
