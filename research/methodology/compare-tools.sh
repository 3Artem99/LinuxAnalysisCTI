#!/usr/bin/env bash
# Из корня проекта. Только для формата двух фиксированных файлов SSH32.
set -euo pipefail
export LC_ALL=C
f=datasets/synthetic/ssh-32-episodes/events.log
s=datasets/indicators/blocklist-de/ioc.csv
printf 'Failed, grep    %s\n' "$(grep -Fc 'Failed password for ' "$f")"
awk '$4=="Failed" {n++} END {print "Failed, awk    ", n+0}' "$f"

# В этом конкретном CSV первое поле — IPv4 в двойных кавычках.
# Ограничиваем образец соседними словами, чтобы IP не совпадал по префиксу.
patterns() {
    awk -F, 'NR>1 {gsub(/"/,"",$1);print " from " $1 " port "}' "$s"
}
printf 'IP rows, grep   %s\n' "$(grep -Fc -f <(patterns) "$f")"
awk -F, 'NR==FNR {if(NR>1){gsub(/"/,"",$1);ip[$1]=1};next}
         {split($0,a," "); if (a[9] in ip) ++n}
         END {print "IP rows, awk   ",n+0}' "$s" "$f"
