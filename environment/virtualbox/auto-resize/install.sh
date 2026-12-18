#!/usr/bin/env bash
# Install only for the current Xubuntu user. Run from their Xfce terminal.
set -euo pipefail

fail() { printf '%s\n' "$*" >&2; exit 1; }
[[ $EUID != 0 ]] || fail 'Запустите без sudo в терминале Xubuntu.'
[[ ${XDG_SESSION_TYPE:-} == x11 && -n ${DISPLAY:-} && -n ${XDG_RUNTIME_DIR:-} ]] ||
    fail 'Для этого способа нужен графический сеанс X11.'
[[ :${XDG_CURRENT_DESKTOP:-}: == *:XFCE:* ]] || fail 'Запустите в сеансе Xfce.'
[[ $HOME =~ ^/[a-zA-Z0-9._/-]+$ ]] || fail 'Укажите путь к скрипту в настройках автозапуска Xfce вручную.'
for tool in bash xrandr udevadm stdbuf flock awk install cmp mktemp gio; do
    command -v "$tool" >/dev/null || fail "Отсутствует программа $tool"
done
LC_ALL=C xrandr --query | awk '
    $2 == "connected" { count++; output=$1 }
    END { exit !(count==1 && output=="Virtual-1") }
' || fail 'Проверка рассчитана на один подключённый выход Virtual-1.'

source_dir=$(cd -- "$(dirname -- "$0")" && pwd)
source_file="$source_dir/cti-vbox-resize.sh"
bash -n "$source_file"
script="$HOME/.local/bin/cti-vbox-resize"
entry="${XDG_CONFIG_HOME:-$HOME/.config}/autostart/cti-vbox-resize.desktop"
tmp=$(mktemp "$XDG_RUNTIME_DIR/cti-entry.XXXXXXXX")
trap 'unlink "$tmp"' EXIT
cat > "$tmp" <<EOF
[Desktop Entry]
Type=Application
Name=VirtualBox Auto Resize
Comment=Fit the Xubuntu desktop to the VirtualBox window
Exec=$script
Icon=video-display
Terminal=false
OnlyShowIn=XFCE;
EOF

check_destination() {
    [[ ! -e $2 && ! -L $2 ]] && return 0
    [[ -f $2 && ! -L $2 ]] && cmp -s -- "$1" "$2" && return 0
    fail "Уже существует другой файл $2. Сравните его с версией курса."
}
check_destination "$source_file" "$script"
check_destination "$tmp" "$entry"
if [[ ! -f $script ]]; then install -Dm755 "$source_file" "$script"; fi
[[ -x $script ]] || fail "Нет права запуска $script"
if [[ ! -f $entry ]]; then install -Dm644 "$tmp" "$entry"; fi
gio launch "$entry"
printf '%s\n' 'Автозапуск настроен. Измените размер окна VirtualBox и проверьте xrandr --current.'
