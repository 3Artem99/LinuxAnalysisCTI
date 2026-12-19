"""Сверка двух архивных IPv4-списков SSH. Выводим только агрегаты."""
import argparse
import hashlib
import json
from ipaddress import IPv4Address
from pathlib import Path
from urllib.request import urlopen

REVISION = "fa698388d8da40a616409b39fb4e7a908121408a"
BASE = f"https://raw.githubusercontent.com/firehol/blocklist-ipsets/{REVISION}/"
FILES = (
    ("blocklist_de_ssh.ipset", "2026-12-18T07:06:03Z", "2026-12-18T19:49:51Z",
     "27caf07f474e6c590d233718b06c87330a8b4817dc2826880a7bdb8d23b4ae7d"),
    ("bruteforceblocker.ipset", "2026-12-18T07:20:33Z", "2026-12-18T19:49:52Z",
     "58b52a02e7d728f61a273533058a9852ddcc218eca4c068b87164d6b0c3f418d"),
)
RESULT = Path(__file__).with_name("ssh-snapshot.json")


def parse(raw):
    ips = set()
    rows = invalid = 0
    for line in raw.decode("utf-8-sig").splitlines():
        value = line.split("#", 1)[0].strip()
        if not value:
            continue
        rows += 1
        try:
            ips.add(IPv4Address(value))
        except ValueError:
            invalid += 1
    if not ips:
        raise ValueError("Нет одиночных IPv4. Проверьте формат исходного файла.")
    return ips, dict(rows=rows, invalid=invalid, duplicates=rows-invalid-len(ips), unique=len(ips))


def compare(directory, fetch=False):
    sets, sources = [], []
    for name, date, retrieved, digest in FILES:
        path = directory / name
        if not path.exists() and fetch:
            with urlopen(BASE + name, timeout=30) as r:
                raw = r.read(2_000_000)
        else:
            raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f"{name} отличается от эталона. Проверьте ревизию и сумму SHA-256.")
        ips, stats = parse(raw)
        if fetch and not path.exists():
            directory.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as out:
                out.write(raw)
        sets.append(ips)
        sources.append(dict(file=name, source_utc=date, author_retrieved_utc=retrieved,
                            sha256=digest, **stats))
    a, b = sets
    return dict(revision=REVISION, sources=sources, only_a=len(a-b), only_b=len(b-a),
                shared=len(a & b), union=len(a | b), jaccard=round(len(a & b)/len(a | b), 6))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path, help="Каталог с двумя файлами .ipset")
    cli.add_argument("--fetch", action="store_true", help="Получить недостающие файлы из архива FireHOL")
    args = cli.parse_args()
    try:
        result = compare(args.directory, args.fetch)
        if result != json.loads(RESULT.read_text(encoding="utf-8")):
            raise ValueError("Сводка отличается от авторской")
        print(json.dumps(result, indent=2))
    except (OSError, ValueError) as error:
        cli.exit(1, f"Проверка прервана. {error}\nБез архива доступна сводка research/sources/ssh-snapshot.json\n")
