"""Автономная проверка учебного примера и состава тестовой части SSH32."""
import csv
import json
from datetime import datetime
from ipaddress import IPv4Address, IPv4Network
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
TEST_NETS = tuple(IPv4Network(net) for net in
                  ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24"))


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, strict=True))


def stamp(value):
    point = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if point.tzinfo is None:
        raise ValueError("Для сравнения нужно смещение UTC")
    return point


def normalize(values):
    addresses = set()
    invalid = []
    duplicates = 0
    for value in values:
        try:
            ip = IPv4Address(value.strip())
        except ValueError:
            invalid.append(value)
            continue
        if ip in addresses:
            duplicates += 1
        addresses.add(ip)
    return addresses, invalid, duplicates


def training(cutoff):
    rows = read_csv(HERE / "training-a.csv")
    reply = json.loads((HERE / "training-b.json").read_text(encoding="utf-8"))
    data = {}
    for key, items in (("A", rows), ("B", [dict(item, retrieved_utc=reply["retrieved_utc"])
                                           for item in reply["items"]])):
        known = [row["ip"] for row in items if stamp(row["retrieved_utc"]) <= stamp(cutoff)]
        data[key] = normalize(known) if known else None
    return data


def availability():
    """Проверяем совпадение только с выборкой, существовавшей к началу эпизода."""
    feed = read_csv(PROJECT / "datasets/indicators/blocklist-de/ioc.csv")
    rows = read_csv(HERE.parent / "results/ssh32/episodes.csv")
    test = [r for r in rows if 9 <= int(r["episode"][1:]) <= 32]
    hits = reserved = 0
    for row in test:
        ip = IPv4Address(row["ip"])
        hit = any(IPv4Address(item["ip"]) == ip and
                  stamp(item["retrieved_utc"]) <= stamp(row["start_utc"]) for item in feed)
        if int(hit) != int(row["ioc"]):
            raise ValueError(f'Проверьте время, версию списка и признак ioc в {row["episode"]}')
        hits += hit
        if not hit and any(ip in net for net in TEST_NETS):
            reserved += 1
    return len(test), hits, reserved


if __name__ == "__main__":
    for point in ("2026-01-24T09:00:00Z", "2026-01-24T09:15:00Z"):
        print("Учебный пример", point)
        example = training(point)
        for key, result in example.items():
            if result is None:
                print(key, "на этот момент данных нет")
                continue
            ips, errors, repeats = result
            print(key, "адреса", *map(str, sorted(ips)), "повторы", repeats,
                  "ошибки", ", ".join(errors) or "нет")
        if all(example.values()):
            a, b = example["A"][0], example["B"][0]
            print("Общих", len(a & b), "всего", len(a | b), "добавил B", len(b - a))
    total, matched, docs = availability()
    print("SSH32. Эпизодов", total, "совпадений", matched, "без совпадений", total - matched,
          "из них TEST-NET", docs)
