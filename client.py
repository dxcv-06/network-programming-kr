"""Клієнт REST API каталогу товарів на основі requests (з ЛБ3).

Використання:
    python client.py list
    python client.py get <id>
    python client.py add <name> <price> [color] [weight]
    python client.py update <id> <поле>=<значення> [...]
    python client.py delete <id>
    python client.py demo      - показує всі операції по черзі
"""
import json
import sys

import requests
from requests.auth import HTTPBasicAuth

BASE_URL = "http://127.0.0.1:8000"
AUTH = HTTPBasicAuth("admin", "admin123")


def show(response):
    """Друкує код відповіді та JSON."""
    print(response.status_code, json.dumps(response.json(), ensure_ascii=False))


def list_items():
    return requests.get(f"{BASE_URL}/items", auth=AUTH)


def get_item(item_id):
    return requests.get(f"{BASE_URL}/items/{item_id}", auth=AUTH)


def add_item(name, price, color=None, weight=None):
    data = {"name": name, "price": price, "color": color, "weight": weight}
    return requests.post(f"{BASE_URL}/items", json=data, auth=AUTH)


def update_item(item_id, **fields):
    return requests.put(f"{BASE_URL}/items/{item_id}", json=fields, auth=AUTH)


def delete_item(item_id):
    return requests.delete(f"{BASE_URL}/items/{item_id}", auth=AUTH)


def demo():
    print("1. Список товарів:")
    show(list_items())

    print("2. Додаємо товар:")
    response = add_item("Keyboard", 1200, "white", 0.8)
    show(response)
    new_id = response.json()["id"]

    print(f"3. Товар {new_id}:")
    show(get_item(new_id))

    print(f"4. Оновлюємо ціну товару {new_id}:")
    show(update_item(new_id, price=999))

    print(f"5. Видаляємо товар {new_id}:")
    show(delete_item(new_id))

    print(f"6. Повторний запит товару {new_id}:")
    show(get_item(new_id))

    print("7. Запит з неправильним паролем:")
    show(requests.get(f"{BASE_URL}/items", auth=HTTPBasicAuth("admin", "wrong")))


def parse_value(value):
    """'999' -> 999, '1.5' -> 1.5, інакше рядок."""
    for convert in (int, float):
        try:
            return convert(value)
        except ValueError:
            pass
    return value


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return

    command, args = sys.argv[1], sys.argv[2:]
    if command == "list":
        show(list_items())
    elif command == "get":
        show(get_item(args[0]))
    elif command == "add":
        values = [parse_value(a) for a in args]
        show(add_item(*values))
    elif command == "update":
        fields = dict(arg.split("=", 1) for arg in args[1:])
        fields = {key: parse_value(value) for key, value in fields.items()}
        show(update_item(args[0], **fields))
    elif command == "delete":
        show(delete_item(args[0]))
    elif command == "demo":
        demo()
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
