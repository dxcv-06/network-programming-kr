"""Робота з базою даних sqlite: користувачі та каталог товарів."""
import hashlib
import os
import sqlite3

# Шлях до файлу БД можна змінити змінною середовища (у Docker - /app/data/shop.db)
DB_PATH = os.environ.get("DB_PATH", "shop.db")

# Користувачі, які створюються при першому запуску (у БД зберігаються лише хеші паролів)
DEFAULT_USERS = {"admin": "admin123", "student": "nure2026"}

DEFAULT_ITEMS = [
    {"name": "Laptop", "price": 32000, "color": "silver", "weight": 1.6},
    {"name": "Mouse", "price": 650, "color": "black", "weight": 0.1},
    {"name": "Monitor", "price": 8900, "color": "black", "weight": 4.2},
]

ITEM_FIELDS = ["name", "price", "color", "weight"]


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # доступ до колонок за назвою
    return conn


def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def init_db():
    """Створює таблиці та початкові дані, якщо база порожня."""
    folder = os.path.dirname(DB_PATH)
    if folder:
        os.makedirs(folder, exist_ok=True)

    conn = get_db()
    conn.execute(
        "CREATE TABLE IF NOT EXISTS users ("
        "username TEXT PRIMARY KEY, password_hash TEXT NOT NULL)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS items ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "name TEXT NOT NULL, price REAL NOT NULL, color TEXT, weight REAL)"
    )
    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        for username, password in DEFAULT_USERS.items():
            conn.execute("INSERT INTO users VALUES (?, ?)", (username, hash_password(password)))
    if conn.execute("SELECT COUNT(*) FROM items").fetchone()[0] == 0:
        for item in DEFAULT_ITEMS:
            insert_item(conn, item)
    conn.commit()
    conn.close()


def get_password_hash(username):
    conn = get_db()
    row = conn.execute(
        "SELECT password_hash FROM users WHERE username = ?", (username,)
    ).fetchone()
    conn.close()
    return row["password_hash"] if row else None


# ---------- товари ----------

def insert_item(conn, data):
    cursor = conn.execute(
        "INSERT INTO items (name, price, color, weight) VALUES (?, ?, ?, ?)",
        (data["name"], data["price"], data.get("color"), data.get("weight")),
    )
    return cursor.lastrowid


def find_item(conn, item_id):
    row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    return dict(row) if row else None


def all_items(conn):
    return [dict(row) for row in conn.execute("SELECT * FROM items").fetchall()]


def update_item_fields(conn, item_id, data):
    """Оновлює лише ті поля, що прийшли у запиті."""
    for field in ITEM_FIELDS:
        if field in data:
            conn.execute(f"UPDATE items SET {field} = ? WHERE id = ?", (data[field], item_id))
