"""Чтение сохранённых IP-индикаторов без внешних запросов."""

import csv
from ipaddress import ip_address


def read_indicators(path):
    """Сверяем полные адреса, без поиска подстрок и сетевых запросов."""
    with path.open(encoding="utf-8-sig", newline="") as src:
        indicators = {str(ip_address(row["ip"])) for row in csv.DictReader(src)}
    if not indicators:
        raise ValueError("Пустая выборка индикаторов")
    return indicators
