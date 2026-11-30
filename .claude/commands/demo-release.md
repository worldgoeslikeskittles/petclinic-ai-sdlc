---
description: Release notes и PR release/* → prod (меняет только тег образа prod на тег со stage)
argument-hint: <id карточки Kaiten>
---
Карточка: **$ARGUMENTS** (ID). Роль: релиз-инженер. Следуй CLAUDE.md.

1. `python tools/kaiten.py card get ID`; `python tools/github.py stage-tag` — этот образ сейчас на stage.
2. Собери release notes в файл (временная папка): версия и образ, что нового (из карточки и требований),
   ссылки на ADR и PR, миграция БД и что станет с существующими данными, как откатить, результаты QA.
   Коммиты: `git log --oneline <тег prod>..origin/main` (тег prod: `deploy/overlays/prod/kustomization.yaml` в ветке prod).
3. `python tools/github.py release create --card K-ID --notes @<file>` — создаёт ветку `release/*` от `prod`,
   меняет только `newTag` в `deploy/overlays/prod`, открывает PR в `prod`.
4. `link ID <url PR> "Release PR #N"`, комментарий `[🤖 ИИ-агент]` (кратко notes + ссылка),
   `card move ID "Согласование релиза"`, `block ID "Ждёт согласования: QA и Релиз"`.

Merge — после меток `✅ qa` и `✅ release` (люди). Итог в терминале: 2 строки.
