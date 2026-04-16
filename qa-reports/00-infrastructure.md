# QA Report: Infrastructure & DevOps Setup

**Date:** 2026-04-16
**Reviewer:** Participant 4
**Status:** PASS (with notes)

---

## 1. Docker Compose

| Check | Status | Notes |
|-------|--------|-------|
| postgres service | OK | postgres:18 via custom Dockerfile (compose/production/postgres/) |
| redis service | OK | redis:7.2, volume for persistence |
| ollama service | OK | ollama/ollama:latest, volume for models, port 11434 |
| django (backend) service | OK | ASGI via daphne, port 8000 |
| frontend service | OK | node:20-alpine, port 3000, hot-reload enabled |
| celeryworker | OK | Inherited from django service |
| celerybeat | OK | Inherited from django service |
| flower | OK | Port 5555 |
| mailpit | OK | Port 8025 for dev email |

### Notes
- Project uses existing cookiecutter-django structure (`compose/local/django/Dockerfile`), not `backend/Dockerfile` as spec suggests — this is intentional to match project conventions.
- Frontend uses polling for file watching (`WATCHPACK_POLLING=true`) for Windows Docker compatibility.

---

## 2. Backend Configuration

| Check | Status | Notes |
|-------|--------|-------|
| DRF installed + configured | OK | TokenAuthentication default |
| Django Channels installed | OK | daphne in INSTALLED_APPS |
| channels-redis configured | OK | CHANNEL_LAYERS points to redis |
| ASGI application | OK | config/asgi.py with ProtocolTypeRouter |
| CORS configured | OK | localhost:3000 allowed in local.py |
| httpx installed | OK | For Ollama API calls |
| OLLAMA_URL setting | OK | Defaults to http://ollama:11434 |
| Permission classes | OK | IsManager, IsKitchenStaff, IsWaiter, IsCustomer, etc. |

### Potential Issues
- **CRITICAL:** `walters/users/models.py` — existing User model uses email-only auth (no `username` field, `USERNAME_FIELD = "email"`). Spec requires username-based auth. **Participant 1 must update the User model** to add `role` field and restore `username`.
- `daphne` is listed before other apps in INSTALLED_APPS (required by docs).

---

## 3. URL Routing

| Route | App | Status |
|-------|-----|--------|
| `api/auth/` | walters.users.api_urls | OK (stub) |
| `api/menu/` | walters.menu.urls | OK (stub) |
| `api/` | walters.orders.urls | OK (orders + tables routes) |
| `api/billing/` | walters.billing.urls | OK (stub) |
| `api/manager/` | walters.manager.urls | OK (stub) |

---

## 4. Frontend

| Check | Status | Notes |
|-------|--------|-------|
| package.json | OK | react 18, axios, recharts, react-router-dom |
| Dockerfile (dev) | OK | node:20-alpine, npm start |
| Dockerfile (prod) | OK | Multi-stage build + nginx |
| nginx config | OK | Proxy /api/ and /ws/ to django |
| .env.example | OK | REACT_APP_API_URL, REACT_APP_WS_URL |
| No TypeScript | OK | Only .js/.jsx files |
| Proxy in package.json | OK | Points to http://django:8000 |

---

## 5. Config Files

| File | Status |
|------|--------|
| `.env.example` (backend) | OK |
| `frontend/.env.example` | OK |
| `requirements.txt` | OK (generated from uv export) |
| `Makefile` | OK (up, down, build, migrate, superuser, shell, logs, ollama-pull, test, lint, dbshell, reset) |

---

## 6. App Stubs

All 4 apps created with proper structure:
- `walters/menu/` — apps.py, models.py, urls.py, admin.py, views.py, migrations/
- `walters/orders/` — same + routing.py (empty websocket_urlpatterns)
- `walters/billing/` — same
- `walters/manager/` — same

---

## Action Items for Other Participants

| Priority | Item | Owner |
|----------|------|-------|
| CRITICAL | Update User model: add `role` field, restore `username`, update managers | Participant 1 |
| HIGH | Implement models in menu/orders/billing apps | Participant 1 |
| MEDIUM | Implement WebSocket consumers in orders/routing.py | Participant 2 |
| MEDIUM | Implement all 8 React pages | Participant 3 |
