"""Інтеграційні тести веб-сервера через тестовий клієнт Flask."""
import requests

import nbu
from auth import check_user
from conftest import basic_auth


def test_health_without_auth(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_check_user(client):
    assert check_user("admin", "admin123") is True
    assert check_user("admin", "wrong") is False
    assert check_user("nobody", "admin123") is False


def test_index_requires_auth(client):
    response = client.get("/")
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == 'Basic realm="shop"'


def test_index_wrong_password(client):
    response = client.get("/", headers=basic_auth("admin", "wrong"))
    assert response.status_code == 401


def test_index_ok(client, auth):
    response = client.get("/", headers=auth)
    assert response.status_code == 200
    assert "admin" in response.get_data(as_text=True)


def test_currency_today(client, auth, monkeypatch):
    monkeypatch.setattr(nbu, "get_rate", lambda code, day: 41.5)
    response = client.get("/currency?today", headers=auth)
    assert response.status_code == 200
    assert response.get_json()["rate"] == 41.5
    assert response.get_json()["currency"] == "USD"


def test_currency_yesterday_eur(client, auth, monkeypatch):
    monkeypatch.setattr(nbu, "get_rate", lambda code, day: 49.5 if code == "EUR" else None)
    response = client.get("/currency?yesterday&code=eur", headers=auth)
    assert response.get_json()["currency"] == "EUR"
    assert response.get_json()["rate"] == 49.5


def test_currency_unknown_code(client, auth, monkeypatch):
    monkeypatch.setattr(nbu, "get_rate", lambda code, day: None)
    response = client.get("/currency?today&code=XXX", headers=auth)
    assert response.status_code == 404


def test_currency_nbu_unavailable(client, auth, monkeypatch):
    def broken(code, day):
        raise requests.ConnectionError("no network")
    monkeypatch.setattr(nbu, "get_rate", broken)
    response = client.get("/currency?today", headers=auth)
    assert response.status_code == 502


def test_get_items(client, auth):
    response = client.get("/items", headers=auth)
    assert response.status_code == 200
    assert len(response.get_json()) == 3


def test_items_require_auth(client):
    assert client.get("/items").status_code == 401
    assert client.post("/items", json={"name": "A", "price": 1}).status_code == 401


def test_create_and_get_item(client, auth):
    response = client.post("/items", json={"name": "Keyboard", "price": 1200}, headers=auth)
    assert response.status_code == 201
    new_id = response.get_json()["id"]

    response = client.get(f"/items/{new_id}", headers=auth)
    assert response.get_json()["name"] == "Keyboard"


def test_create_item_invalid(client, auth):
    response = client.post("/items", json={"name": "Keyboard"}, headers=auth)
    assert response.status_code == 400


def test_get_missing_item(client, auth):
    assert client.get("/items/999", headers=auth).status_code == 404


def test_update_item(client, auth):
    response = client.put("/items/1", json={"price": 29999}, headers=auth)
    assert response.status_code == 200
    assert response.get_json()["price"] == 29999


def test_update_item_errors(client, auth):
    assert client.put("/items/999", json={"price": 1}, headers=auth).status_code == 404
    assert client.put("/items/1", json={"price": -5}, headers=auth).status_code == 400


def test_update_many_items(client, auth):
    body = [{"id": 1, "price": 31000}, {"id": 3, "color": "white"}, {"id": 999, "price": 1}]
    response = client.put("/items", json=body, headers=auth)
    assert response.status_code == 200
    assert [item["id"] for item in response.get_json()] == [1, 3]


def test_update_many_items_errors(client, auth):
    assert client.put("/items", json={"id": 1}, headers=auth).status_code == 400
    assert client.put("/items", json=[{"id": 1, "price": "x"}], headers=auth).status_code == 400


def test_delete_item(client, auth):
    assert client.delete("/items/2", headers=auth).status_code == 200
    assert client.delete("/items/2", headers=auth).status_code == 404


def test_delete_all_items(client, auth):
    response = client.delete("/items", headers=auth)
    assert response.get_json() == {"deleted": 3}
    assert client.get("/items", headers=auth).get_json() == []


def test_post_to_single_item_not_allowed(client, auth):
    assert client.post("/items/1", json={}, headers=auth).status_code == 405
