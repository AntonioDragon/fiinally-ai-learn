"""POST /api/chat route: request validation and end-to-end mock flow."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import db
from app.api import chat as chat_route
from app.market import PriceCache
from app.services import runtime

SEED_PRICES = {"AAPL": 190.0, "MSFT": 420.0, "TSLA": 250.0}


class FakeSource:
    def __init__(self, cache: PriceCache) -> None:
        self.cache = cache
        self.added: list[str] = []
        self.removed: list[str] = []

    async def add_ticker(self, ticker: str) -> None:
        self.added.append(ticker)

    async def remove_ticker(self, ticker: str) -> None:
        self.removed.append(ticker)
        self.cache.remove(ticker)


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("FINALLY_DB_PATH", str(tmp_path / "test_finally.db"))
    monkeypatch.setenv("LLM_MOCK", "true")
    db.reset_init_cache()
    db.initialize()

    cache = PriceCache()
    for t, p in SEED_PRICES.items():
        cache.update(t, p)
    runtime.configure(price_cache=cache, source=FakeSource(cache))

    app = FastAPI()
    app.include_router(chat_route.router)
    with TestClient(app) as c:
        yield c

    runtime.reset()
    db.reset_init_cache()


def test_chat_buy_returns_executed_action(client):
    resp = client.post("/api/chat", json={"message": "buy 10 AAPL"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["message"]
    assert body["actions"]["trades"][0]["status"] == "executed"
    assert body["actions"]["trades"][0]["ticker"] == "AAPL"


def test_chat_watchlist_add_returns_executed_action(client):
    resp = client.post("/api/chat", json={"message": "add PYPL to watchlist"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["actions"]["watchlist_changes"][0]["action"] == "add"
    assert body["actions"]["watchlist_changes"][0]["status"] == "executed"


def test_chat_plain_message(client):
    resp = client.post("/api/chat", json={"message": "hello there"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["actions"]["trades"] == []
    assert body["actions"]["watchlist_changes"] == []


def test_empty_message_is_422(client):
    resp = client.post("/api/chat", json={"message": ""})
    assert resp.status_code == 422


def test_missing_message_is_422(client):
    resp = client.post("/api/chat", json={})
    assert resp.status_code == 422
