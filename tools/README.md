# Инструменты анализа

Все команды выполняются из корня курса. В Xubuntu используйте `python3`. Если в Windows интерпретатор называется `python`, замените первое слово команды.

| Задача | Команда |
|---|---|
| Посчитать решения на SSH32 без эталона | `python3 experiment.py detect` |
| Сопоставить результаты с разметкой | `python3 experiment.py score` |
| Воспроизвести результаты без изменения CSV | `python3 experiment.py check` |
| Проверить таблицы №7★, включая SSH16 | `python3 -m tools.analysis.practicum --check` |
| Изменить порог и окно, показать решения | `python3 -m tools.analysis.practicum --threshold 4 --window 300` |
| Сравнить grep, awk и Python | [Протокол измерения](../research/methodology/tools.md) |
| Проверить два локальных снимка SSH | `python3 research/sources/snapshot.py ~/Workspace/downloads/ssh-fa698388` |
| Посчитать сообщения и сводки повторений | `python3 -m tools.analysis.loghub SSH` |
| Посчитать диагностические записи Apache | `python3 -m tools.analysis.loghub Apache` |
| Сопоставить статусы HTTP с метками AIT | `python3 ait_http.py` |
| Сравнить отметки времени трёх журналов AIT | `python3 -m tools.analysis.ait_activity` |
| Проверить гипотезу по меткам | `python3 -m tools.analysis.ait_activity --labels` |

Для Loghub и AIT путь к своему архиву передаётся дополнительным аргументом. Без него читается копия из [datasets/public](../datasets/public/). Утилиты открывают файлы внутри архивов только для чтения.

- [Разбор](parsing/ssh_events.py) выделяет поля и группирует события по узлу, адресу и пользователю.
- [Обогащение](enrichment/indicators.py) загружает нормализованные IP из сохранённого списка. Внешних запросов нет.
- [Анализ](analysis/) сопоставляет решения с эталоном и обрабатывает открытые наборы.
- [Тесты](../tests/) проверяют логику, границы интервалов и сохранность учебных данных.

Два коротких файла запуска в корне сохраняют команды первого выпуска. Равнозначные команды модулей — `python3 -m tools.analysis.experiment check` и `python3 -m tools.analysis.ait_http`.
