"""Статистика каталогу товарів: кількість, сумарна вартість, середня, мінімальна й максимальна ціна,
розподіл за кольорами. Підтримує фільтри за кольором і діапазоном ціни."""


class StatsError(ValueError):
    """Неправильні параметри фільтра."""


def parse_price(value, name):
    """Перетворює параметр ціни з рядка запиту на число; None - фільтр не задано."""
    if value is None or value == "":
        return None
    try:
        price = float(value)
    except ValueError:
        raise StatsError(f"{name} має бути числом") from None
    if price < 0:
        raise StatsError(f"{name} не може бути від'ємним")
    return price


def filter_items(items, color=None, min_price=None, max_price=None):
    """Відбирає товари за кольором (без урахування регістру) і діапазоном ціни включно."""
    if min_price is not None and max_price is not None and min_price > max_price:
        raise StatsError("min_price не може бути більшим за max_price")
    result = []
    for item in items:
        if color and (item.get("color") or "").lower() != color.lower():
            continue
        if min_price is not None and item["price"] < min_price:
            continue
        if max_price is not None and item["price"] > max_price:
            continue
        result.append(item)
    return result


def compute_stats(items):
    """Зведена статистика за списком товарів."""
    if not items:
        return {"count": 0, "total_value": 0.0, "avg_price": None, "min_price": None, "max_price": None,
                "by_color": {}}
    prices = [item["price"] for item in items]
    by_color = {}
    for item in items:
        color = item.get("color") or "unknown"
        group = by_color.setdefault(color, {"count": 0, "total": 0.0})
        group["count"] += 1
        group["total"] += item["price"]
    for group in by_color.values():
        group["avg_price"] = round(group.pop("total") / group["count"], 2)
    return {
        "count": len(items),
        "total_value": round(sum(prices), 2),
        "avg_price": round(sum(prices) / len(prices), 2),
        "min_price": min(prices),
        "max_price": max(prices),
        "by_color": dict(sorted(by_color.items())),
    }
