# Промпт для запуска сборки в Claude Code

Скопируй этот промпт целиком в Claude Code после создания файловой структуры.

---

## ПРОМПТ ДЛЯ CLAUDE CODE

Ты работаешь над проектом **Smart Restaurant** — AI-Powered Restaurant Management System.

Прочитай в следующем порядке:
1. `CLAUDE.md` — обзор проекта, стек, правила
2. `docs/TECHNICAL_SPEC.md` — полная спецификация всех модулей
3. `docs/PROJECT_IDEA.md` — бизнес-контекст
4. `TEAM_TASKS.md` — разбивка задач

Затем реализуй проект, используя субагентов:

**Шаг 1 — Database:** Вызови `@database-architect` для создания всех Django моделей и миграций согласно DATA DECOMPOSITION в спецификации.

**Шаг 2 — Backend Core:** Вызови `@backend-engineer` для реализации User Module, Menu API и Billing API (задачи Участника 1).

**Шаг 3 — Backend Real-time:** Вызови `@backend-engineer` для реализации Orders API, WebSocket consumers и Ollama интеграции (задачи Участника 2).

**Шаг 4 — Frontend:** Вызови `@frontend-developer` для реализации всех 8 экранов React (задачи Участника 3).

**Шаг 5 — QA:** Вызови `@qa-reviewer` для проверки каждого реализованного модуля.

**Правила:**
- БЕЗ TypeScript
- БЕЗ standalone Python скриптов вне Django
- Все эндпоинты из TECHNICAL_SPEC.md должны быть реализованы
- Цена фиксируется в price_at_order при создании заказа
- Ollama fallback обязателен
- Не спрашивай уточнений — все ответы есть в документации

---

## Команды для старта
```bash
# После клонирования репозитория:
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
make up
make migrate
make superuser
```
