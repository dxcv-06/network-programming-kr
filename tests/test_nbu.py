"""Тести модуля nbu: замість справжнього запиту до НБУ підставляємо фейкову відповідь."""
from datetime import date

import nbu


class FakeResponse:
    def __init__(self, data):
        self.data = data

    def raise_for_status(self):
        pass

    def json(self):
        return self.data


def test_get_rate(monkeypatch):
    sent = {}

    def fake_get(url, params, timeout):
        sent.update(params)
        return FakeResponse([{"cc": "USD", "rate": 45.0532}])

    monkeypatch.setattr(nbu.requests, "get", fake_get)
    assert nbu.get_rate("USD", date(2026, 11, 20)) == 45.0532
    assert sent["date"] == "20261120"
    assert sent["valcode"] == "USD"


def test_get_rate_empty_answer(monkeypatch):
    monkeypatch.setattr(nbu.requests, "get", lambda url, params, timeout: FakeResponse([]))
    assert nbu.get_rate("XXX", date(2026, 11, 20)) is None
