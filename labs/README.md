# Лабораторные работы в Xubuntu

[Главная](../README.md) · [Подготовка Xubuntu](../environment/virtualbox/README.md) · [Как открыть портал](../environment/virtualbox/portal/README.md)

В каждой из шести основных работ восемь шагов. Скопируйте бланк в свою рабочую папку и сохраните рядом короткий вывод. В портале вы можете отметить работу выполненной и продолжить с последнего шага.

| № | Методичка | Бланк | После выполнения |
|:--|:--|:--|:--|
| 01 | [Основы Linux и системный журнал](01-linux-logging/virtualbox/README.md) | [observation.csv](01-linux-logging/data/observation.csv) | [Разбор](01-linux-logging/virtualbox/README.md#answer) |
| 02 | [Входы по SSH](02-authentication/virtualbox/README.md) | [series.csv](02-authentication/data/series.csv) | [Разбор](02-authentication/virtualbox/README.md#answer) |
| 03 | [OSINT и индикаторы угроз](03-threat-intelligence/virtualbox/README.md) | [decisions.csv](03-threat-intelligence/data/decisions.csv) | [Разбор](03-threat-intelligence/virtualbox/README.md#answer) |
| 04 | [Журналы Apache](04-web-server/virtualbox/README.md) | [http.csv](04-web-server/data/http.csv) | [Разбор](04-web-server/virtualbox/README.md#answer) |
| 05 | [Смена пользователя](05-system-activity/virtualbox/README.md) | [audit.csv](05-system-activity/data/audit.csv) | [Разбор](05-system-activity/virtualbox/README.md#answer) |
| 06 | [Расследование инцидента](06-investigation/virtualbox/README.md) | [timeline.csv](06-investigation/data/timeline.csv) | [Разбор](06-investigation/virtualbox/README.md#answer) |

## Как распределить время в Xubuntu

| Работа | Примерный план | Где можно прерваться |
|---|---|---|
| 01 | 70 + 65 минут | После шага 4 сохраните метку сообщения |
| 02 | 75 + 75 минут | После шага 4 запишите группы и номера строк |
| 03 | 65 + 65 + 65 минут | После шагов 2 и 5 сохраните результаты сравнения источников и решения до разметки |
| 04 | 75 + 75 минут | После шага 3 запишите результаты опыта и версию архива |
| 05 | 85 + 75 минут | После шага 3 запишите пути и номера строк |
| 06 | 80 + 75 + 105 минут | После шагов 3 и 5 сохраните копию блокнота JSON |

Это ориентиры для первого прохождения. Время внешних загрузок зависит от сети. В работах 02 и 04 можно получить разные архивы Loghub на сайте авторов либо воспользоваться копией в Xubuntu. В работе 03 есть [обзор источников и учебные примеры CSV и JSON](../research/sources/README.md). Ключи API не требуются. Копии студента храните отдельно от данных курса.

## Финал семестрового мини-курса

В [расследовании №6](06-investigation/virtualbox/README.md) вы получаете обращение дежурного, сопоставляете записи Apache, auth.log и Audit, а затем проверяете свою версию по меткам. В портале можно переставлять события, сопоставлять пары, заполнять блокнот и скачивать результаты. При работе с текстовой методичкой используйте Calc и Mousepad. Сдайте `timeline.csv` и `conclusion.txt`.

## 07★ · По желанию

[Исследовательский практикум](07-research/README.md) занимает десять шагов. Планируйте 75 + 75 + 85 минут и ещё 35 минут на выводы и сверку. Это предварительная оценка. После шагов 3, 5 и 8 сохраняйте блокнот JSON. Отметка за практикум учитывается отдельно.

## Где лежат материалы

- В папке каждой работы находятся её бланк, задание, разбор и иллюстрации.
- Для всех работ используется общий [каталог данных](../datasets/README.md). Сохраняйте свои результаты в папке соответствующей работы внутри `~/Workspace/reports/`.
- Если в задании требуется описать метод и ограничения, используйте [шаблон отчёта](../templates/report-template.md).

[Исследование](../research/README.md) · [Скрипты](../tools/README.md)
