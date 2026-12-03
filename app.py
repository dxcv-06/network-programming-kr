"""КР: веб-сервер на Flask з Basic Auth, курсом НБУ (ЛБ2) та REST API каталогу товарів (ЛБ3)."""
import os
from datetime import date, timedelta

import requests
from flask import Flask, jsonify, request

import database
import nbu
import stats
from auth import requires_auth

app = Flask(__name__)
app.json.ensure_ascii = False  # кирилиця у JSON без \uXXXX
app.json.sort_keys = False


def is_number(value):
    # bool у Python теж int, тому відкидаємо його окремо
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def validate_item(data, partial=False):
    """Перевіряє дані товару. Повертає текст помилки або None, якщо все добре.

    partial=False - створення товару (name і price обов'язкові),
    partial=True  - оновлення (можна передати лише частину полів).
    """
    if not isinstance(data, dict):
        return "очікується JSON-об'єкт"
    if not partial and ("name" not in data or "price" not in data):
        return "потрібні поля name та price"
    if "name" in data and (not isinstance(data["name"], str) or not data["name"].strip()):
        return "name має бути непорожнім рядком"
    if "price" in data and (not is_number(data["price"]) or data["price"] < 0):
        return "price має бути невід'ємним числом"
    if data.get("weight") is not None and (not is_number(data["weight"]) or data["weight"] < 0):
        return "weight має бути невід'ємним числом"
    if data.get("color") is not None and not isinstance(data["color"], str):
        return "color має бути рядком"
    return None


def error(message, status):
    return jsonify({"error": message}), status


# ---------- веб-сервер (ЛБ2) ----------

@app.route("/health")
def health():
    """Перевірка, що сервіс живий (без аутентифікації, для Docker/CI)."""
    return jsonify({"status": "ok"})


@app.route("/")
@requires_auth
def index():
    return f"Hello World! Ви увійшли як {request.authorization.username}."


@app.route("/currency")
@requires_auth
def currency():
    """/currency?today або /currency?yesterday, необов'язково &code=EUR."""
    code = request.args.get("code", "USD").upper()
    if "yesterday" in request.args:
        day = date.today() - timedelta(days=1)
    else:
        day = date.today()

    try:
        rate = nbu.get_rate(code, day)
    except requests.RequestException:
        return error("не вдалося отримати дані від НБУ", 502)
    if rate is None:
        return error(f"НБУ не має курсу для {code}", 404)
    return jsonify({"currency": code, "rate": rate, "date": day.strftime("%d.%m.%Y")})


# ---------- REST API /items (ЛБ3) ----------

@app.route("/items", methods=["GET"])
@requires_auth
def get_items():
    conn = database.get_db()
    items = database.all_items(conn)
    conn.close()
    return jsonify(items)


@app.route("/items", methods=["POST"])
@requires_auth
def create_item():
    data = request.get_json(silent=True)
    problem = validate_item(data)
    if problem:
        return error(problem, 400)

    conn = database.get_db()
    new_id = database.insert_item(conn, data)
    conn.commit()
    item = database.find_item(conn, new_id)
    conn.close()
    return jsonify(item), 201


@app.route("/items", methods=["PUT"])
@requires_auth
def update_items():
    """Оновлення кількох товарів: тіло - список об'єктів з полем id."""
    data = request.get_json(silent=True)
    if not isinstance(data, list):
        return error("очікується список товарів з полем id", 400)
    for item in data:
        problem = validate_item(item, partial=True)
        if problem:
            return error(problem, 400)

    conn = database.get_db()
    updated = []
    for item in data:
        if database.find_item(conn, item.get("id")):
            database.update_item_fields(conn, item["id"], item)
            updated.append(item["id"])
    conn.commit()
    items = [database.find_item(conn, item_id) for item_id in updated]
    conn.close()
    return jsonify(items)


@app.route("/items", methods=["DELETE"])
@requires_auth
def delete_items():
    conn = database.get_db()
    count = conn.execute("DELETE FROM items").rowcount
    conn.commit()
    conn.close()
    return jsonify({"deleted": count})


@app.route("/items/stats", methods=["GET"])
@requires_auth
def items_stats():
    """Статистика каталогу з необов'язковими фільтрами ?color=&min_price=&max_price=."""
    try:
        min_price = stats.parse_price(request.args.get("min_price"), "min_price")
        max_price = stats.parse_price(request.args.get("max_price"), "max_price")
        conn = database.get_db()
        items = database.all_items(conn)
        conn.close()
        selected = stats.filter_items(items, request.args.get("color"), min_price, max_price)
    except stats.StatsError as exc:
        return error(str(exc), 400)
    return jsonify(stats.compute_stats(selected))


@app.route("/items/<int:item_id>", methods=["GET"])
@requires_auth
def get_item(item_id):
    conn = database.get_db()
    item = database.find_item(conn, item_id)
    conn.close()
    if item is None:
        return error(f"товар {item_id} не знайдено", 404)
    return jsonify(item)


@app.route("/items/<int:item_id>", methods=["PUT"])
@requires_auth
def update_item(item_id):
    data = request.get_json(silent=True)
    problem = validate_item(data, partial=True)
    if problem:
        return error(problem, 400)

    conn = database.get_db()
    if database.find_item(conn, item_id) is None:
        conn.close()
        return error(f"товар {item_id} не знайдено", 404)
    database.update_item_fields(conn, item_id, data)
    conn.commit()
    item = database.find_item(conn, item_id)
    conn.close()
    return jsonify(item)


@app.route("/items/<int:item_id>", methods=["DELETE"])
@requires_auth
def delete_item(item_id):
    conn = database.get_db()
    count = conn.execute("DELETE FROM items WHERE id = ?", (item_id,)).rowcount
    conn.commit()
    conn.close()
    if count == 0:
        return error(f"товар {item_id} не знайдено", 404)
    return jsonify({"deleted": item_id})


if __name__ == "__main__":
    database.init_db()
    # у Docker HOST=0.0.0.0, щоб сервер був доступний ззовні контейнера
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", 8000)))
