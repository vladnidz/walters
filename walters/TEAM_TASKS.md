# Smart Restaurant — Разбивка задач на команду

## Команда (4 человека)

| Участник | Роль | Субагент |
|----------|------|----------|
| Участник 1 | Database & Backend Core | @database-architect + @backend-engineer |
| Участник 2 | Backend AI & Real-time | @backend-engineer |
| Участник 3 | Frontend | @frontend-developer |
| Участник 4 | QA & DevOps | @qa-reviewer |

---

## Участник 1 — Database Architect + Backend Core

**Зона ответственности:** Схема БД, все Django модели, миграции, User/Auth API, Menu CRUD API, Billing API

### Задачи

#### 1.1 Настройка проекта
- Инициализировать Django проект в `backend/`
- Создать apps: `users`, `menu`, `orders`, `billing`, `manager`
- Настроить `settings.py`: PostgreSQL, Redis, INSTALLED_APPS, AUTH_USER_MODEL
- Настроить DRF: TokenAuthentication, кастомные permission классы

#### 1.2 Модели и миграции (все apps)
Создать все модели согласно TECHNICAL_SPEC.md:
- `users.User` (AbstractUser + role field)
- `menu.MenuItem`, `menu.PricingRule`, `menu.PricingHistory`
- `orders.Table`, `orders.Order`, `orders.OrderItem`
- `billing.Invoice`
- Data migration: создать 10 столиков при запуске

#### 1.3 User Module API
```
POST /api/auth/register/
POST /api/auth/login/
POST /api/auth/logout/
GET  /api/auth/me/
POST /api/manager/staff/
```

#### 1.4 Menu CRUD API
```
GET    /api/menu/
GET    /api/menu/{id}/
POST   /api/menu/          (manager only)
PATCH  /api/menu/{id}/     (manager only)
DELETE /api/menu/{id}/     (manager only)
```

#### 1.5 Billing API
```
GET  /api/billing/invoice/{order_id}/
POST /api/billing/invoice/{order_id}/pay/
GET  /api/manager/invoices/
```

#### 1.6 Manager Analytics API
```
GET /api/manager/analytics/?period=day|week|month
```

**Использует субагенты:** `@database-architect`, `@backend-engineer`

---

## Участник 2 — Backend AI & Real-time

**Зона ответственности:** Order Processing API, WebSocket consumers, Ollama AI интеграция, Dynamic Pricing

### Задачи

#### 2.1 Order Processing API
```
POST  /api/orders/
GET   /api/orders/{id}/
PATCH /api/orders/{id}/status/
GET   /api/orders/kitchen/
GET   /api/orders/waiter/
GET   /api/tables/
POST  /api/tables/{id}/assign/
```

#### 2.2 WebSocket Consumers (Django Channels)
Реализовать 3 consumer'а:
- `OrderConsumer` → `/ws/orders/{order_id}/` — клиент отслеживает заказ
- `KitchenConsumer` → `/ws/kitchen/` — повар получает новые заказы
- `WaiterConsumer` → `/ws/waiter/` — официант получает готовые заказы

Настроить:
- `routing.py` в orders app
- `asgi.py` — объединить HTTP и WebSocket
- Channel layers через Redis в settings

#### 2.3 AI Recommendations (Ollama)
Файл `backend/apps/menu/ai.py`:
- Функция `get_recommendations(user, menu_items)` → список рекомендаций
- Промпт формирование из истории заказов
- httpx вызов к Ollama `/api/generate` с timeout=30
- Fallback на топ-3 по популярности если Ollama недоступна
- Эндпоинт `GET /api/menu/recommendations/`

#### 2.4 Dynamic Pricing
Файл `backend/apps/menu/pricing.py`:
- Функция `calculate_dynamic_price(menu_item, rules)` → новая цена
- Management command `update_prices` для запуска по расписанию
- Сохранение в `PricingHistory` при каждом изменении

**Использует субагенты:** `@backend-engineer`

---

## Участник 3 — Frontend Developer

**Зона ответственности:** Весь React фронтенд, WebSocket клиент, все 8 экранов

### Задачи

#### 3.1 Настройка React проекта
- `create-react-app` в `frontend/`
- Установить зависимости: `axios`, `recharts`
- Настроить proxy к backend в `package.json`
- Создать структуру папок: `context/`, `hooks/`, `pages/`, `components/`, `api/`

#### 3.2 Auth & Routing
- `AuthContext.jsx` — login, logout, user state
- `App.jsx` — React Router с `ProtectedRoute`
- Axios defaults с токеном из localStorage
- Редирект по роли после логина

