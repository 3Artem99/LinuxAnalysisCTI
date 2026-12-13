"""Воспроизведение опыта SSH32. Запуск из корня проекта, Python 3.9+."""

import argparse
import csv
import io
import sys
from collections import Counter
from pathlib import Path

from tools.parsing.ssh_events import THRESHOLD, WINDOW, detect

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "datasets"
SOURCE = DATA / "synthetic" / "ssh-32-episodes"
INDICATORS = DATA / "indicators" / "blocklist-de" / "ioc.csv"
OUTPUT = ROOT / "research" / "results" / "ssh32"
RULES = ("ioc", "burst", "either", "both")
SPLITS = {"control": 8, "test": 24}
OUTCOMES = {(1, 1): "TP", (0, 1): "FP", (1, 0): "FN", (0, 0): "TN"}


def as_csv(rows):
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def match_labels(predictions, labels):
    """Проверяем совпадение границ эпизодов до подсчёта ошибок."""
    by_id = {}
    for label in labels:
        eid = label["episode"]
        if eid in by_id:
            raise ValueError(f"{eid}: повторная метка")
        if label["review"] not in ("0", "1") or not (label["basis"] or "").strip():
            raise ValueError(f"{eid}: нужен класс 0 или 1 и его обоснование")
        by_id[eid] = label
    ids = {p["episode"] for p in predictions}
    if ids != set(by_id) or len(ids) != len(predictions):
        raise ValueError("Эпизоды в результатах и в эталоне не совпадают")

    verdicts = []
    for p in predictions:
        eid = p["episode"]
        label = by_id[eid]
        if label["lines"] != p["lines"]:
            raise ValueError(f"{eid}: строки эпизода расходятся с эталоном")
        expected = int(label["review"])
        row = {"episode": eid, "split": label["split"], "review": expected}
        for rule in RULES:
            row[rule] = OUTCOMES[expected, p[rule]]
        for width in (60, 100):
            flag = int(p[f"peak_{width}s"] >= THRESHOLD)
            row[f"burst_{width}s"] = OUTCOMES[expected, flag]
        verdicts.append(row)
    return verdicts


def ratio(a, b):
    return f"{a / b:.4f}" if b else "NA"


def metrics(verdicts, rule):
    c = Counter(v[rule] for v in verdicts)
    tp, fp, fn, tn = (c[key] for key in ("TP", "FP", "FN", "TN"))
    return {
        "rule": rule, "alerts": tp + fp, "TP": tp, "FP": fp, "FN": fn, "TN": tn,
        "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
    }


def score(predictions):
    with (SOURCE / "labels.csv").open(encoding="utf-8-sig", newline="") as src:
        verdicts = match_labels(predictions, csv.DictReader(src))
    if Counter(v["split"] for v in verdicts) != SPLITS:
        raise ValueError("Ожидалось 8 контрольных и 24 проверочных эпизода")
    for i, v in enumerate(verdicts, 1):
        if v["split"] != ("control" if i <= 8 else "test"):
            raise ValueError("Изменено заранее заданное разделение эпизодов")

    # Восемь проверок логики и границ не участвуют ни в одной итоговой метрике.
    test = [v for v in verdicts if v["split"] == "test"]
    summary = [metrics(test, rule) for rule in RULES]
    sensitivity = [
        {"window_s": window, **metrics(test, rule)}
        for window, rule in ((60, "burst_60s"), (100, "burst_100s"), (WINDOW, "burst"))
    ]
    return verdicts, summary, sensitivity


def output(name, rows, check=False):
    path = OUTPUT / name
    data = as_csv(rows)
    if check:
        if not path.is_file() or path.read_bytes() != data:
            raise ValueError(f"Файл {name} отсутствует или устарел. Повторите полный запуск.")
    else:
        OUTPUT.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def run(mode):
    predictions = detect(SOURCE / "events.log", INDICATORS)
    output("episodes.csv", predictions, check=mode in ("check", "score"))
    print(f"Эпизодов: {len(predictions)}. Решения без разметки: research/results/ssh32/episodes.csv")
    if mode == "detect":
        return

    verdicts, summary, sensitivity = score(predictions)
    output("verdicts.csv", verdicts, check=mode == "check")
    output("metrics.csv", summary, check=mode == "check")
    output("windows.csv", sensitivity, check=mode == "check")
    print("Сравнение на 24 эпизодах E09–E32. Контроль E01–E08 исключён.")
    print("Правило  TP  FP  FN  TN   precision  recall      F1")
    for r in summary:
        print("{rule:<8} {TP:>2}  {FP:>2}  {FN:>2}  {TN:>2}   "
              "{precision:>9}  {recall:>6}  {f1:>6}".format(**r))
    if mode == "check":
        print("Все четыре CSV совпали с результатом повторного расчёта.")


def main():
    if sys.platform == "win32" and not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode", choices=("all", "detect", "score", "check"), nargs="?", default="all",
        help="all — весь опыт, detect — только решения, score — сверка, check — без записи",
    )
    try:
        run(parser.parse_args().mode)
    except (OSError, ValueError, KeyError, csv.Error) as exc:
        parser.exit(1, f"Ошибка эксперимента: {exc}\n")


if __name__ == "__main__":
    main()
