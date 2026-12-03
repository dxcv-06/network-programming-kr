"""Тести статистики каталогу (stats.py і маршрут GET /items/stats)."""
import pytest

import stats

ITEMS = [
    {"id": 1, "name": "Laptop", "price": 32000.0, "color": "silver"},
    {"id": 2, "name": "Mouse", "price": 650.0, "color": "black"},
    {"id": 3, "name": "Monitor", "price": 8900.0, "color": "Black"},
    {"id": 4, "name": "Cable", "price": 150.0, "color": None},
]


# ---------------------------------------------------------------- parse_price
@pytest.mark.parametrize("value", [None, ""])
def test_parse_price_not_set(value):
    assert stats.parse_price(value, "min_price") is None


def test_parse_price_number():
    assert stats.parse_price("99.5", "min_price") == 99.5


@pytest.mark.parametrize("value, message", [("abc", "числом"), ("-1", "від'ємним")])
def test_parse_price_invalid(value, message):
    with pytest.raises(stats.StatsError, match=message):
        stats.parse_price(value, "min_price")


# ---------------------------------------------------------------- filter_items
def test_filter_by_color_ignores_case():
    result = stats.filter_items(ITEMS, color="BLACK")
    assert [item["id"] for item in result] == [2, 3]


def test_filter_by_price_range_inclusive():
    result = stats.filter_items(ITEMS, min_price=650, max_price=8900)
    assert [item["id"] for item in result] == [2, 3]


def test_filter_without_conditions_returns_all():
    assert stats.filter_items(ITEMS) == ITEMS


def test_filter_min_greater_than_max():
    with pytest.raises(stats.StatsError, match="більшим"):
        stats.filter_items(ITEMS, min_price=100, max_price=10)


# ---------------------------------------------------------------- compute_stats
def test_compute_stats_empty():
    assert stats.compute_stats([]) == {"count": 0, "total_value": 0.0, "avg_price": None,
                                       "min_price": None, "max_price": None, "by_color": {}}


def test_compute_stats_values():
    result = stats.compute_stats(ITEMS)
    assert result["count"] == 4
    assert result["total_value"] == 41700.0
    assert result["avg_price"] == 10425.0
    assert (result["min_price"], result["max_price"]) == (150.0, 32000.0)


def test_compute_stats_groups_by_color():
    by_color = stats.compute_stats(ITEMS)["by_color"]
    assert list(by_color) == ["Black", "black", "silver", "unknown"]
    assert by_color["unknown"] == {"count": 1, "avg_price": 150.0}


# ---------------------------------------------------------------- маршрут
def test_stats_requires_auth(client):
    assert client.get("/items/stats").status_code == 401


def test_stats_endpoint(client, auth):
    resp = client.get("/items/stats", headers=auth)
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["count"] == 3
    assert data["min_price"] == 650.0


def test_stats_endpoint_with_filters(client, auth):
    resp = client.get("/items/stats?color=black&max_price=1000", headers=auth)
    assert resp.get_json()["count"] == 1


def test_stats_endpoint_bad_filter(client, auth):
    resp = client.get("/items/stats?min_price=abc", headers=auth)
    assert resp.status_code == 400
    assert "числом" in resp.get_json()["error"]
