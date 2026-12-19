"""Проверки 07★ без сети. При наличии Node сверяем и расчёт в HTML."""
import csv
import hashlib
import html
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from environment.virtualbox.portal import build
from research.sources import snapshot
from tools.analysis import practicum as lab
from tools.analysis.experiment import OUTPUT, detect


class PracticumTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.train = lab.load()
        cls.transfer = lab.load(True)
        cls.tables = lab.tables()

    def test_author_files(self):
        lab.check_inputs()
        self.assertEqual([len(x) for x in self.tables.values()], [224, 10, 2, 16])
        for name, rows in self.tables.items():
            self.assertEqual((lab.OUTPUT / name).read_bytes(), lab.as_csv(rows))

    def test_same_test_split_and_verdicts_as_original(self):
        with (OUTPUT / "verdicts.csv").open(encoding="utf-8-sig") as src:
            reference = [r for r in csv.DictReader(src) if r["split"] == "test"]
        self.assertEqual([r["id"] for r in self.train], [r["episode"] for r in reference])
        for rule in lab.RULES:
            _, rows = lab.evaluate(self.train, rule)
            self.assertEqual([r["verdict"] for r in rows], [r[rule] for r in reference])

    def test_tool_comparison(self):
        rows = detect(lab.SOURCE / "events.log", lab.INDICATORS)
        self.assertEqual(sum(r["failed"] for r in rows), 116)
        self.assertEqual(sum(r["ioc"] for r in rows), 13)
        self.assertEqual(sum(len(r["lines"].split()) for r in rows if r["ioc"]), 56)
        self.assertEqual(sum(bool(e["key"]) for e in self.train), 9)

    def test_decisions_are_blind_to_review(self):
        inputs = [{k: v for k, v in e.items() if k not in ("basis", "review")} for e in self.train]
        self.assertEqual(lab.predict(self.train), lab.predict(inputs))

    def test_exact_boundary_and_lost_signals(self):
        def alerts(**params):
            return {r["episode"] for r in lab.predict(self.train, **params) if r["alert"]}
        self.assertEqual(alerts(window=301)-alerts(), {"E15", "E25"})
        self.assertEqual(alerts(omit=["I04"]), alerts())
        self.assertEqual(alerts()-alerts(omit=["I03", "I05"]), {"E16", "E13"})
        self.assertEqual([r["alerts_removed"] for r in self.tables["loss.csv"] if r["alerts_removed"]],
                         ["E16", "E13", "E24", "E27"])
        self.assertEqual(lab.evaluate(self.train, "both", threshold=8)[0]["precision"], "NA")
        for options in ({"threshold": 0}, {"window": 601}, {"rule": "none"}, {"omit": ["I11"]}):
            with self.assertRaises(ValueError):
                lab.predict(self.train, **options)

    def test_transfer_separate(self):
        # Имя учётной записи может повториться на разных узлах.
        def hosts_ips(source):
            events = lab.group((source / "events.log").read_text(encoding="utf-8").splitlines())
            return {e.host for e in events}, {e.ip for e in events}
        old_hosts, old_ips = hosts_ips(lab.SOURCE)
        new_hosts, new_ips = hosts_ips(lab.TRANSFER)
        self.assertTrue(old_hosts.isdisjoint(new_hosts))
        self.assertTrue(old_ips.isdisjoint(new_ips))
        summary, rows = lab.evaluate(self.transfer)
        self.assertEqual([summary[k] for k in ("TP", "FP", "FN", "TN")], [5, 6, 1, 4])
        self.assertEqual([r["episode"] for r in rows if r["verdict"] == "FN"], ["T06"])
        self.assertEqual(sum(len(r["lines"]) for r in self.transfer), 66)

    def test_archive_aggregates(self):
        result = json.loads(snapshot.RESULT.read_text(encoding="utf-8"))
        self.assertEqual(result["revision"], snapshot.REVISION)
        a, b = result["sources"]
        self.assertEqual([r["sha256"] for r in (a, b)], [row[-1] for row in snapshot.FILES])
        common = result["shared"]
        self.assertEqual(a["unique"] - common, result["only_a"])
        self.assertEqual(b["unique"] - common, result["only_b"])
        self.assertEqual(a["unique"] + b["unique"] - common, result["union"])
        self.assertEqual(round(common / result["union"], 6), result["jaccard"])

    def test_offline_snapshot_parser(self):
        data = (b"# header\n192.0.2.1\n192.0.2.2 # ip\n 192.0.2.1\n192.0.2.999\n",
                b"192.0.2.2\n192.0.2.3\n")
        with tempfile.TemporaryDirectory() as tmp:
            files = []
            for i, raw in enumerate(data):
                path = Path(tmp) / str(i)
                path.write_bytes(raw)
                files.append((path.name, "", "", hashlib.sha256(raw).hexdigest()))
            with patch.object(snapshot, "FILES", files):
                result = snapshot.compare(Path(tmp))
                self.assertEqual(result["shared"], 1)
                self.assertEqual(result["union"], 3)
                self.assertEqual(result["sources"][0]["invalid"], 1)
                self.assertEqual(result["sources"][0]["duplicates"], 1)
                path.write_bytes(b"other")
                with self.assertRaises(ValueError):
                    snapshot.compare(Path(tmp))
                self.assertEqual(path.read_bytes(), b"other")

    def test_optional_guide(self):
        page = build.research_guide().decode("utf-8")
        self.assertIn('id="r7-answer-transfer" hidden', page)
        self.assertIn("mountResearch(document)", page)
        self.assertNotIn("/* RESEARCH */", page)
        for i in range(1, 11):
            self.assertEqual(page.count(f'<section id="step{i}">'), 1)
            self.assertGreaterEqual(page.count(f'href="#step{i}"'), 1)

    def test_xubuntu_guide_steps_and_shortcuts(self):
        lesson = build.render("07")
        text = (build.LABS / "07-research/virtualbox/README.md").read_text(encoding="utf-8")
        steps = re.findall(r'<section id="step(\d+)">(.*?)</section>', lesson, re.S)
        self.assertEqual(len(steps), 10)
        for number, body in steps:
            title = re.search(r'</span>([^<]+)<small>', body)[1]
            self.assertIn(f'## {number}. {html.unescape(title)}', text)
            self.assertIn('class="check7"', body)
            self.assertIn('<summary>', body)
        for target in re.findall(r'data-go="([^"]+)"', lesson):
            self.assertEqual(lesson.count(f'id="r7-{target}"'), 1, target)
        for cmd in re.findall(r'<pre><code>(.*?)</code></pre>', lesson, re.S):
            self.assertIn(html.unescape(cmd), text)

    def test_worked_example(self):
        lesson = build.render("07").split('<details id="answer">', 1)[1]
        guide = (build.LABS / "07-research/virtualbox/README.md").read_text(encoding="utf-8")
        titles = re.findall(r'<details class="sample7" data-worked-step="(\d+)"><summary>(.*?)</summary>', lesson)
        self.assertEqual([int(n) for n, _ in titles], list(range(1, 11)))
        for _, title in titles:
            self.assertIn(f"<summary>{title}</summary>", guide)
        # Одна проверка на каждый номер в разборе, даже если итоговые счётчики совпадают.
        _, cases = lab.evaluate(self.train)
        for verdict in ("TP", "FP", "FN", "TN"):
            ids = ", ".join(r["episode"] for r in cases if r["verdict"] == verdict)
            self.assertIn(f"<td>{ids}</td>", lesson)
            self.assertIn(f"|{ids}|", guide)
        for i, (k, w) in enumerate([(5, 300), (4, 300), (6, 300), (5, 301)], 1):
            m, _ = lab.evaluate(self.train, window=w, threshold=k)
            cells = " / ".join(str(m[key]) for key in ("TP", "FP", "FN", "TN"))
            metrics = [f"{float(m[key]):.1%}".replace(".", ",").replace("%", " %")
                       for key in ("precision", "recall")]
            row = [f"№{i}", f"{k} за {w} с", str(m["alerts"]), cells, *metrics, str(m["cost"])]
            self.assertIn("|" + "|".join(row) + "|", guide)
            self.assertIn(f'<th scope="row">{row[0]}</th>' +
                          "".join(f"<td>{item}</td>" for item in row[1:]), lesson)

    def test_shift_supervisor_decision(self):
        baseline, rows = lab.evaluate(self.train)
        changed, lower = lab.evaluate(self.train, threshold=4)
        alerts = lambda cases: {r["episode"] for r in cases if r["alert"]}
        self.assertEqual((baseline["alerts"], changed["alerts"]), (15, 17))
        self.assertEqual(alerts(lower) - alerts(rows), {"E15", "E25"})
        self.assertEqual((baseline["FN"], changed["FN"]), (2, 2))
        self.assertEqual((baseline["FP"], changed["FP"]), (5, 7))
        self.assertEqual(alerts(lab.evaluate(self.train, window=301)[1]), alerts(lower))
        self.assertEqual(lab.evaluate(self.train, rule="burst")[0]["cost"], 43)

    @unittest.skipUnless(shutil.which("node"), "Для дополнительной сверки браузерных вычислений нужен Node")
    def test_browser_python_parity(self):
        # Запускаем именно встроенный расчёт. Разметка HTML и браузер здесь не нужны.
        script = build.research_script() + """
        const {prepare, base, evaluate, ids, rules} = Research;
        const train=prepare(researchData.train);
        function values(c, data=train) {
          const m=evaluate(data,c);
          return [m.TP,m.FP,m.FN,m.TN,m.cost,...m.rows.map(r=>r.verdict)];
        }
        const grid=[];
        for (const rule of ['ioc','burst','either','both'])
          for (const w of researchData.widths)
            for (let k=1;k<=8;k++) grid.push(values({...base,rule,w,k}));
        for(const id of ids) grid.push(values({...base,omit:[id]}));
        grid.push(values(base,prepare(researchData.transfer)));
        console.log(JSON.stringify(grid));
        """
        actual = json.loads(subprocess.run(["node", "-"], input=script.encode(),
                                            stdout=subprocess.PIPE, check=True, timeout=30).stdout)
        def values(pair):
            m, cases = pair
            return [m[k] for k in ("TP", "FP", "FN", "TN", "cost")] + [r["verdict"] for r in cases]
        expected = [values(lab.evaluate(self.train, rule, w, k))
                    for rule in lab.RULES for w in lab.WIDTHS for k in range(1, 9)]
        expected.extend(values(lab.evaluate(self.train, omit=[f"I{i:02}"])) for i in range(1, 11))
        expected.append(values(lab.evaluate(self.transfer)))
        self.assertEqual(expected, actual)
