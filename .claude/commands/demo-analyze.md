---
description: Анализ бизнес-задачи из Kaiten → требования, вопросы бизнесу, 🔒 Согласование бизнеса
argument-hint: <id карточки Kaiten>
---
Карточка Kaiten: **$ARGUMENTS** (дальше ID). Роль: аналитик. Следуй CLAUDE.md.

1. `python tools/kaiten.py card get ID` — прочитай задачу и комментарии.
2. `python tools/kaiten.py card move ID "Анализ"` и `python tools/kaiten.py card role ID Аналитик`.
3. Изучи код, которого касается задача (модель, контроллеры, шаблоны, схема БД) — коротко, без пересказа.
4. Ветка: `git switch main; git pull; git switch -c feature/K-ID-<короткий-slug-латиницей>`.
5. Создай `docs/requirements/K-ID.md` (см. docs/requirements/README.md):
   контекст, user story, критерии приёмки Given/When/Then (AC-1…), вне рамок, **открытые вопросы** к бизнесу
   (3–5 по делу: правила, пограничные случаи, что делать с существующими данными).
6. Коммит `K-ID Add requirements draft`, `git push -u origin HEAD`.
7. Комментарий в карточку (файлом): начинается с `[🤖 ИИ-агент]`, кратко суть + нумерованные вопросы к бизнесу
   + ссылка на файл требований в ветке (`https://github.com/<repo>/blob/<branch>/docs/requirements/K-ID.md`).
8. `python tools/kaiten.py checklist init ID`.
9. `python tools/kaiten.py card move ID "Согласование бизнеса"` и
   `python tools/kaiten.py block ID "Ждёт согласования: Бизнес"`.

Итог в терминале: 2–3 строки (ветка, файл, «ждём ответов бизнеса»). Дальше не идёшь.
