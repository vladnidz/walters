# Smart Restaurant — AI-Powered Restaurant Management System

Fullstack restaurant management platform with role-based workflows, digital ordering, AI-powered recommendations, real-time order processing, billing automation, and analytics dashboards.

[![Built with Cookiecutter Django](https://img.shields.io/badge/built%20with-Cookiecutter%20Django-ff69b4.svg?logo=cookiecutter)](https://github.com/cookiecutter/cookiecutter-django/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

## Overview

Smart Restaurant modernizes restaurant operations through a connected workflow for customers, kitchen staff, waiters, and managers.

Core capabilities include:
- digital menu and order placement
- AI dish recommendations with fallback behavior
- real-time order updates via WebSocket
- billing and invoice lifecycle automation
- role-based dashboards and operational analytics
- Docker-based local and static runtime environments

## Technology Stack

```text
┌────────────────┬──────────────────────────────────────────────────────────────────────────────┐
│      Layer     │                                  Technologies                                │
├────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ Frontend       │ React 18, JavaScript, React Router 6, Axios, Recharts, react-scripts       │
├────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ Backend        │ Python 3.13, Django 5.2, Django REST Framework, Django Channels, Celery     │
├────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ Data           │ PostgreSQL, Redis                                                           │
├────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ Auth           │ DRF TokenAuthentication, role-based permissions                             │
├────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ AI             │ Ollama (llama3.2) + popularity-based fallback                               │
├────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ Real-time      │ WebSocket, Redis channel layer                                              │
├────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ DevOps         │ Docker Compose, Nginx, Mailpit, Flower                                      │
├────────────────┼──────────────────────────────────────────────────────────────────────────────┤
│ Quality        │ Pytest, Ruff, mypy, pre-commit                                              │
└────────────────┴──────────────────────────────────────────────────────────────────────────────┘
```

## Architecture

- Monolithic backend split into domain apps:
  - `users`
  - `menu`
  - `orders`
  - `billing`
  - `manager`
- React SPA frontend with role-based pages and route protection
- REST API for core business operations
- WebSocket layer for kitchen, waiter, and order status channels
- PostgreSQL as the transactional store
- Redis as broker/result backend and channel layer
- Celery for background and scheduled tasks
- Separate Docker Compose flows for local development and static frontend runtime

## Product Modules

### 1. Authentication & Roles
- Customer registration with `username`, `email`, `phone`, and password
- Username/password login
- Role-based access for:
  - Customer
  - Kitchen Staff
  - Waiter
  - Manager
- Manager-only staff account creation
- Role-aware redirect contract after login

### 2. Menu & AI Recommendations
- Menu CRUD for managers
- Category/search/availability filtering
- AI recommendations based on user order history
- Fallback recommendations when Ollama is unavailable
- Dynamic pricing rules and pricing history tracking

### 3. Order Processing
- Table assignment flow for waiters
- Order placement for assigned customers only
- Fixed price capture at order time via `price_at_order`
- Real-time order progression:
  - `pending`
  - `preparing`
  - `ready`
  - `delivered`
- Dedicated kitchen and waiter queues

### 4. Billing
- Invoice generation from delivered orders
- Payment status handling (`pending` / `paid`)
- Automatic table release after successful payment
- Manager invoice history endpoint

### 5. Manager Analytics
- Revenue breakdown
- Top dishes
- Peak hours
- Table turnover metrics
- Dynamic pricing rule management

## Real-Time Features

WebSocket channels:
- `/ws/orders/{order_id}/`
- `/ws/kitchen/`
- `/ws/waiter/`

Real-time behavior includes:
- customer order status updates
- kitchen new-order feed
- waiter ready-order feed
- token-based websocket authorization with role checks

## Frontend Pages

Implemented pages:
- `/login`
- `/register`
- `/menu`
- `/order`
- `/track`
- `/kitchen`
- `/waiter`
- `/manager`

Key reusable UI parts:
- AI recommendations block
- analytics chart component
- menu cards
- order cards
- status bar
- table map
- protected route wrapper

## API Surface

Representative endpoints:

```text
POST   /api/auth/register/
POST   /api/auth/login/
POST   /api/auth/logout/
GET    /api/auth/me/

POST   /api/manager/staff/
GET    /api/manager/invoices/
GET    /api/manager/analytics/
CRUD   /api/manager/pricing/

CRUD   /api/menu/
GET    /api/menu/recommendations/

POST   /api/orders/
GET    /api/orders/{id}/
PATCH  /api/orders/{id}/status/
GET    /api/orders/kitchen/
GET    /api/orders/waiter/

GET    /api/tables/
POST   /api/tables/{id}/assign/

GET    /api/billing/invoice/{order_id}/
POST   /api/billing/invoice/{order_id}/pay/
```

## Verified Functionality

The current `master` has been validated through runtime and acceptance checks.

Confirmed working:
- `python manage.py check`
- `python manage.py migrate`
- `pytest` (`27 passed`)
- static frontend routes responding on the runtime stack
- end-to-end API flow across roles:
  - manager login and staff creation
  - customer registration and login
  - menu item creation and update
  - table assignment
  - order placement
  - kitchen status transitions
  - waiter delivery
  - invoice retrieval and payment
  - automatic table release after payment

## Local Development

### Prerequisites
- Docker Desktop / Docker Engine
- Docker Compose

### Local stack

```bash
docker compose -f docker-compose.local.yml up -d
docker compose -f docker-compose.local.yml exec django python manage.py migrate
docker compose -f docker-compose.local.yml exec django python manage.py createsuperuser
```

Local services:
- Frontend (dev): `http://localhost:3000`
- Backend API: `http://localhost:8000/api/`
- Mailpit: `http://localhost:8025`
- Flower: `http://localhost:5555`

### Static frontend runtime

```bash
docker compose up -d --build frontend
```

Static frontend:
- `http://localhost:3001`

## Testing & Quality

```bash
uv run pytest
uv run mypy walters
uv run coverage run -m pytest
uv run coverage html
```

## Project Structure

```text
frontend/                     React SPA
config/                       Django settings, urls, asgi, wsgi
walters/
  users/                      auth, roles, permissions
  menu/                       menu, recommendations, pricing
  orders/                     order flow, websocket, tables
  billing/                    invoices and payment flow
  manager/                    analytics and management endpoints
compose/                      Dockerfiles and runtime scripts
qa-reports/                   smoke and audit notes
```

## Use Cases

This project is suitable as a demonstration of experience in:
- fullstack product development
- Django + React system integration
- real-time workflows with WebSocket
- role-based business systems
- API design and runtime hardening
- Dockerized local environments

## License

MIT
