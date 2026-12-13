"""Проверка двух полных журналов Loghub v8 без распаковки на диск."""

import argparse
import re
import tarfile
from collections import Counter
from pathlib import Path

DEFAULT = Path(__file__).resolve().parents[2] / "datasets" / "public" / "loghub"
DIRECT = re.compile(rb"sshd\[\d+\]: Failed password for ")
REPEAT = re.compile(rb"message repeated (\d+) times: \[ Failed password for ")
ERROR = re.compile(rb"^\[[^]]+\] \[error\]")


def count_ssh(rows):
    counts = Counter()
    for number, row in enumerate(rows, 1):
        counts["rows"] += 1
        if b"Failed password for" not in row:
            continue
        match = REPEAT.search(row)
        if match:
            counts["summaries"] += 1
            counts["repeats"] += int(match[1])
        elif DIRECT.search(row):
            counts["direct"] += 1
        else:
            raise ValueError(f"SSH.log, line {number}: unexpected format")
    return counts


def count_apache(rows):
    counts = Counter()
    for row in rows:
        counts["rows"] += 1
        counts["errors"] += int(bool(ERROR.match(row)))
        counts["missing"] += int(b"File does not exist:" in row)
    return counts


def analyze(name, path=None):
    filename = name + ".log"
    with tarfile.open(path or DEFAULT / (name + ".tar.gz"), "r:gz") as archive:
        member = archive.getmember(filename)
        if not member.isfile():
            raise ValueError(f"Expected a regular file: {filename}")
        with archive.extractfile(member) as src:
            return count_ssh(src) if name == "SSH" else count_apache(src)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=("SSH", "Apache"))
    parser.add_argument("archive", nargs="?", type=Path)
    args = parser.parse_args()
    try:
        counts = analyze(args.name, args.archive)
    except (OSError, KeyError, ValueError, tarfile.TarError) as exc:
        parser.exit(1, f"Loghub: {exc}\n")
    for field in sorted(counts):
        print(f"{field}: {counts[field]}")
