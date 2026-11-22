"""HTTP Basic аутентифікація для Flask."""
import hmac
from functools import wraps

from flask import jsonify, request

import database


def check_user(username, password):
    """True, якщо користувач існує і пароль правильний."""
    saved_hash = database.get_password_hash(username)
    if saved_hash is None:
        return False
    return hmac.compare_digest(saved_hash, database.hash_password(password))


def requires_auth(func):
    """Декоратор: пропускає запит лише з правильним заголовком Authorization: Basic."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        auth = request.authorization
        if not auth or not check_user(auth.username, auth.password):
            response = jsonify({"error": "потрібна аутентифікація"})
            response.status_code = 401
            response.headers["WWW-Authenticate"] = 'Basic realm="shop"'
            return response
        return func(*args, **kwargs)
    return wrapper