#### 3.3 API слой (`src/api/`)
Создать модули:
- `auth.js` — register, login, logout, me
- `menu.js` — getMenu, getRecommendations, searchMenu
- `orders.js` — placeOrder, getOrder, updateStatus, getKitchenOrders, getWaiterOrders
- `tables.js` — getTables, assignTable
- `billing.js` — getInvoice, payInvoice
- `manager.js` — getAnalytics, createStaff, manageMenu

#### 3.4 Хуки
- `useWebSocket.js` — подключение, auto-reconnect, cleanup
- `useOrders.js` — state для orders с WS интеграцией

#### 3.5 Экраны (8 страниц)
По приоритету:
1. `/login` — LoginPage
2. `/register` — RegisterPage
3. `/menu` — CustomerMenu (AI рекомендации + сетка блюд + поиск)
4. `/order` — OrderPlacement (корзина + confirm)
5. `/track` — OrderTracking (progress bar + WS)
6. `/kitchen` — KitchenDisplay (очередь + WS)
7. `/waiter` — WaiterDashboard (delivery queue + table map + WS)
8. `/manager` — ManagerDashboard (4 таба: Menu/Staff/Pricing/Analytics)

#### 3.6 Компоненты
- `MenuCard.jsx` — карточка блюда (IMG + name + price + ADD)
- `OrderCard.jsx` — карточка заказа для kitchen/waiter
- `TableMap.jsx` — визуальная карта столиков
- `StatusBar.jsx` — progress bar статуса заказа
- `AIRecommendations.jsx` — секция рекомендаций
- `AnalyticsChart.jsx` — recharts графики

**Использует субагенты:** `@frontend-developer`

---

## Участник 4 — QA & DevOps

**Зона ответственности:** Docker Compose настройка, QA ревью всех модулей, безопасность

### Задачи

#### 4.1 Docker Compose
Файл `docker-compose.yml`:
```yaml
services:
  postgres:   image: postgres:16
  redis:      image: redis:7-alpine
  ollama:     image: ollama/ollama
  backend:    build: ./backend
  frontend:   build: ./frontend
```

`backend/Dockerfile`:
- FROM python:3.12-slim
- COPY requirements.txt
- RUN pip install
- CMD gunicorn + daphne для ASGI

`frontend/Dockerfile`:
- FROM node:20-alpine
- npm install && npm run build
- nginx для serve

#### 4.2 Конфиг файлы
- `backend/requirements.txt` — все зависимости с версиями
- `backend/.env.example` — DATABASE_URL, REDIS_URL, OLLAMA_URL, SECRET_KEY
- `frontend/.env.example` — REACT_APP_API_URL, REACT_APP_WS_URL
- `Makefile` — команды: `make up`, `make migrate`, `make superuser`, `make down`

#### 4.3 QA ревью (поочерёдно по готовности)
Для каждого готового модуля запускать `@qa-reviewer` и создавать отчёт:
- `qa-reports/01-user-module.md`
- `qa-reports/02-menu-module.md`
- `qa-reports/03-orders-module.md`
- `qa-reports/04-billing-module.md`
- `qa-reports/05-frontend.md`

#### 4.4 Интеграционное тестирование
После готовности всех модулей — проверка полного flow:
1. Регистрация клиента → логин → получение меню → AI рекомендации
2. Официант назначает стол → клиент размещает заказ
3. Повар видит заказ через WS → меняет статус
4. Официант получает уведомление → доставляет
5. Клиент оплачивает → стол освобождается

**Использует субагенты:** `@qa-reviewer`

---

## Порядок и зависимости

```
Неделя 1:
  Участник 1: схема БД + модели + миграции (1.2)
  Участник 4: Docker Compose настройка (4.1, 4.2)

Неделя 2:
  Участник 1: User + Menu + Billing API (1.3, 1.4, 1.5)
  Участник 2: Orders API + WebSocket (2.1, 2.2)   ← зависит от моделей Участника 1
  Участник 3: React setup + Auth + API layer (3.1, 3.2, 3.3)

Неделя 3:
  Участник 2: Ollama + Dynamic Pricing (2.3, 2.4)
  Участник 3: все 8 экранов + компоненты (3.4, 3.5, 3.6)
  Участник 4: QA ревью готовых модулей (4.3)

Неделя 4:
  Участник 4: интеграционное тестирование (4.4)
  Все: исправление CRITICAL/HIGH из QA отчётов
```

## Точки синхронизации

| Событие | Кто сообщает | Кому |
|---------|-------------|------|
| Модели готовы | Участник 1 | Участник 2 (может писать views) |
| API эндпоинты готовы | Участники 1+2 | Участник 3 (может подключать frontend) |
| Модуль готов | Участники 1/2/3 | Участник 4 (QA ревью) |
| QA отчёт готов | Участник 4 | Автор модуля (исправления) |
