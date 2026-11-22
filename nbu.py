"""Отримання курсу валют з API НБУ (з ЛБ2)."""
import requests

NBU_URL = "https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange"


def get_rate(currency, day):
    """Курс валюти на дату. Повертає float або None, якщо НБУ нічого не віддав."""
    params = {"valcode": currency, "date": day.strftime("%Y%m%d"), "json": ""}
    response = requests.get(NBU_URL, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()
    if not data:
        return None
    return data[0]["rate"]
