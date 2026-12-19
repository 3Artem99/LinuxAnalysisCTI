# Исследование

**Как меняется очередь проверок, если к частотному правилу добавить сведения об IP-адресах?**

В эксперименте SSH32 каждое решение можно проследить до строк журнала. Эпизоды E01–E08 служат для проверки логики. В сравнении участвуют E09–E32.

| Этап | Что открыть |
|---|---|
| Постановка задачи | [Методика](methodology/README.md) |
| Открытые источники | [Четыре источника, время получения и ограничения выборки SSH32](sources/README.md) |
| Исходные данные | [События SSH](../datasets/synthetic/ssh-32-episodes/events.log) и [выборка IP](../datasets/indicators/blocklist-de/README.md) |
| Решения до разметки | [Эпизоды](results/ssh32/episodes.csv) |
| Сверка | [Вердикты](results/ssh32/verdicts.csv) и [метрики правил](results/ssh32/metrics.csv) |
| Влияние времени | [Сравнение окон](results/ssh32/windows.csv) |
| Интерпретация | [Результаты](results/README.md) и [графики](figures/README.md) |

## Дополнительные опыты · 07★

| Вопрос | Материалы |
|---|---|
| Что даёт второй список SSH? | [Два снимка FireHOL и воспроизведение](sources/README.md#archive) |
| Как различаются средства анализа? | [Два подсчёта и обзор средств](methodology/tools.md) |
| Что изменится при другом пороге или потере IP? | [224 варианта и 10 исключений](results/practicum/README.md) |
| Сохранятся ли свойства правила? | [Отложенные учебные эпизоды SSH16](../datasets/synthetic/ssh-transfer16/README.md) |
| Как действовать дальше? | [Рекомендации](recommendations/README.md) · [Интерактивный практикум](../labs/07-research/README.md) |

## Как повторить расчёты

Выполните из корня проекта в Xubuntu

~~~bash
python3 experiment.py check
python3 -m tools.analysis.practicum --check
python3 ait_http.py
~~~

Первые две команды сверяют таблицы SSH и исходные данные. Третья команда проводит отдельную проверку по строкам журнала доступа AIT. Единица наблюдения в этом случае — один HTTP-запрос.

[К лабораторной 03](../labs/03-threat-intelligence/virtualbox/README.md) · [К лабораторной 04](../labs/04-web-server/virtualbox/README.md) · [Главная](../README.md)
