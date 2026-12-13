"""Построчная сверка HTTP 404 с разметкой AIT v2.0, узел intranet_server."""

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from zipfile import BadZipFile, ZipFile

DEFAULT_ARCHIVE = (Path(__file__).resolve().parents[2] / "datasets" / "public"
                   / "ait-v2" / "samples" / "intranet-server.zip")
NAME = "intranet_server/logs/apache2/intranet.smith.russellmitchell.com-access.log.2"
# Только формат выбранного файла Apache. Код после поля запроса, до размера ответа.
REQUEST = re.compile(rb'^\S+ \S+ \S+ \[[^\]]+\] "(?:[^"\\]|\\.)*" (\d{3}) ')


def compare(records, labels):
    """Номер строки берётся до фильтрации, для каждой строки возможна одна отметка."""
    marked = set()
    for entry in labels:
        item = json.loads(entry)
        i = item["line"]
        if type(i) is not int or i < 1 or i in marked or not item["labels"]:
            raise ValueError(f"Недопустимая или повторная метка строки {i}")
        marked.add(i)

    counts = Counter()
    total = 0
    for total, entry in enumerate(records, start=1):
        m = REQUEST.match(entry)
        if not m:
            raise ValueError(f"Не найден статус HTTP в строке {total}")
        code = int(m[1])
        counts[code if code in (200, 404) else "other", total in marked] += 1
    if not total or (marked and max(marked) > total):
        raise ValueError("Пустой журнал или метка за его пределами")
    return counts


def from_zip(path):
    """Читаем только два конкретных файла, ничего не распаковываем на диск."""
    with ZipFile(path) as archive:
        names = set(archive.namelist())
        for root in ("", "AIT-v2.0/"):
            source = root + "gather/" + NAME
            labels = root + "labels/" + NAME
            if source in names and labels in names:
                with archive.open(source) as log, archive.open(labels) as truth:
                    return compare(log, truth)
    raise ValueError("Нужен russellmitchell.zip из AIT v2.0 или учебный ZIP с AIT-v2.0/")


def main():
    if sys.platform == "win32" and not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", nargs="?", type=Path, default=DEFAULT_ARCHIVE,
                        help="Путь к ZIP. По умолчанию используется учебная копия AIT.")
    try:
        counts = from_zip(parser.parse_args().archive)
    except (OSError, ValueError, BadZipFile, KeyError) as exc:
        parser.exit(1, f"Ошибка сверки AIT: {exc}\n")
    print("HTTP       с меткой    без метки")
    for group in (404, 200, "other"):
        print(f"{str(group):<8} {counts[group, True]:>10} {counts[group, False]:>12}")
    missed = counts[200, True] + counts["other", True]
    print(f"Всего строк: {sum(counts.values())}. "
          f"С меткой вне 404: {missed}. Без метки среди 404: {counts[404, False]}.")


if __name__ == "__main__":
    main()
