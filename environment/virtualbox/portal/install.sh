#!/usr/bin/env bash
# Выполняется от имени студента в открытом сеансе Xfce.
set -euo pipefail

if (( EUID == 0 )); then
    echo "Запустите установку из терминала Xubuntu без sudo." >&2
    exit 1
fi

here=$(cd -- "$(dirname -- "$0")" && pwd -P)
desktop=$(xdg-user-dir DESKTOP)
launcher="$desktop/LinuxAnalysisCTI-Course.desktop"
page="$HOME/Workspace/LinuxAnalysisCTI.html"
marker='X-LinuxAnalysisCTI-Launcher=true'

if [[ ! -d "$desktop" || "$desktop" == "$HOME" ]]; then
    echo "Проверьте папку рабочего стола в настройках Xfce." >&2
    exit 1
fi
if [[ -L "$launcher" || ( -e "$launcher" && ! -f "$launcher" ) ]] ||
   { [[ -f "$launcher" ]] && ! grep -Fxq "$marker" "$launcher"; }; then
    echo "Уже существует другой файл $launcher. Установка остановлена." >&2
    exit 1
fi

python3 -B "$here/build.py" --output "$page"
uri=$(python3 -c 'import pathlib, sys; print(pathlib.Path(sys.argv[1]).as_uri())' "$page")
tmp=$(mktemp "$desktop/.cti-XXXXXXXX.desktop")
trap 'rm -f -- "$tmp"' EXIT
cat > "$tmp" <<EOF
[Desktop Entry]
Type=Application
Name=Начать курс
Comment=LinuxAnalysisCTI · Шесть лабораторных работ по анализу журналов Linux
Icon=$here/course.svg
Exec=gio open "$uri"
Terminal=false
StartupNotify=false
$marker
EOF
desktop-file-validate "$tmp"
if ! cmp -s -- "$tmp" "$launcher"; then
    mv -T -- "$tmp" "$launcher"
fi
chmod 755 "$launcher"
# Xfce проверяет контрольную сумму доверенного ярлыка при открытии.
checksum=$(sha256sum "$launcher" | cut -d' ' -f1)
gio set -t string "$launcher" metadata::xfce-exe-checksum "$checksum"
gio info -a metadata::xfce-exe-checksum "$launcher" | grep -F "$checksum" >/dev/null
echo "На рабочем столе готов ярлык «Начать курс»."
