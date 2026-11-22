# Контрольна робота з дисципліни «Мережне програмування»

**Виконав:** Ткачов Данило, група ІСТ-23-1, ХНУРЕ

**Тема:** інтегрований веб-проєкт на Python — веб-сервер з Basic Auth, REST API каталогу товарів,
unit-тести, Docker-образ і CI на GitHub Actions з публікацією на Docker Hub.

---

## Зміст

1. [Завдання](#завдання)
2. [Як виконано кожен пункт](#як-виконано-кожен-пункт)
3. [Структура проєкту](#структура-проєкту)
4. [API](#api)
5. [Запуск локально](#запуск-локально)
6. [Тести](#тести)
7. [Docker](#docker)
8. [CI: GitHub Actions → Docker Hub](#ci-github-actions--docker-hub)
9. [Приклади роботи](#приклади-роботи)
10. [Висновки](#висновки)

---

## Завдання

1. Створити окремий репозиторій для коду проєкту.
2. Розробити веб-сервер з використанням одного з фреймворків (за ЛБ2), який:
   - обробляє щонайменше один шлях;
   - реалізує аутентифікацію запитів Basic Auth.
3. Інтегрувати у проєкт REST API з ЛБ3.
4. Покрити одну з функцій unit-тестами з використанням pytest.
5. Написати CI за допомогою GitHub Actions: зібрати веб-проєкт у контейнер і опублікувати на Docker Hub.
6. *Опціонально:* перевірити, що веб-додаток запускається з опублікованого контейнера.

## Як виконано кожен пункт

| № | Вимога | Реалізація |
|---|--------|-----------|
| 1 | Окремий репозиторій | цей репозиторій |
| 2 | Веб-сервер, ≥1 шлях | Flask, шляхи `/`, `/currency`, `/health` (`app.py`) |
| 2 | Basic Auth | декоратор `requires_auth` (`auth.py`), користувачі в sqlite, паролі — SHA-256 хеші |
| 3 | REST API з ЛБ3 | `/items` та `/items/<id>`, методи GET/POST/PUT/DELETE, JSON, sqlite (`app.py`, `database.py`) |
| 4 | Unit-тести pytest | функція `validate_item` — `tests/test_validate_item.py`; додатково тести API і модуля НБУ, разом 42 тести, покриття 99% |
| 5 | CI + Docker Hub | `Dockerfile`, `.github/workflows/ci.yml` (тести → збірка → push) |
| 6 | Запуск з опублікованого образу | крок `Run published image` у CI: `docker run` + запити `curl` до `/health` та `/items` |

## Структура проєкту

```
network-programming-kr/
├── app.py                  # Flask-застосунок: маршрути веб-сервера і REST API, validate_item()
├── auth.py                 # HTTP Basic Auth: check_user(), декоратор requires_auth
├── database.py             # sqlite: створення таблиць, користувачі, товари
├── nbu.py                  # запит курсу валют до API НБУ (з ЛБ2)
├── client.py               # клієнт REST API на requests (з ЛБ3)
├── tests/
│   ├── conftest.py         # фікстури: тестовий клієнт Flask з тимчасовою БД
│   ├── test_validate_item.py
│   ├── test_api.py
│   └── test_nbu.py
├── Dockerfile
├── .dockerignore
├── .github/workflows/ci.yml
├── requirements.txt        # залежності застосунку (Flask, requests)
├── requirements-dev.txt    # + pytest, pytest-cov
├── pytest.ini
└── .coveragerc
```

### Як усе пов'язано

```
клієнт (curl / Postman / client.py)
        │  HTTP + заголовок Authorization: Basic base64(user:password)
        ▼
  Flask (app.py) ── requires_auth (auth.py) ── users ─┐
        │                                            ├── sqlite (database.py, shop.db)
        ├── /items, /items/<id> ───────────── items ──┘
        └── /currency ── nbu.py ── https://bank.gov.ua (API НБУ)
```

## API

Усі шляхи, крім `/health`, потребують Basic Auth. Без заголовка або з неправильним паролем
сервер відповідає `401` із заголовком `WWW-Authenticate: Basic realm="shop"`.

Користувачі, які створюються при першому запуску (демо-дані):

| username | password |
|----------|----------|
| admin | admin123 |
| student | nure2026 |

### Веб-сервер (ЛБ2)

| Метод | Шлях | Опис |
|-------|------|------|
| GET | `/health` | перевірка стану, без аутентифікації |
| GET | `/` | `Hello World! Ви увійшли як <user>.` |
| GET | `/currency?today` | курс USD на сьогодні з API НБУ |
| GET | `/currency?yesterday` | курс USD на вчора |
| GET | `/currency?today&code=EUR` | курс іншої валюти |

### REST API каталогу товарів (ЛБ3)

Товар: `{"id": 1, "name": "Laptop", "price": 32000.0, "color": "silver", "weight": 1.6}`

| Метод | Шлях | Дія | Коди |
|-------|------|-----|------|
| GET | `/items` | усі товари | 200 |
| POST | `/items` | створити товар (`name`, `price` обов'язкові) | 201, 400 |
| PUT | `/items` | оновити кілька товарів: `[{"id": 1, "price": 31000}, ...]` | 200, 400 |
| DELETE | `/items` | видалити всі товари | 200 |
| GET | `/items/<id>` | один товар | 200, 404 |
| PUT | `/items/<id>` | оновити поля товару | 200, 400, 404 |
| DELETE | `/items/<id>` | видалити товар | 200, 404 |

Перед записом у БД дані перевіряє функція `validate_item`: `name` — непорожній рядок,
`price` і `weight` — невід'ємні числа, `color` — рядок.

## Запуск локально

```
python -m venv .venv
.venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Сервер стартує на `http://127.0.0.1:8000`, при першому запуску створюється `shop.db`.
Налаштування через змінні середовища: `HOST` (за замовчуванням `127.0.0.1`), `PORT` (`8000`),
`DB_PATH` (`shop.db`).

Клієнт:

```
python client.py demo
python client.py list
python client.py add Headphones 2100 red 0.3
```

## Тести

```
pip install -r requirements-dev.txt
pytest -v --cov=.
```

| Файл | Що перевіряє |
|------|--------------|
| `tests/test_validate_item.py` | unit-тести функції `validate_item`: коректні дані, відсутні поля, неправильні типи та від'ємні значення |
| `tests/test_api.py` | усі маршрути через тестовий клієнт Flask: 401 без пароля, CRUD товарів, 404/405, курс валют (НБУ підміняється через `monkeypatch`) |
| `tests/test_nbu.py` | формування запиту до НБУ і обробка порожньої відповіді (без реальної мережі) |

Кожен тест працює з окремою тимчасовою базою (фікстура `client` у `conftest.py`), тому тести
не залежать один від одного і не чіпають робочу `shop.db`.

Результат:

```
collected 42 items

tests/test_api.py::test_health_without_auth PASSED                       [  2%]
tests/test_api.py::test_check_user PASSED                                [  4%]
tests/test_api.py::test_index_requires_auth PASSED                       [  7%]
tests/test_api.py::test_index_wrong_password PASSED                      [  9%]
tests/test_api.py::test_index_ok PASSED                                  [ 11%]
tests/test_api.py::test_currency_today PASSED                            [ 14%]
tests/test_api.py::test_currency_yesterday_eur PASSED                    [ 16%]
tests/test_api.py::test_currency_unknown_code PASSED                     [ 19%]
tests/test_api.py::test_currency_nbu_unavailable PASSED                  [ 21%]
tests/test_api.py::test_get_items PASSED                                 [ 23%]
tests/test_api.py::test_items_require_auth PASSED                        [ 26%]
tests/test_api.py::test_create_and_get_item PASSED                       [ 28%]
tests/test_api.py::test_create_item_invalid PASSED                       [ 30%]
tests/test_api.py::test_get_missing_item PASSED                          [ 33%]
tests/test_api.py::test_update_item PASSED                               [ 35%]
tests/test_api.py::test_update_item_errors PASSED                        [ 38%]
tests/test_api.py::test_update_many_items PASSED                         [ 40%]
tests/test_api.py::test_update_many_items_errors PASSED                  [ 42%]
tests/test_api.py::test_delete_item PASSED                               [ 45%]
tests/test_api.py::test_delete_all_items PASSED                          [ 47%]
tests/test_api.py::test_post_to_single_item_not_allowed PASSED           [ 50%]
tests/test_nbu.py::test_get_rate PASSED                                  [ 52%]
tests/test_nbu.py::test_get_rate_empty_answer PASSED                     [ 54%]
tests/test_validate_item.py::test_valid_full_item PASSED                 [ 57%]
tests/test_validate_item.py::test_valid_item_only_required_fields PASSED [ 59%]
tests/test_validate_item.py::test_partial_update_without_name_and_price PASSED [ 61%]
tests/test_validate_item.py::test_missing_required_fields PASSED         [ 64%]
tests/test_validate_item.py::test_not_a_json_object[None] PASSED         [ 66%]
tests/test_validate_item.py::test_not_a_json_object[data1] PASSED        [ 69%]
tests/test_validate_item.py::test_not_a_json_object[Laptop] PASSED       [ 71%]
tests/test_validate_item.py::test_not_a_json_object[42] PASSED           [ 73%]
tests/test_validate_item.py::test_wrong_name[] PASSED                    [ 76%]
tests/test_validate_item.py::test_wrong_name[   ] PASSED                 [ 78%]
tests/test_validate_item.py::test_wrong_name[123] PASSED                 [ 80%]
tests/test_validate_item.py::test_wrong_name[None] PASSED                [ 83%]
tests/test_validate_item.py::test_wrong_price[-1] PASSED                 [ 85%]
tests/test_validate_item.py::test_wrong_price[100] PASSED                [ 88%]
tests/test_validate_item.py::test_wrong_price[True] PASSED               [ 90%]
tests/test_validate_item.py::test_wrong_price[None] PASSED               [ 92%]
tests/test_validate_item.py::test_wrong_weight PASSED                    [ 95%]
tests/test_validate_item.py::test_weight_and_color_can_be_null PASSED    [ 97%]
tests/test_validate_item.py::test_wrong_color PASSED                     [100%]

=============================== tests coverage ================================
Name          Stmts   Miss  Cover
---------------------------------
app.py          135      2    99%
auth.py          20      0   100%
database.py      45      0   100%
nbu.py           10      0   100%
---------------------------------
TOTAL           210      2    99%
============================= 42 passed in 0.42s ==============================
```

Непокриті 2 рядки — блок `if __name__ == "__main__"` (запуск сервера).

## Docker

`Dockerfile` базується на `python:3.12-slim`. Спочатку копіюється лише `requirements.txt`
і встановлюються залежності — цей шар кешується, тож при зміні коду пересобирається
тільки останній шар. У контейнері сервер слухає `0.0.0.0:8000`, база лежить у `/app/data/shop.db`.

Збірка та запуск:

```
docker build -t network-programming-kr .
docker run -d --name kr -p 8000:8000 network-programming-kr
curl http://localhost:8000/health
curl -u admin:admin123 http://localhost:8000/items
docker stop kr && docker rm kr
```

Результат перевірки (образ `network-programming-kr`, 189 МБ):

```
$ curl http://localhost:8000/health
{"status":"ok"}
$ curl -u admin:admin123 http://localhost:8000/items
[{"id":1,"name":"Laptop","price":32000.0,"color":"silver","weight":1.6},{"id":2,"name":"Mouse","price":650.0,"color":"black","weight":0.1},{"id":3,"name":"Monitor","price":8900.0,"color":"black","weight":4.2}]
$ curl -o /dev/null -w "%{http_code}" http://localhost:8000/items
401
```

Щоб дані каталогу зберігалися між перезапусками контейнера, можна підключити volume:

```
docker run -d -p 8000:8000 -v kr-data:/app/data network-programming-kr
```

Запуск опублікованого образу з Docker Hub:

```
docker run -d -p 8000:8000 <dockerhub-username>/network-programming-kr:latest
```

## CI: GitHub Actions → Docker Hub

Файл `.github/workflows/ci.yml`, запускається при push у `main` (і вручну через *Run workflow*):

1. **test** — встановлює Python 3.12 та залежності, запускає `pytest -v --cov=.`;
2. **docker** (лише якщо тести пройшли):
   - логін у Docker Hub (`docker/login-action`);
   - збірка й публікація образу (`docker/build-push-action`) з тегами `latest` і `<sha коміту>`;
   - **перевірка опублікованого образу**: `docker run` щойно запушеного тегу, потім
     `curl /health` і `curl -u admin:admin123 /items` — якщо сервер не відповідає, крок падає.

Для pull request виконуються лише тести, без публікації.

Налаштування (один раз):

1. Docker Hub → *Account settings → Personal access tokens* → створити токен з правами *Read & Write*.
2. GitHub → репозиторій → *Settings → Secrets and variables → Actions* → додати:
   - `DOCKERHUB_USERNAME` — логін Docker Hub;
   - `DOCKERHUB_TOKEN` — створений токен.

## Приклади роботи

Реальні відповіді сервера (22.11.2026):

```
$ curl http://127.0.0.1:8000/health
{"status":"ok"}

$ curl -i http://127.0.0.1:8000/
HTTP/1.1 401 UNAUTHORIZED
Content-Type: application/json
WWW-Authenticate: Basic realm="shop"

{"error":"потрібна аутентифікація"}

$ curl -u admin:admin123 http://127.0.0.1:8000/
Hello World! Ви увійшли як admin.

$ curl -u admin:admin123 "http://127.0.0.1:8000/currency?today"
{"currency":"USD","rate":45.0532,"date":"22.11.2026"}

$ curl -u admin:admin123 "http://127.0.0.1:8000/currency?yesterday&code=EUR"
{"currency":"EUR","rate":49.5335,"date":"21.11.2026"}

$ curl -u admin:admin123 http://127.0.0.1:8000/items
[{"id":1,"name":"Laptop","price":32000.0,"color":"silver","weight":1.6},{"id":2,"name":"Mouse","price":650.0,"color":"black","weight":0.1},{"id":3,"name":"Monitor","price":8900.0,"color":"black","weight":4.2}]

$ curl -u admin:admin123 -X POST -H "Content-Type: application/json" -d '{"name":"Keyboard","price":1200,"color":"white","weight":0.8}' http://127.0.0.1:8000/items
{"id":4,"name":"Keyboard","price":1200.0,"color":"white","weight":0.8}

$ curl -u admin:admin123 -X POST -H "Content-Type: application/json" -d '{"name":"Cable","price":-5}' http://127.0.0.1:8000/items
{"error":"price має бути невід'ємним числом"}

$ curl -u student:nure2026 -X PUT -H "Content-Type: application/json" -d '{"price":999}' http://127.0.0.1:8000/items/4
{"id":4,"name":"Keyboard","price":999.0,"color":"white","weight":0.8}

$ curl -u student:nure2026 -X PUT -H "Content-Type: application/json" -d '[{"id":1,"price":31000},{"id":3,"color":"white"}]' http://127.0.0.1:8000/items
[{"id":1,"name":"Laptop","price":31000.0,"color":"silver","weight":1.6},{"id":3,"name":"Monitor","price":8900.0,"color":"white","weight":4.2}]

$ curl -u admin:admin123 -X DELETE http://127.0.0.1:8000/items/4
{"deleted":4}

$ curl -u admin:admin123 http://127.0.0.1:8000/items/4
{"error":"товар 4 не знайдено"}

$ curl -u admin:wrong http://127.0.0.1:8000/items
{"error":"потрібна аутентифікація"}
```

Клієнт на requests:

```
$ python client.py demo
1. Список товарів:
200 [{"id": 1, "name": "Laptop", "price": 32000.0, "color": "silver", "weight": 1.6}, {"id": 2, "name": "Mouse", "price": 650.0, "color": "black", "weight": 0.1}, {"id": 3, "name": "Monitor", "price": 8900.0, "color": "black", "weight": 4.2}]
2. Додаємо товар:
201 {"id": 4, "name": "Keyboard", "price": 1200.0, "color": "white", "weight": 0.8}
3. Товар 4:
200 {"id": 4, "name": "Keyboard", "price": 1200.0, "color": "white", "weight": 0.8}
4. Оновлюємо ціну товару 4:
200 {"id": 4, "name": "Keyboard", "price": 999.0, "color": "white", "weight": 0.8}
5. Видаляємо товар 4:
200 {"deleted": 4}
6. Повторний запит товару 4:
404 {"error": "товар 4 не знайдено"}
7. Запит з неправильним паролем:
401 {"error": "потрібна аутентифікація"}
```

## Висновки

У роботі об'єднано результати попередніх лабораторних в один проєкт: веб-сервер на Flask
з HTTP Basic аутентифікацією (облікові дані в sqlite, паролі зберігаються як хеші),
REST API каталогу товарів з повним набором методів GET/POST/PUT/DELETE та отримання
курсу валют з API НБУ. Логіку покрито 42 тестами pytest (покриття 99%), зовнішній API НБУ
в тестах підміняється, тому тести не залежать від мережі. Застосунок упаковано в Docker-образ,
а GitHub Actions при кожному push запускає тести, збирає образ, публікує його на Docker Hub
і перевіряє, що опублікований контейнер запускається та відповідає на запити.

Basic Auth передає логін і пароль лише в base64 (це кодування, а не шифрування),
тому в реальному розгортанні сервіс має працювати через HTTPS.
