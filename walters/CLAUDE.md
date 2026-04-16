# Smart Restaurant — AI-Powered Restaurant Management System

## Обзор
Веб-платформа управления рестораном с AI-рекомендациями, real-time обновлениями и dynamic pricing.
4 роли: Customer, Kitchen Staff, Waiter, Manager.

## Стек
- Backend: Python 3.12, Django 5.x, DRF, Django Channels
- Frontend: React 18, JavaScript (БЕЗ TypeScript), Axios, recharts
- БД: PostgreSQL 16 + Redis 7
- AI: Ollama (llama3.2, локально)
- Деплой: Docker Compose
- БЕЗ TypeScript, БЕЗ standalone Python-скриптов вне Django

## Архитектура
```
frontend/          React SPA (порт 3000)
backend/           Django проект
  apps/
    users/         Авторизация, роли
    menu/          Меню, AI-рекомендации, dynamic pricing
    orders/        Заказы, статусы, WebSocket
    billing/       Инвойсы, оплата
    manager/       Аналитика, управление
  config/          settings, urls, asgi, wsgi
docker-compose.yml postgres + redis + ollama + backend + frontend
```

## Правила разработки
1. Все API-эндпоинты через DRF ViewSet или APIView
2. WebSocket через Django Channels + Redis channel layer
3. Авторизация — DRF TokenAuthentication
4. Права доступа — кастомные DRF Permission классы по role
5. Цена фиксируется в order_items.price_at_order при создании заказа
6. После оплаты инвойса — автоматически освобождать стол
7. Ollama fallback: если недоступна → топ-3 по popularity из order_items
8. React компоненты — functional, hooks only, без классов
9. WebSocket reconnect на клиенте — автоматический через useEffect cleanup

## Статусы заказа
pending → preparing (kitchen_staff) → ready (kitchen_staff) → delivered (waiter)

## Команды
```bash
docker-compose up -d          # запуск всего стека
docker-compose exec backend python manage.py migrate
docker-compose exec backend python manage.py createsuperuser
docker-compose exec backend python manage.py runserver 0.0.0.0:8000
cd frontend && npm start
```

## Субагенты
- @database-architect — схема БД, миграции Django
- @backend-engineer — Django apps, DRF, Channels, Ollama
- @frontend-developer — React компоненты, WebSocket клиент
- @qa-reviewer — ревью кода, безопасность, edge cases
