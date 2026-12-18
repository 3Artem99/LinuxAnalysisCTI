# Исследование

**Как меняется очередь проверок, если к частотному правилу добавить сведения об IP-адресах?**

В эксперименте SSH32 каждое решение можно проследить до строк журнала. Эпизоды E01–E08 служат для проверки логики. В сравнении участвуют E09–E32.

| Этап | Что открыть |
|---|---|
| Постановка задачи | [Методика](methodology/README.md) |
| Исходные данные | [События SSH](../datasets/synthetic/ssh-32-episodes/events.log) и [выборка IP](../datasets/indicators/blocklist-de/README.md) |
| Решения до разметки | [Эпизоды](results/ssh32/episodes.csv) |
| Сверка | [Вердикты](results/ssh32/verdicts.csv) и [метрики правил](results/ssh32/metrics.csv) |
| Влияние времени | [Сравнение окон](results/ssh32/windows.csv) |
| Интерпретация | [Результаты](results/README.md) и [графики](figures/README.md) |

## Как повторить расчёты

Выполните из корня проекта в Xubuntu

~~~bash
python3 experiment.py check
python3 ait_http.py
~~~

Первая команда сверяет результаты SSH32. Вторая команда проводит отдельную проверку по строкам журнала доступа AIT. Единица наблюдения в этом случае — один HTTP-запрос.

[К лабораторной 03](../labs/03-threat-intelligence/virtualbox/README.md) · [К лабораторной 04](../labs/04-web-server/virtualbox/README.md) · [Главная](../README.md)
