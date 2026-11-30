---
description: E2E-проверка на stage по критериям приёмки (Playwright) → отчёт в Kaiten
argument-hint: <id карточки Kaiten>
---
Карточка: **$ARGUMENTS** (ID). Роль: QA-автоматизатор. Следуй CLAUDE.md.

1. `python tools/kaiten.py card get ID`, прочитай `docs/requirements/K-ID.md` (критерии AC-…).
2. `card move ID "Тестирование"`, `card role ID QA`.
3. Убедись, что на stage нужная версия: `python tools/github.py stage-tag` и футер на
   http://stage.petclinic.localhost (если деплой ещё идёт — подожди).
4. Ветка `feature/K-ID-*` (или новая `feature/K-ID-e2e` от main). Напиши `e2e/tests/K-ID.spec.ts`:
   один `test` на каждый критерий приёмки, имя теста начинается с `AC-N`. Уникальные данные (время/питомец)
   генерируй в тесте, чтобы повторный прогон не ломался.
5. `cd e2e; npx playwright test tests/K-ID.spec.ts` — против stage.
6. Комментарий `[🤖 ИИ-агент]` с кратким отчётом: таблица AC → ✅/❌, для ❌ — что ожидалось и что получили.
7. Коммит тестов `K-ID Add e2e tests for acceptance criteria`, push (PR — если ветка новая).

Решение о sign-off — за QA (человеком). Итог в терминале: «N/M зелёных» + ссылка, 1–2 строки.
