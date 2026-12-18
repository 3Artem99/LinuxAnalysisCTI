"""Сборка локального практикума VirtualBox. Нужна только стандартная библиотека."""
import argparse
import base64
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
    if steps != list("12345678") or 'id="answer"' not in fragment:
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


def build():
    """Включить в один документ только локальные тексты, стили, иллюстрации и код."""
    def read(name):
        return (HERE / name).read_text(encoding="utf-8")

    parts = []
    for number in NUMBERS:
        template = read(f"lessons/{number}.html")
        validate(template, number)
        folder = image_dir(number)
        content = IMAGE.sub(lambda m: 'src="' + data_uri(svg(folder / m[1])) + '"', template)
        parts.append(f'<template id="lesson-{number}">\n{content}</template>')
    page = read("portal.html")
    for slot, value in {
        "ICON": data_uri(svg(HERE / "course.svg")),
        "STYLE": read("portal.css"),
        "ART": read("illustration.svg"),
        "LESSONS": "\n".join(parts),
        "SCRIPT": read("portal.js"),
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
    args = cli.parse_args()
    try:
        if args.import_guides:
            import_guides(args.import_guides)
        write(args.output, build())
    except (OSError, ValueError, IndexError) as error:
        cli.exit(1, f"Ошибка сборки. {error}\n")
    print(f"Готово. Шесть лабораторных работ в {args.output}")
