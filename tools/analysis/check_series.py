"""Самопроверка таблицы series.csv в учебной Xubuntu, работа 02."""

import argparse
import csv
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from tools.enrichment.indicators import read_indicators
from tools.parsing.ssh_events import LINE, THRESHOLD, WINDOW, peak

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / "labs/02-authentication/data/series.csv"
REPORT = Path.home() / "Workspace/reports/lab02/series.csv"
LOG = ROOT / "datasets/synthetic/ssh-basic/ssh-sample.log"
IOC = ROOT / "datasets/indicators/blocklist-de/ioc.csv"


def expected_rows():
    """В коротком журнале все события одного дня, каждый IP соответствует одной серии."""
    indicators = read_indicators(IOC)
    series = defaultdict(list)
    previous = None
    for number, line in enumerate(LOG.read_text(encoding="utf-8-sig").splitlines(), 1):
        # У этого журнала нет года и смещения. Для интервалов достаточно времени суток.
        prefix = "Nov 22 "
        event = LINE.fullmatch(line, len(prefix)) if line.startswith(prefix) else None
        if not event:
            raise ValueError(f"Проверьте исходный журнал, строка {number}.")
        stamp = datetime.strptime(event["time"], "%H:%M:%S")
        if previous is not None and stamp < previous:
            raise ValueError(f"Нарушена хронология журнала в строке {number}.")
        previous = stamp
        key = event["host"], event["user"], event["ip"]
        series[key].append((number, stamp, event["status"]))

    expected = {}
    for (_, _, ip), entries in series.items():
        if ip in expected:
            raise ValueError("Для этого журнала недостаточно группировки по IP.")
        failed = [time for _, time, status in entries if status == "Failed"]
        expected[ip] = [
            ip, entries[0][1].strftime("%H:%M:%S"), entries[-1][1].strftime("%H:%M:%S"),
            str(len(failed)), str(len(entries) - len(failed)),
            str(int(peak(failed, WINDOW) >= THRESHOLD)), str(int(ip in indicators)),
            " ".join(str(number) for number, _, _ in entries),
        ]
    return expected


HINTS = (
    "Сверьте IP после from.",
    "Нужно время первого события в виде ЧЧ:ММ:СС. Задайте текстовый формат.",
    "Нужно время последнего события, включая успешный вход, в виде ЧЧ:ММ:СС.",
    "Посчитайте только записи Failed password этого адреса.",
    "Посчитайте только записи Accepted password этого адреса.",
    "Поставьте 1, если за 300 секунд было хотя бы пять отказов, иначе 0.",
    "Сравните весь адрес с полем ip в ioc.csv. Запишите 1 или 0.",
    "Перечислите номера исходных строк по порядку через пробел, включая успешные входы.",
)


def check(path):
    with TEMPLATE.open(encoding="utf-8-sig", newline="") as src:
        fields = next(csv.reader(src))
    with path.open(encoding="utf-8-sig", newline="") as src:
        try:
            rows = list(csv.reader(src, strict=True))
        except csv.Error:
            raise ValueError("Проверьте кавычки. Разделитель CSV — запятая.") from None
    if not rows or rows[0] != fields:
        raise ValueError("Сверьте заголовки A1:H1 с бланком. Разделитель CSV — запятая.")
    expected = expected_rows()
    if len(rows) - 1 != len(expected):
        raise ValueError("Нужны заголовок и три серии, по одной строке на каждый IP.")
    seen = set()
    for n, row in enumerate(rows[1:], 2):
        if len(row) != len(fields):
            raise ValueError(f"Строка {n}. Ожидалось восемь полей. Проверьте разделители.")
        ip = row[0]
        if ip not in expected:
            raise ValueError(f"A{n} (ip). {HINTS[0]}")
        if ip in seen:
            raise ValueError(f"A{n} (ip). Этот адрес уже есть в другой строке.")
        seen.add(ip)
        for col, field, actual, wanted, hint in zip("ABCDEFGH", fields, row, expected[ip], HINTS):
            if actual != wanted:
                raise ValueError(f"{col}{n} ({field}). {hint}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, nargs="?", default=REPORT, help="Путь к series.csv")
    args = parser.parse_args()
    try:
        check(args.file)
    except UnicodeDecodeError:
        parser.exit(1, "Сохраните CSV в кодировке UTF-8.\n")
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print("OK — три серии совпали с журналом и выборкой индикаторов.")
