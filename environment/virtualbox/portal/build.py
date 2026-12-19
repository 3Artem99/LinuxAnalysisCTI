"""Сборка локального практикума VirtualBox. Нужна только стандартная библиотека."""
import argparse
import base64
import json
import os
import re
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
LABS = HERE.parents[2] / "labs"
LESSONS = HERE / "lessons"
NUMBERS = tuple(f"{i:02}" for i in range(1, 7))
MARKER = "<!doctype html>\n<!-- LinuxAnalysisCTI / VirtualBox / offline -->"
EMBEDDED = re.compile(r'src="data:image/svg\+xml;base64,([A-Za-z0-9+/=]+)"')
IMAGE = re.compile(r'src="images/([a-z0-9-]+\.svg)"')


def image_dir(number):
    lab, = LABS.glob(number + "-*")
    return lab / "images"


def svg(path):
    return path.read_bytes().replace(b"\r\n", b"\n").strip()


def data_uri(raw):
    return "data:image/svg+xml;base64," + base64.b64encode(raw).decode("ascii")


def validate(fragment, number):
    steps = re.findall(r'<section id="step(\d+)">', fragment)
    if steps != [str(i) for i in range(1, 11 if number == "07" else 9)] or 'id="answer"' not in fragment:
        raise ValueError(f"{number}. Проверьте разделы и разбор.")
    if not IMAGE.search(fragment) or 'src="data:' in fragment:
        raise ValueError(f"{number}. Проверьте привязку иллюстраций.")
    if re.search(r"<(?:script|iframe|template)\b|\son\w+\s*=|javascript:", fragment, re.I):
        raise ValueError(f"{number}. Допустим только статический материал.")


def import_guides(directory):
    """Зафиксировать вёрстку утверждённых методичек без копий снимков и скриптов."""
    fragments = {}
    for number in NUMBERS:
        src = directory / f"LinuxAnalysisCTI-Lab{number}.html"
        html = src.read_text(encoding="utf-8-sig")
        styles = html.split("<style>", 1)[1].split("</style>", 1)[0].strip()
        styles = styles.replace(practice_styles(), "/* PRACTICE */")
        if number == "06":
            styles = styles.replace(investigation_styles(), "/* INVESTIGATION */")
        page = html.split("<body>", 1)[1].split("<script>", 1)[0].strip()
        if f"Лабораторная работа {number}" not in page:
            raise ValueError(f"Несовпадение номера в {src.name}")
        names = {svg(p): p.name for p in image_dir(number).glob("*.svg")}

        def ref(m):
            raw = base64.b64decode(m[1], validate=True).replace(b"\r\n", b"\n").strip()
            if raw not in names:
                raise ValueError(f"Снимок в {src.name} отличается от файлов в images.")
            return 'src="images/' + names[raw] + '"'

        page = EMBEDDED.sub(ref, page)
        fragment = "<style>\n" + styles + "\n</style>\n" + page + "\n"
        validate(fragment, number)
        fragments[number] = fragment
    LESSONS.mkdir(exist_ok=True)
    for number, content in fragments.items():
        (LESSONS / f"{number}.html").write_bytes(content.encode("utf-8"))


def practice_styles():
    return (HERE / "practice.css").read_text(encoding="utf-8").strip()


def investigation_styles():
    return (HERE / "investigation.css").read_text(encoding="utf-8").strip()


def render(number):
    """Подставить стили упражнений и изображения в отдельную работу."""
    template = (LESSONS / f"{number}.html").read_text(encoding="utf-8")
    validate(template, number)
    if number == "07":
        template = template.replace("/* RESEARCH */", (HERE / "research.css").read_text(encoding="utf-8"))
    folder = image_dir(number)
    template = template.replace("/* PRACTICE */", practice_styles())
    if number == "06":
        template = template.replace("/* INVESTIGATION */", investigation_styles())
    return IMAGE.sub(lambda m: 'src="' + data_uri(svg(folder / m[1])) + '"', template)


def research_script():
    # При прямом запуске build.py Python видит только каталог портала.
    import sys
    sys.path.insert(0, str(LABS.parent))
    try:
        from tools.analysis.practicum import check_inputs, data
        check_inputs()
        payload = json.dumps(data(), ensure_ascii=False).replace("<", "\\u003c")
    finally:
        sys.path.pop(0)
    return "const researchData = " + payload + ";\n" + (HERE / "research.js").read_text(encoding="utf-8")


def research_guide():
    """Самостоятельная версия для студента без остальных шести уроков."""
    header = ('<!doctype html>\n<!-- LinuxAnalysisCTI / VirtualBox / offline -->\n<html lang="ru">'
              '<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
              '<meta name="referrer" content="no-referrer"><title>07★ · LinuxAnalysisCTI</title></head><body>')
    viewer = (HERE / "viewer.js").read_text(encoding="utf-8")
    script = viewer + "\n" + research_script() + "\nmountResearch(document);\nmountViewer(document);"
    return (header + render("07") + '<script>' + script + '</script></body></html>').encode("utf-8")


def build():
    """Включить в один документ только локальные тексты, стили, иллюстрации и код."""
    def read(name):
        return (HERE / name).read_text(encoding="utf-8")

    parts = []
    for number in (*NUMBERS, "07"):
        content = render(number)
        parts.append(f'<template id="lesson-{number}">\n{content}</template>')
    page = read("portal.html")
    for slot, value in {
        "ICON": data_uri(svg(HERE / "course.svg")),
        "STYLE": read("portal.css"),
        "ART": read("illustration.svg"),
        "LESSONS": "\n".join(parts),
        "SCRIPT": "\n".join([read("practice.js"), read("investigation.js"), research_script(), read("viewer.js"), read("portal.js")]),
    }.items():
        marker = "<!-- " + slot + " -->"
        if page.count(marker) != 1:
            raise ValueError(f"Проверьте шаблон портала, блок {slot}")
        page = page.replace(marker, value)
    if not page.startswith(MARKER):
        raise ValueError("Неизвестный шаблон портала")
    return page.encode("utf-8")


def write(path, content):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f"Укажите обычный файл для сборки. Получен путь {path}")
    if path.exists():
        previous = path.read_bytes()
        if not previous.startswith(MARKER.encode("utf-8")):
            raise ValueError(f"По этому пути уже лежит другой файл. Выберите другое имя для сборки. {path}")
        if previous == content:
            return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(content)
    try:
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--import-guides", type=Path, help="Обновить lessons из шести HTML автора")
    cli.add_argument("--output", type=Path, default=Path.home() / "Workspace/LinuxAnalysisCTI.html")
    cli.add_argument("--research-only", action="store_true", help="Собрать только практикум 07★")
    args = cli.parse_args()
    try:
        if args.import_guides:
            import_guides(args.import_guides)
        if args.research_only and args.output == Path.home() / "Workspace/LinuxAnalysisCTI.html":
            args.output = args.output.with_name("LinuxAnalysisCTI-Lab07.html")
        write(args.output, research_guide() if args.research_only else build())
    except (OSError, ValueError, IndexError) as error:
        cli.exit(1, f"Ошибка сборки. {error}\n")
    print(f"Готово. {args.output}")
