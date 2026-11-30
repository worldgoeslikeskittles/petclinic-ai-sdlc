---
description: Финал — проверить prod, итоговый комментарий, колонка «В проде»
argument-hint: <id карточки Kaiten>
---
Карточка: **$ARGUMENTS** (ID). Следуй CLAUDE.md.

1. `python tools/kaiten.py card get ID` — ссылки на PR, ADR, релиз.
2. Проверь prod: `kubectl get application petclinic-prod -n argocd` (Synced/Healthy),
   версия в футере / `http://petclinic.localhost/actuator/info` совпадает с релизом.
   Если релизный PR не смёржен или prod не обновился — остановись и скажи об этом.
3. Комментарий `[🤖 ИИ-агент]`: итог — версия и образ в prod, ссылки (требования, ADR, PR, релиз),
   что с существующими визитами, сколько тестов (юнит + e2e).
4. `python tools/kaiten.py card move ID "В проде"`.

Итог в терминале: 1–2 строки.
