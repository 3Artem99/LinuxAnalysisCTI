#!/bin/bash
# Follow the single VirtualBox display in the Xubuntu X11 session.
[[ $XDG_SESSION_TYPE == x11 && -n $DISPLAY && -n $XDG_RUNTIME_DIR ]] || exit 0
exec 9>"$XDG_RUNTIME_DIR/cti-vbox-resize.lock"
flock -n 9 || exit 0

fit() {
    local state
    state=$(LC_ALL=C xrandr --query) || exit 0
    if awk '
        $2 == "connected" { count++; output=$1 }
        /^[ ]+[0-9]+x[0-9]+/ && /\+/ { target=$1 }
        /^[ ]+[0-9]+x[0-9]+/ && /\*/ { current=$1 }
        END { exit !(count==1 && output=="Virtual-1" && target && target!=current) }
    ' <<< "$state"; then
        xrandr --output Virtual-1 --preferred
    fi
}

# Apply once on login, then wait for a burst of monitor events to finish.
fit
exec 8< <(exec 9>&-; exec stdbuf -oL udevadm monitor --kernel --subsystem-match=drm)
monitor=$!
trap 'kill "$monitor" 2>/dev/null || true' EXIT
while IFS= read -r event <&8; do
    [[ $event == *" change "* ]] || continue
    while IFS= read -rt 0.18 <&8; do :; done
    fit
done
