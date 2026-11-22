"""Unit-тести функції validate_item (перевірка даних товару)."""
import pytest

from app import validate_item


def test_valid_full_item():
    item = {"name": "Laptop", "price": 32000, "color": "silver", "weight": 1.6}
    assert validate_item(item) is None


def test_valid_item_only_required_fields():
    assert validate_item({"name": "Mouse", "price": 650.5}) is None


def test_partial_update_without_name_and_price():
    assert validate_item({"color": "red"}, partial=True) is None


def test_missing_required_fields():
    assert validate_item({"name": "Mouse"}) == "потрібні поля name та price"
    assert validate_item({"price": 10}) == "потрібні поля name та price"


@pytest.mark.parametrize("data", [None, [], "Laptop", 42])
def test_not_a_json_object(data):
    assert validate_item(data) == "очікується JSON-об'єкт"


@pytest.mark.parametrize("name", ["", "   ", 123, None])
def test_wrong_name(name):
    assert validate_item({"name": name, "price": 10}) == "name має бути непорожнім рядком"


@pytest.mark.parametrize("price", [-1, "100", True, None])
def test_wrong_price(price):
    assert validate_item({"name": "Mouse", "price": price}) == "price має бути невід'ємним числом"


def test_wrong_weight():
    assert validate_item({"name": "A", "price": 1, "weight": -0.5}) == "weight має бути невід'ємним числом"
    assert validate_item({"name": "A", "price": 1, "weight": "heavy"}) == "weight має бути невід'ємним числом"


def test_weight_and_color_can_be_null():
    assert validate_item({"name": "A", "price": 1, "weight": None, "color": None}) is None


def test_wrong_color():
    assert validate_item({"name": "A", "price": 1, "color": 5}) == "color має бути рядком"
