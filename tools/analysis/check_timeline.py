"""Лабораторная 06. Сверка хронологии с журналами gather без чтения разметки."""

import argparse
import csv
from datetime import datetime, timezone
from pathlib import Path
from zipfile import BadZipFile

from tools.analysis.ait_activity import BASE, timeline
from tools.analysis.ait_http import DEFAULT_ARCHIVE, NAME

TEMPLATE = Path(__file__).resolve().parents[2] / "labs/06-investigation/data/timeline.csv"
REPORT = Path.home() / "Workspace/reports/lab06/timeline.csv"
WEB = NAME.removeprefix(BASE)
AUTH = "auth.log"
AUDIT = "audit/audit.log"
REQUIRED = ((WEB, 8529), (WEB, 8530), (AUTH, 145), (AUDIT, 1863), (AUDIT, 1864))


def expected_times():
    """В выборке auth.log год и смещение восстанавливаем по сеансу su из Audit."""
    events = {(name.removeprefix(BASE), number): event
              for name, number, event, _ in timeline(DEFAULT_ARCHIVE)}
    anchor = datetime.fromisoformat(events[AUDIT, 1863].split()[0])
    times = {}
    for (name, line), event in events.items():
        if name == WEB:
            stamp = event.split(" HTTP ")[0]
            date = datetime.strptime(stamp, "%d/%b/%Y:%H:%M:%S %z")
            value = date.astimezone(timezone.utc).isoformat(timespec="seconds")
        elif name == AUTH:
            stamp = " ".join(event.split()[:3])
            date = datetime.strptime(f"{anchor.year} {stamp}", "%Y %b %d %H:%M:%S")
            value = date.replace(tzinfo=anchor.tzinfo).isoformat(timespec="seconds")
        else:
            value = event.split()[0]
        times[name, line] = value
    return times


def check(path):
    with TEMPLATE.open(encoding="utf-8-sig", newline="") as src:
        fields = next(csv.reader(src))
    with path.open(encoding="utf-8-sig", newline="") as src:
        try:
            rows = list(csv.reader(src, strict=True))
        except csv.Error:
            raise ValueError("Проверьте кавычки в CSV. Разделитель полей — запятая.") from None
    if not rows or rows[0] != fields:
        raise ValueError("Сверьте A1:H1 с бланком timeline.csv. Разделитель CSV — запятая.")
    if len(rows) == 1:
        raise ValueError("Под заголовком пока нет событий. Вставьте хронологию в A2 и сохраните CSV.")
    expected = expected_times()
    seen = set()
    latest = None
    for n, row in enumerate(rows[1:], 2):
        if len(row) != len(fields):
            raise ValueError(f"В строке {n} нужно восемь полей. При вставке выберите только Tab.")
        for column, field, value in zip("ABCDEFGH", fields, row):
            if not value.strip():
                raise ValueError(f"{column}{n} ({field}). Заполните ячейку.")
        stamp, source, line = row[:3]
        name = source
        for prefix in ("AIT-v2.0/gather/" + BASE, "gather/" + BASE, BASE):
            if source.startswith(prefix):
                name = source[len(prefix):]
                break
        if name not in (WEB, AUTH, AUDIT):
            raise ValueError(f"B{n} (source_file). Сверьте путь внутри каталога logs узла intranet_server.")
        if not (line.isascii() and line.isdecimal() and len(line) <= 4 and (name, int(line)) in expected):
            raise ValueError(f"C{n} (line). Укажите номер из вывода ait_activity для этого файла.")
        key = name, int(line)
        if key in seen:
            raise ValueError(f"C{n} (line). Эта строка журнала уже есть в таблице.")
        seen.add(key)
        if stamp.endswith("Z"):
            stamp = stamp[:-1] + "+00:00"
        if stamp != expected[key]:
            detail = "Сохраните миллисекунды Audit." if name == AUDIT else "Укажите время до секунды."
            raise ValueError(f"A{n} (time_utc). Сверьте время UTC с источником. {detail}")
        moment = datetime.fromisoformat(stamp)
        # У строки без долей секунды нельзя установить порядок с Audit в ту же секунду.
        upper = moment if name == AUDIT else moment.replace(microsecond=999999)
        if latest is not None and upper < latest:
            raise ValueError(f"A{n} (time_utc). Расположите события в хронологическом порядке.")
        if latest is None or moment > latest:
            latest = moment
    for key in REQUIRED:
        if key not in seen:
            raise ValueError(f"Добавьте событие из {key[0]}, строка {key[1]}.")
    return len(seen)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, nargs="?", default=REPORT, help="Путь к timeline.csv")
    args = parser.parse_args()
    try:
        count = check(args.file)
    except UnicodeDecodeError:
        parser.exit(1, "Сохраните CSV в кодировке UTF-8.\n")
    except (OSError, ValueError, BadZipFile, KeyError) as error:
        parser.exit(1, f"{error}\n")
    print(f"OK — проверено событий: {count}. Пути, номера строк, время UTC и порядок верны.")
    print("Содержание столбцов D–H проверьте самостоятельно.")
