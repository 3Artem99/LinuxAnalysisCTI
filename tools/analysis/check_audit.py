"""Сверка audit.csv из работы 05 с двумя журналами учебного архива AIT."""

import argparse
import csv
import re
from datetime import datetime
from itertools import islice
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from tools.analysis.ait_activity import AUDIT, AUTH, BASE, describe
from tools.analysis.ait_http import DEFAULT_ARCHIVE

TEMPLATE = Path(__file__).resolve().parents[2] / "labs/05-system-activity/data/audit.csv"
REPORT = Path.home() / "Workspace/reports/lab05/audit.csv"
HINTS = (
    "Сохраните исходное время целиком. Для Audit возьмите число до двоеточия внутри audit(...).",
    "Проверьте время UTC. В auth.log точность до секунды, в Audit сохраните три знака долей.",
    "Сверьте число в su[...] или поле pid=. У systemd-logind собственный PID.",
    "В Audit нужен номер после двоеточия. Для auth.log поставьте дефис.",
    "Для auth.log укажите Successful su. В журнале аудита скопируйте значение type.",
    "Нужна целевая учётная запись после for или в поле acct.",
)


def expected_rows():
    """Читаем только gather. Для строки 145 берём секунду из связанного события Audit."""
    audit = BASE + "audit/audit.log"
    root = "AIT-v2.0/gather/"
    expected = {}
    with ZipFile(DEFAULT_ARCHIVE) as archive:
        with archive.open(root + BASE + "auth.log") as src:
            row = next(islice(src, 144, 145), b"")
            auth = AUTH.match(row)
            change = re.search(rb": (Successful su) for (\S+) by (\S+)", row)
            if not auth or not auth[3] or not change:
                raise ValueError("Проверьте исходную строку 145 в auth.log.")
            stamp, program, pid = auth.groups()
            action, account = change.group(1, 2)
        with archive.open(root + audit) as src:
            for number, row in enumerate(islice(src, 1859, 1863), 1860):
                event = AUDIT.match(row)
                target = re.search(rb' acct="([^"]+)" ', row)
                if not event or not target:
                    raise ValueError(f"Проверьте исходную строку {number} в audit.log.")
                kind, raw, serial, process = event.groups()
                if process != pid or account != target[1] or b'exe="/bin/' + program + b'"' not in row:
                    raise ValueError(f"Строка {number} не совпадает с auth.log по PID, программе или имени.")
                utc = describe(audit, row).split()[0]
                expected["audit.log", str(number)] = (
                    raw.decode(), utc, process.decode(), serial.decode(), kind.decode(), target[1].decode()
                )
    if len(expected) != 4:
        raise ValueError("Нужны строки 1860–1863 из учебной выборки AIT.")
    first = datetime.fromisoformat(expected["audit.log", "1860"][1])
    expected["auth.log", "145"] = (
        stamp.decode(), first.isoformat(timespec="seconds"), pid.decode(), "-",
        action.decode(), account.decode(),
    )
    return expected


def check(path):
    with TEMPLATE.open(encoding="utf-8-sig", newline="") as src:
        fields = next(csv.reader(src))
    with path.open(encoding="utf-8-sig", newline="") as src:
        try:
            rows = list(csv.reader(src, strict=True))
        except csv.Error:
            raise ValueError("Проверьте кавычки. Разделитель CSV — запятая.") from None
    if not rows or rows[0] != fields:
        raise ValueError("Сверьте заголовки A1:I1 с бланком. Разделитель CSV — запятая.")
    expected = expected_rows()
    if len(rows) - 1 != len(expected):
        raise ValueError("Нужны заголовок, строка 145 из auth.log и четыре строки из audit.log.")
    for n, row in enumerate(rows[1:], 2):
        if len(row) != len(fields):
            raise ValueError(f"В строке {n} должно быть девять полей. При вставке оставьте только Tab.")
        name, line = row[:2]
        if name == "audit/audit.log":
            name = "audit.log"
        if name not in ("auth.log", "audit.log"):
            raise ValueError(f"A{n} (file). Укажите auth.log или audit.log.")
        wanted = expected.pop((name, line), None)
        if wanted is None:
            raise ValueError(f"B{n} (line). Сверьте номер строки и имя файла. Исключите повторы.")
        for i, value in enumerate(wanted, 2):
            actual = row[i]
            if i == 3 and actual.endswith("Z"):
                actual = actual[:-1] + "+00:00"
            if actual != value:
                raise ValueError(f"{'ABCDEFGHI'[i]}{n} ({fields[i]}). {HINTS[i-2]}")
        if not row[-1].strip():
            raise ValueError(f"I{n} (evidence). Укажите признак связи или поясните отметку времени.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, nargs="?", default=REPORT, help="Путь к audit.csv")
    args = parser.parse_args()
    try:
        check(args.file)
    except UnicodeDecodeError:
        parser.exit(1, "Сохраните CSV в кодировке UTF-8.\n")
    except (OSError, ValueError, BadZipFile, KeyError) as error:
        parser.exit(1, f"{error}\n")
    print("OK — пять строк совпали с журналами AIT. Обоснование в evidence проверьте самостоятельно.")
