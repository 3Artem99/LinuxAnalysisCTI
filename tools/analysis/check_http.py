"""Самопроверка http.csv в учебной Xubuntu, работа 04. Файл не изменяется."""

import argparse
import csv
from pathlib import Path
from zipfile import BadZipFile

from tools.analysis.ait_http import DEFAULT_ARCHIVE, from_zip

REPORT = Path.home() / "Workspace/reports/lab04/http.csv"
FIELDS = ["status", "marked", "unmarked", "total"]


def expected_rows():
    counts = from_zip(DEFAULT_ARCHIVE)
    rows = {}
    for code in (404, 200, "other"):
        marked = counts[code, True]
        unmarked = counts[code, False]
        rows[str(code)] = (marked, unmarked, marked + unmarked)
    rows["total"] = tuple(sum(column) for column in zip(*rows.values()))
    return rows


def check(path):
    with path.open(encoding="utf-8-sig", newline="") as src:
        try:
            rows = list(csv.reader(src, strict=True))
        except csv.Error:
            raise ValueError("Проверьте кавычки. Разделитель CSV — запятая.") from None
    if not rows or rows[0] != FIELDS:
        raise ValueError("Сверьте заголовки A1:D1 с бланком. Разделитель CSV — запятая.")
    if len(rows) != 5:
        raise ValueError("Нужны заголовок и четыре строки для 404, 200, other и total.")
    expected = expected_rows()
    seen = set()
    for number, row in enumerate(rows[1:], 2):
        if len(row) != 4:
            raise ValueError(f"Строка {number}. Проверьте разделители, должно быть четыре поля.")
        group = row[0]
        if group not in expected or group in seen:
            raise ValueError(f"A{number} (status). Каждая группа должна встретиться ровно один раз.")
        seen.add(group)
        for index, value in enumerate(expected[group], 1):
            if row[index] == str(value):
                continue
            if group == "total":
                hint = "Сложите значения трёх групп в этом столбце."
            elif index == 3:
                hint = f"Сложите B{number} и C{number}."
            else:
                label = "с меткой" if index == 1 else "без метки"
                hint = f"Сверьте число строк {label} для {group} с выводом ait_http.py."
            raise ValueError(f"{'ABCD'[index]}{number} ({FIELDS[index]}). {hint}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, nargs="?", default=REPORT, help="Путь к http.csv")
    args = parser.parse_args()
    try:
        check(args.file)
    except UnicodeDecodeError:
        parser.exit(1, "Сохраните CSV в кодировке UTF-8.\n")
    except (OSError, ValueError, BadZipFile) as error:
        parser.exit(1, f"{error}\n")
    print("OK — три группы HTTP и итоги совпали с журналом доступа и разметкой AIT.")
