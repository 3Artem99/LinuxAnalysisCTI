# AIT Log Data Set V2.0

Откройте [карточку AIT на Zenodo](https://zenodo.org/records/5789064) и найдите файл `russellmitchell.zip` версии `v2_0`. Авторы моделировали поведение пользователей и последовательности связанных событий на нескольких стендах. В работах 04–06 используется один узел `intranet_server`.

**Вариант с оригиналом.** При наличии места скачайте исходный ZIP объёмом около 7,1 ГБ. Сверьте его MD5 с опубликованным значением `78e9b7d169b438f03816019b52ab3ff7` для идентификации версии. Программы читают нужные файлы внутри ZIP.

```bash
python3 ait_http.py "$HOME/Workspace/downloads/russellmitchell.zip"
python3 -m tools.analysis.ait_activity "$HOME/Workspace/downloads/russellmitchell.zip"
```

**Вариант без сети.** Откройте [учебный ZIP](samples/intranet-server.zip) архиватором. Он уже входит в репозиторий. Для него путь в командах можно опустить.

```bash
python3 ait_http.py
python3 -m tools.analysis.ait_activity
```

## Где искать данные

Внутри учебного ZIP откройте `AIT-v2.0/gather/intranet_server/logs/`. В оригинале путь начинается сразу с `gather/`. Для сверки замените `gather` на `labels` и сохраните остальной путь до файла. Поле `line` в каждом объекте JSON задаёт номер исходной строки от единицы, `labels` — её метки, `rules` — основание их присвоения.

| Относительный путь | Строк | Строк с меткой |
|---|---:|---:|
| `apache2/intranet.smith.russellmitchell.com-access.log.2` | 8 530 | 7 695 |
| `apache2/intranet.smith.russellmitchell.com-error.log.2` | 36 | 36 |
| `auth.log` | 272 | 8 |
| `audit/audit.log` | 2 316 | 9 |

Восемь выбранных файлов сверены по длине и CRC-32 с каталогом исходного ZIP. Содержимое исходных строк не менялось. Записи учебной сети не предназначены для оценки репутации публичных IP. В этой работе изучаются связи локальных событий.

[Авторы, изменения и условия CC BY-NC-SA 4.0](LICENSE.md) · [Назад к данным](../../README.md)
