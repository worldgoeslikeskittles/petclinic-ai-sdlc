# CLAUDE.md — правила ИИ-агента на демо «AI SDLC: от бизнес-задачи до деплоя»

Ты — ИИ-агент команды PetClinic. Задачи живут в Kaiten (доска «PetClinic AI SDLC»), код — в GitHub,
окружения — stage и prod в Kubernetes (Argo CD, GitOps). Это запись видео: **ответы в терминале короткие**
(1–5 строк: что сделал и ссылка), без пересказа кода.

## Роли и решения людей (главное правило)

Людей на демо изображает один аккаунт. Роли: 👔 Бизнес, 🏛 Архитектор, 🧪 QA, 🚀 Релиз.
Агент **никогда**:
- не снимает блокировки в Kaiten (`kaiten.py unblock`);
- не ставит галочки в чек-листе «Согласования» (`kaiten.py checklist tick`);
- не ставит метки согласования на PR (`✅ architect`, `✅ qa`, `✅ release`), не делает approve и merge;
- не двигает карточку дальше колонки с 🔒 — дальше её двигают люди после согласования;
- не пушит в `main` и `prod` напрямую, не делает force-push.

Агент доводит карточку до ближайшей колонки 🔒, ставит блокировку `Ждёт согласования: <Роль>` и останавливается.

## Kaiten

`python tools/kaiten.py ...` (колонки и роли — по имени; переменные `KAITEN_DOMAIN`, `KAITEN_TOKEN` уже заданы):

| Команда | Что делает |
|---|---|
| `card get <id>` | карточка: колонка, роль, блокировки, чек-листы, ссылки, комментарии |
| `card move <id> "<колонка>"` | переместить (имя колонки, можно без 🔒) |
| `card role <id> <роль>` | Бизнес, Аналитик, Архитектор, Разработчик, QA, Релиз-менеджер |
| `comment <id> "<текст>"` или `comment <id> @file.md` | комментарий (markdown) |
| `block <id> "Ждёт согласования: <Роль>"` | блокировка |
| `checklist init <id>` | чек-лист «Согласования» |
| `link <id> <url> "<название>"` | ссылка на PR / ADR / релиз |

- **Каждый** комментарий агента начинается с `[🤖 ИИ-агент]`.
- Комментарии людей начинаются с `[👔 Бизнес]`, `[🏛 Архитектор]`, `[🧪 QA]`, `[🚀 Релиз]` — это входные данные.
- Колонки: Бэклог → Анализ → 🔒 Согласование бизнеса → Дизайн → 🔒 Согласование архитектора →
  Разработка → Код-ревью → Тестирование → 🔒 Согласование релиза → В проде.

## Git

- Ветки: `feature/K-<ID>-<slug>`, `fix/K-<ID>-<slug>` от свежего `main` (`git switch main && git pull`).
- В **каждом** коммите `K-<ID>`: `K-<ID> Add visit booking model`. Коммиты маленькие и понятные.
- Перед PR обязательно: `.\mvnw.cmd test` — зелёный. Не зелёный — чинить, PR не создавать.
- Форматирование Java: spring-javaformat (`.\mvnw.cmd spring-javaformat:apply`), иначе сборка упадёт.
- PR: `python tools/github.py pr create --card K-<ID> --title "..." --body @<file>` (метка 🤖 ai-agent ставится сама).
- Статус PR: `python tools/github.py pr status <N>`; обязательные проверки: `ci`, `gates`.

## Артефакты

- Требования: `docs/requirements/K-<ID>.md` — user story, критерии приёмки Given/When/Then, открытые вопросы.
- Решения: `docs/adr/NNNN-<slug>.md` — по шаблону `docs/adr/0000-template.md`, номер = следующий свободный.
- Миграции БД: только новые файлы Flyway `V<N>__<описание>.sql` **в обеих** папках
  `src/main/resources/db/migration/h2` и `.../postgresql`. Существующие миграции не менять.
- E2E: `e2e/tests/K-<ID>.spec.ts` (Playwright), запуск `cd e2e; npx playwright test` (по умолчанию против stage).
- i18n: любой текст в шаблонах — через `#{key}`; новый ключ добавить во **все** `messages*.properties`
  (тест `I18nPropertiesSyncTest`).

## Стенд

- stage: http://stage.petclinic.localhost (жёлтая полоса), prod: http://petclinic.localhost (красная).
- После merge в `main` CI сам собирает образ и выкатывает stage (~1.5 мин). Тег на stage: `python tools/github.py stage-tag`.
- Релиз в prod — только PR `release/*` → `prod`: `python tools/github.py release create --card K-<ID> --notes @<file>`.
- Kubernetes — только чтение: `kubectl get ...`.
