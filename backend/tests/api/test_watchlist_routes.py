"""Watchlist route tests: list, add, remove."""

from __future__ import annotations


def test_get_watchlist_has_defaults_with_prices(client):
    resp = client.get("/api/watchlist")
    assert resp.status_code == 200
    entries = resp.json()
    tickers = {e["ticker"] for e in entries}
    assert "AAPL" in tickers
    aapl = next(e for e in entries if e["ticker"] == "AAPL")
    assert aapl["price"] == 190.0
    assert aapl["direction"] in ("up", "down", "flat")


def test_add_ticker(client):
    resp = client.post("/api/watchlist", json={"ticker": "pypl"})
    assert resp.status_code == 201
    assert resp.json()["ticker"] == "PYPL"
    # Source was synced.
    assert "PYPL" in client.source.added
    # Now on the watchlist.
    tickers = {e["ticker"] for e in client.get("/api/watchlist").json()}
    assert "PYPL" in tickers


def test_add_ticker_idempotent(client):
    client.post("/api/watchlist", json={"ticker": "PYPL"})
    resp = client.post("/api/watchlist", json={"ticker": "PYPL"})
    assert resp.status_code == 201
    count = sum(1 for e in client.get("/api/watchlist").json() if e["ticker"] == "PYPL")
    assert count == 1


def test_add_ticker_empty_is_422(client):
    resp = client.post("/api/watchlist", json={"ticker": ""})
    assert resp.status_code == 422


def test_remove_ticker(client):
    resp = client.delete("/api/watchlist/AAPL")
    assert resp.status_code == 200
    assert resp.json()["removed"] is True
    assert "AAPL" in client.source.removed
    tickers = {e["ticker"] for e in client.get("/api/watchlist").json()}
    assert "AAPL" not in tickers


def test_remove_ticker_lowercase(client):
    resp = client.delete("/api/watchlist/aapl")
    assert resp.status_code == 200
    assert resp.json()["ticker"] == "AAPL"


def test_remove_absent_ticker_is_404(client):
    resp = client.delete("/api/watchlist/ZZZZ")
    assert resp.status_code == 404
