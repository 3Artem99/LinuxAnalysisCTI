#!/usr/bin/env bash
set -eu
workspace="$HOME/Workspace"
for folder in downloads extracted analysis notebooks results reports
do
    mkdir -p "$workspace/$folder"
done
printf 'Рабочая папка: %s\n' "$workspace"
