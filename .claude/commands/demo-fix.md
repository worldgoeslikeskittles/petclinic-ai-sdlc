---
description: Исправление по замечанию QA — сначала падающий тест, потом фикс, PR
argument-hint: <id карточки Kaiten>
---
Карточка: **$ARGUMENTS** (ID). Роль: разработчик. Следуй CLAUDE.md.

1. `python tools/kaiten.py card get ID`, возьми **последний** комментарий `[🧪 QA]` — это баг-репорт.
2. `git switch main; git pull; git switch -c fix/K-ID-<slug>`.
3. Сначала **падающий тест**, воспроизводящий баг (юнит/контроллер; при необходимости и e2e).
   `.\mvnw.cmd test` — убедись, что он красный по нужной причине. Коммит `K-ID Add failing test for <баг>`.
4. Минимальный фикс, `.\mvnw.cmd spring-javaformat:apply`, `.\mvnw.cmd test` — зелёный. Коммит `K-ID Fix <баг>`.
5. Push, `python tools/github.py pr create --card K-ID --title "Fix: <баг>" --body @<file>`
   (что было, причина, тест, фикс).
6. `link ID <url PR> "Fix PR #N"`, комментарий `[🤖 ИИ-агент]` (причина, тест, PR), `card move ID "Код-ревью"`.

Итог в терминале: 2 строки.
