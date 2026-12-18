"""Самопроверка двух представлений одной записи journalctl в работе 01."""

import argparse
import csv
from datetime import datetime
from pathlib import Path

TEMPLATE = Path(__file__).parent / "data" / "observation.csv"
REPORT = Path.home() / "Workspace" / "reports" / "lab01" / TEMPLATE.name


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as src:
        return list(csv.reader(src, strict=True))


def check(path):
    fields = read_csv(TEMPLATE)[0]
    rows = read_csv(path)
    if not rows or rows[0] != fields:
        raise ValueError("Сверьте заголовки A1:H1 с бланком. Разделитель CSV — запятая.")
    if len(rows) != 3:
        raise ValueError("Нужны заголовок и две строки данных. Проверьте диапазон A2:H3.")

    times = []
    for number, (source, offset) in enumerate(
        [("journalctl-msk", "+03:00"), ("journalctl-utc", "+00:00")], start=2
    ):
        row = rows[number - 1]
        if len(row) != len(fields):
            raise ValueError(
                f"В строке {number} полей {len(row)}, ожидалось {len(fields)}. "
                "Если время разбилось по двоеточиям, повторите вставку только с Tab."
            )
        for column, value in zip("ABCDEFGH", row):
            if not value.strip():
                raise ValueError(f"Заполните ячейку {column}{number}.")
        if row[0] != source:
            raise ValueError(f"В A{number} ожидается {source}.")
        try:
            stamp = datetime.fromisoformat(row[2])
        except ValueError:
            raise ValueError(f"Скопируйте в C{number} отметку из short-iso целиком.") from None
        if stamp.isoformat(timespec="seconds") != row[2] or not row[2].endswith(offset):
            raise ValueError(f"Проверьте C{number}. Нужны дата, время до секунд и смещение {offset}.")
        times.append(stamp)

    for index, column in enumerate("ABCDEFGH"):
        if column not in ("A", "C") and rows[1][index] != rows[2][index]:
            raise ValueError(f"Сверьте {column}2 и {column}3. Поле {fields[index]} должно совпадать.")
    if times[0] != times[1]:
        raise ValueError("C2 и C3 указывают на разные моменты. Проверьте также дату при переходе через полночь.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, nargs="?", default=REPORT, help="Путь к observation.csv")
    args = parser.parse_args()
    try:
        check(args.file)
    except UnicodeDecodeError:
        parser.exit(1, "Сохраните CSV в кодировке UTF-8.\n")
    except csv.Error:
        parser.exit(1, "Проверьте кавычки и разделители в CSV.\n")
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print("OK — две строки по восемь полей. МСК и UTC указывают на один момент.")
