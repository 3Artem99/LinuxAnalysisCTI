"""Показывает время и идентификаторы выбранных записей AIT без текста команд."""

import argparse
import json
import re
from datetime import datetime, timezone
from zipfile import BadZipFile, ZipFile

from tools.analysis.ait_http import DEFAULT_ARCHIVE, NAME, REQUEST

BASE = "intranet_server/logs/"
SLICES = {
    NAME: (8528, 8530),
    BASE + "auth.log": (145, 152),
    BASE + "audit/audit.log": (1860, 1868),
}
AUDIT = re.compile(rb"type=(\w+) msg=audit\((\d+\.\d+):(\d+)\): pid=(\d+) ")
AUTH = re.compile(rb"^(\w+ +\d+ \d+:\d+:\d+) \S+ ([\w-]+)(?:\[(\d+)\])?:")


def describe(name, row):
    if name == NAME:
        status = REQUEST.match(row)
        stamp = re.search(rb"\[([^]]+)\]", row)
        if status and stamp:
            return f"{stamp[1].decode('ascii')} HTTP {status[1].decode('ascii')}"
    elif name.endswith("/auth.log"):
        event = AUTH.match(row)
        if event:
            stamp, process, pid = event.groups(default=b"-")
            return f"{stamp.decode('ascii')} {process.decode('ascii')} pid={pid.decode('ascii')}"
    else:
        event = AUDIT.match(row)
        if event:
            action, epoch, serial, pid = event.groups()
            stamp = datetime.fromtimestamp(float(epoch), timezone.utc)
            return (f"{stamp.isoformat(timespec='milliseconds')} {action.decode('ascii')} "
                    f"id={serial.decode('ascii')} pid={pid.decode('ascii')}")
    raise ValueError(f"Unexpected record in {name}")


def timeline(path, include_labels=False):
    """Файлы показываются отдельно. Часовой пояс auth.log предстоит обосновать."""
    with ZipFile(path) as archive:
        if "gather/" + NAME in archive.namelist():
            root = ""
        else:
            root = "AIT-v2.0/"
        for name, (first, last) in SLICES.items():
            marked = set()
            if include_labels:
                with archive.open(root + "labels/" + name) as labels:
                    marked = {json.loads(entry)["line"] for entry in labels}
            count = 0
            with archive.open(root + "gather/" + name) as rows:
                for i, row in enumerate(rows, 1):
                    if i < first:
                        continue
                    if i > last:
                        break
                    count += 1
                    yield name, i, describe(name, row), i in marked if include_labels else None
            if count != last - first + 1:
                raise ValueError(f"Missing lines in {name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", nargs="?", default=DEFAULT_ARCHIVE)
    parser.add_argument("--labels", action="store_true", help="Показать наличие метки AIT")
    args = parser.parse_args()
    previous = None
    try:
        for name, number, event, marked in timeline(args.archive, args.labels):
            if name != previous:
                print(f"\n{name}")
                previous = name
            status = "" if marked is None else f" marked={int(marked)}"
            print(f"{number:4}  {event}{status}")
    except (OSError, BadZipFile, KeyError, ValueError) as exc:
        parser.exit(1, f"AIT: {exc}\n")
