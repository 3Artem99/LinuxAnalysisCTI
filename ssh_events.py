"""Разбор учебного журнала. Этот модуль не читает эталон и не выходит в сеть."""

import csv
import re
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from ipaddress import ip_address

STAMP = "%Y-%m-%dT%H:%M:%SZ"
GAP = 600
THRESHOLD = 5
WINDOW = 300
LINE = re.compile(
    r"(?P<time>\S+) (?P<host>\S+) sshd\[\d+\]: "
    r"(?P<status>Failed|Accepted) password for (?P<user>\S+) "
    r"from (?P<ip>\S+) port \d+ ssh2"
)


@dataclass
class Episode:
    host: str
    ip: str
    user: str
    start: datetime
    end: datetime
    lines: list = field(default_factory=list)
    failures: list = field(default_factory=list)


def read_indicators(path):
    """Сверяем полные адреса, без поиска подстрок и сетевых запросов."""
    with path.open(encoding="utf-8-sig", newline="") as src:
        indicators = {str(ip_address(row["ip"])) for row in csv.DictReader(src)}
    if not indicators:
        raise ValueError("Пустая выборка индикаторов")
    return indicators


def group(lines):
    """В журнале разрешено чередование разных узлов, IP и пользователей."""
    last_seen = {}
    episodes = []
    previous = None
    for number, line in enumerate(lines, start=1):
        m = LINE.fullmatch(line.rstrip("\r\n"))
        if not m:
            raise ValueError(f"Строка {number}: неизвестный формат сообщения")
        try:
            now = datetime.strptime(m["time"], STAMP)
            ip = str(ip_address(m["ip"]))
        except ValueError as exc:
            raise ValueError(f"Строка {number}: неверное время или IP") from exc
        if previous is not None and now < previous:
            raise ValueError(f"Строка {number}: нарушен порядок времени")
        previous = now
        key = (m["host"], ip, m["user"])
        episode = last_seen.get(key)
        if episode is None or (now - episode.end).total_seconds() > GAP:
            episode = Episode(*key, start=now, end=now)
            last_seen[key] = episode
            episodes.append(episode)
        episode.end = now
        episode.lines.append(number)
        if m["status"] == "Failed":
            episode.failures.append(now)
    if not episodes:
        raise ValueError("Пустой журнал")
    return episodes


def peak(times, seconds):
    """Максимальное число отказов в закрытом окне [t − seconds, t]."""
    window = deque()
    best = 0
    for now in times:
        window.append(now)
        while (now - window[0]).total_seconds() > seconds:
            window.popleft()
        best = max(best, len(window))
    return best


def detect(log_path, ioc_path):
    indicators = read_indicators(ioc_path)
    with log_path.open(encoding="utf-8-sig") as src:
        episodes = group(src)
    results = []
    for i, episode in enumerate(episodes, start=1):
        times = episode.failures
        count = peak(times, WINDOW)
        ioc = episode.ip in indicators
        burst = count >= THRESHOLD
        results.append({
            "episode": f"E{i:02d}",
            "lines": " ".join(map(str, episode.lines)),
            "start_utc": episode.start.strftime(STAMP),
            "end_utc": episode.end.strftime(STAMP),
            "host": episode.host,
            "ip": episode.ip,
            "user": episode.user,
            "failed": len(times),
            "accepted": len(episode.lines) - len(times),
            "peak_60s": peak(times, 60),
            "peak_100s": peak(times, 100),
            "peak_300s": count,
            "ioc": int(ioc),
            "burst": int(burst),
            "either": int(ioc or burst),
            "both": int(ioc and burst),
        })
    return results
