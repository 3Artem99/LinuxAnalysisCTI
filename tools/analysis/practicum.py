"""Опыты №7★. Без аргументов показывает один расчёт, исходники никогда не меняет."""
import argparse
import csv
import json
from hashlib import sha256

from tools.analysis.experiment import (DATA, INDICATORS, OUTCOMES, ROOT, RULES, SOURCE,
                                        as_csv, metrics)
from tools.enrichment.indicators import read_indicators
from tools.parsing.ssh_events import group, peak

TRANSFER = DATA / "synthetic/ssh-transfer16"
OUTPUT = ROOT / "research/results/practicum"
WIDTHS = (60, 100, 180, 240, 300, 301, 600)
SOURCES = ROOT / "research/sources"


def load(transfer=False):
    base = TRANSFER if transfer else SOURCE
    feed = base / "ioc.csv" if transfer else INDICATORS
    raw = (base / "events.log").read_text(encoding="utf-8-sig").splitlines()
    episodes = group(raw)
    ips = read_indicators(feed)
    numbers = {ip: f"I{i:02}" for i, ip in enumerate(sorted(ips, key=lambda x: tuple(map(int, x.split(".")))), 1)}
    with (base / "labels.csv").open(encoding="utf-8-sig", newline="") as src:
        labels = list(csv.DictReader(src))
    if len(episodes) != (16 if transfer else 32) or len(episodes) != len(labels) or len(ips) != 10:
        raise ValueError("Проверьте число эпизодов и индикаторов.")
    result = []
    for i, (episode, label) in enumerate(zip(episodes, labels), 1):
        key = ("T" if transfer else "E") + f"{i:02}"
        split = "transfer" if transfer else ("control" if i <= 8 else "test")
        if (key != label["episode"] or split != label["split"] or
                label["lines"] != " ".join(map(str, episode.lines)) or
                label["review"] not in ("0", "1") or not label["basis"].strip()):
            raise ValueError(f"{key} — проверьте границы и разметку.")
        if split == "control":
            continue
        result.append(dict(id=key, key=numbers.get(episode.ip, ""), account=episode.user,
                           review=int(label["review"]), basis=label["basis"],
                           lines=[[n, raw[n-1]] for n in episode.lines],
                           failures=episode.failures))
    return result


def pack(episodes):
    # В браузере берём время непосредственно из строк Failed.
    return [{k: v for k, v in e.items() if k != "failures"} for e in episodes]


def data():
    snap = json.loads((SOURCES / "ssh-snapshot.json").read_text(encoding="utf-8"))
    return dict(train=pack(load()), transfer=pack(load(True)), widths=WIDTHS, archive=snap)


def predict(episodes, rule="either", window=300, threshold=5, omit=()):
    if rule not in RULES or not 1 <= window <= 600 or not 1 <= threshold <= 8:
        raise ValueError("Допустимы окно 1–600 секунд и порог 1–8.")
    if not set(omit) <= {f"I{i:02}" for i in range(1, 11)}:
        raise ValueError("Исключить можно только I01–I10.")
    decisions = []
    for e in episodes:
        hits = peak(e["failures"], window)
        ip = bool(e["key"]) and e["key"] not in omit
        burst = hits >= threshold
        flag = dict(ioc=ip, burst=burst, either=ip or burst, both=ip and burst)[rule]
        decisions.append(dict(episode=e["id"], indicator=e["key"], peak=hits,
                              ioc=int(ip), burst=int(burst), alert=int(flag)))
    return decisions


def evaluate(episodes, rule="either", window=300, threshold=5, omit=(), fp=1, fn=10):
    rows = predict(episodes, rule, window, threshold, omit)
    for e, row in zip(episodes, rows):
        row["verdict"] = OUTCOMES[e["review"], row["alert"]]
    result = metrics(rows, "verdict")
    result["rule"] = rule
    result.update(window_s=window, threshold=threshold, omitted=" ".join(sorted(set(omit))),
                  fp_cost=fp, fn_cost=fn, cost=result["FP"]*fp+result["FN"]*fn)
    return result, rows


def tables():
    train, transfer = load(), load(True)
    baseline, base = evaluate(train)
    grid = [evaluate(train, rule, width, k)[0] for rule in RULES
            for width in WIDTHS for k in range(1, 9)]
    loss = []
    for i in range(1, 11):
        code = f"I{i:02}"
        scores, variants = evaluate(train, omit=[code])
        scores["matches_removed"] = " ".join(r["episode"] for r in variants if r["indicator"] == code)
        scores["alerts_removed"] = " ".join(a["episode"] for a, b in zip(base, variants)
                                            if a["alert"] != b["alert"])
        loss.append(scores)
    fixed, cases = evaluate(transfer)
    return {"grid.csv": grid, "loss.csv": loss,
            "transfer.csv": [dict(dataset=name, **row) for name, row in
                             (("SSH32-test", baseline), ("SSH16", fixed))],
            "transfer-cases.csv": cases}


def check_inputs():
    wanted = {p.relative_to(DATA).as_posix() for p in (SOURCE / "events.log", SOURCE / "labels.csv",
              INDICATORS, TRANSFER / "events.log", TRANSFER / "labels.csv", TRANSFER / "ioc.csv")}
    for line in (DATA / "checksums.sha256").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        if name in wanted and sha256((DATA / name).read_bytes()).hexdigest() == digest:
            wanted.remove(name)
    if wanted:
        raise ValueError("Проверьте SHA-256 файлов " + ", ".join(sorted(wanted)))


def reproduce(write=False):
    check_inputs()
    for name, table in tables().items():
        target = OUTPUT / name
        raw = as_csv(table)
        if write:
            OUTPUT.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        elif target.read_bytes() != raw:
            raise ValueError(f"Расхождение в {name}")
        print(f"OK  {name}  {len(table)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="сверить четыре таблицы без записи")
    mode.add_argument("--write", action="store_true", help="пересоздать авторские таблицы")
    mode.add_argument("--transfer", action="store_true", help="проверить на SSH16")
    parser.add_argument("--rule", choices=RULES, default="either")
    parser.add_argument("--window", type=int, default=300)
    parser.add_argument("--threshold", type=int, default=5)
    parser.add_argument("--omit", action="append", default=[], help="исключить I01… I10, можно несколько раз")
    parser.add_argument("--fp", type=int, choices=range(101), metavar="0…100", default=1)
    parser.add_argument("--fn", type=int, choices=range(101), metavar="0…100", default=10)
    args = parser.parse_args()
    try:
        if args.write or args.check:
            if (args.rule, args.window, args.threshold, args.omit, args.fp, args.fn) != ("either", 300, 5, [], 1, 10):
                parser.error("Для авторских таблиц запустите --check или --write без изменения настроек.")
            return reproduce(args.write)
        if args.transfer and args.omit:
            parser.error("В SSH16 свой список. Переносится правило с полным списком.")
        check_inputs()
        scores, cases = evaluate(load(args.transfer), args.rule, args.window, args.threshold,
                                 args.omit, args.fp, args.fn)
        print(as_csv([scores]).decode().strip())
        print(as_csv(cases).decode().strip())
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Ошибка. {exc}\n")


if __name__ == "__main__":
    main()
