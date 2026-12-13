#!/usr/bin/env bash
set -eu
python_cmd="${PYTHON:-python3}"
cd "$(dirname "$0")/.."
"$python_cmd" -c 'import sys; sys.exit("Требуется Python 3.9+") if sys.version_info < (3, 9) else None'
(cd datasets && sha256sum --check checksums.sha256)
"$python_cmd" -m unittest discover -s tests
"$python_cmd" experiment.py check
"$python_cmd" ait_http.py
if command -v journalctl >/dev/null 2>&1
then
    journalctl --version | head -n 1
else
    printf '%s\n' 'journalctl не найден. Для первой работы доступен пример из файла.'
fi
