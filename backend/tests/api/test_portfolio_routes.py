"""Portfolio route tests: view, trade, history."""

from __future__ import annotations


def test_get_portfolio_initial(client):
    resp = client.get("/api/portfolio")
    assert resp.status_code == 200
    body = resp.json()
    assert body["cash_balance"] == 10000.0
    assert body["positions"] == []
    assert body["total_value"] == 10000.0
    assert body["total_unrealized_pnl"] == 0.0


def test_trade_buy_updates_portfolio(client):
    resp = client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 10, "side": "buy"})
    assert resp.status_code == 201
    body = resp.json()
    assert body["trade"]["ticker"] == "AAPL"
    assert body["trade"]["side"] == "buy"
    assert body["trade"]["price"] == 190.0
    assert body["position"]["quantity"] == 10
    assert body["cash_balance"] == 8100.0

    # Portfolio reflects the new position.
    port = client.get("/api/portfolio").json()
    assert len(port["positions"]) == 1
    assert port["positions"][0]["ticker"] == "AAPL"

    # A snapshot was recorded.
    hist = client.get("/api/portfolio/history").json()
    assert len(hist) == 1
    assert hist[0]["total_value"] == 10000.0


def test_trade_sell_flow(client):
    client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 10, "side": "buy"})
    resp = client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 4, "side": "sell"})
    assert resp.status_code == 201
    body = resp.json()
    assert body["position"]["quantity"] == 6
    # cash: 10000 - 1900 + 760 = 8860
    assert body["cash_balance"] == 8860.0


def test_trade_insufficient_cash_is_400(client):
    resp = client.post("/api/portfolio/trade", json={"ticker": "MSFT", "quantity": 100, "side": "buy"})
    assert resp.status_code == 400
    assert "Insufficient cash" in resp.json()["detail"]
    # No state change.
    assert client.get("/api/portfolio").json()["cash_balance"] == 10000.0


def test_trade_oversell_is_400(client):
    client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 2, "side": "buy"})
    resp = client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 5, "side": "sell"})
    assert resp.status_code == 400
    assert "Insufficient shares" in resp.json()["detail"]


def test_trade_unknown_ticker_is_400(client):
    resp = client.post("/api/portfolio/trade", json={"ticker": "ZZZZ", "quantity": 1, "side": "buy"})
    assert resp.status_code == 400
    assert "No market price" in resp.json()["detail"]


def test_trade_invalid_side_is_422(client):
    # Pydantic rejects at schema level? side is a free str, so service rejects -> 400.
    resp = client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 1, "side": "hold"})
    assert resp.status_code == 400
    assert "Invalid side" in resp.json()["detail"]


def test_trade_non_positive_quantity_is_422(client):
    # quantity has gt=0 in the pydantic model -> 422 validation error.
    resp = client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 0, "side": "buy"})
    assert resp.status_code == 422


def test_trade_fractional_shares(client):
    resp = client.post("/api/portfolio/trade", json={"ticker": "TSLA", "quantity": 0.5, "side": "buy"})
    assert resp.status_code == 201
    assert resp.json()["position"]["quantity"] == 0.5


def test_history_empty_initially(client):
    resp = client.get("/api/portfolio/history")
    assert resp.status_code == 200
    assert resp.json() == []
