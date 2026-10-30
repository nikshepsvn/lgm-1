"""The join endpoint behind site/join.html: stores a waitlist signup and the visitor's answers to the five questions.

Answers are kept only with the visitor's consent, and apart from nothing else: one row per email, re-joining updates it.
Deploys as one Railway service with a Postgres plugin (DATABASE_URL) and ALLOWED_ORIGINS set to the site's origin.

Run locally: DATABASE_URL=postgresql://localhost/lgm uvicorn app:app --reload
"""
import json
import os
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from typing import Literal

import asyncpg
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field

QUESTION_IDS = {"agent-flight", "trust", "chatbot-advice", "ad-free", "insane"}  # scripts/join_rooms.py
RATE = (5, 3600)  # at most 5 signups per IP per hour: enough for a household, too few for a script

SCHEMA = """
create table if not exists joins (
  email      text primary key,
  role       text not null,
  country    text,
  answers    jsonb,
  consent    boolean not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
)"""


class Join(BaseModel):
    email: EmailStr
    role: Literal["person", "builder", "both"]
    country: str | None = Field(default=None, max_length=40)
    answers: dict[str, int] = Field(default_factory=dict)  # question id -> chosen option index
    consent: bool = False  # may we keep the answers to train LGM?


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.pool = await asyncpg.create_pool(os.environ["DATABASE_URL"], min_size=1, max_size=4)
    async with app.state.pool.acquire() as con:
        await con.execute(SCHEMA)
    yield
    await app.state.pool.close()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None)
app.add_middleware(CORSMiddleware, allow_origins=os.environ.get("ALLOWED_ORIGINS", "").split(","),
                   allow_methods=["POST"], allow_headers=["content-type"])
recent: dict[str, deque] = defaultdict(deque)


def limited(ip: str) -> bool:
    now, hits = time.time(), recent[ip]
    while hits and hits[0] < now - RATE[1]:
        hits.popleft()
    hits.append(now)
    return len(hits) > RATE[0]


@app.get("/health")
async def health() -> dict:
    return {"ok": True}


@app.post("/join", status_code=201)
async def join(body: Join, request: Request) -> dict:
    ip = request.headers.get("x-forwarded-for", request.client.host if request.client else "").split(",")[0].strip()
    if limited(ip):
        raise HTTPException(429, "Too many signups from here; try again in an hour.")
    answers = {k: v for k, v in body.answers.items() if k in QUESTION_IDS and 0 <= v < 10}
    async with app.state.pool.acquire() as con:
        await con.execute(
            """insert into joins (email, role, country, answers, consent) values ($1, $2, $3, $4, $5)
               on conflict (email) do update set role = $2, country = $3, answers = $4, consent = $5, updated_at = now()""",
            body.email.lower(), body.role, body.country, json.dumps(answers) if body.consent else None, body.consent)
    return {"ok": True}
