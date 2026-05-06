# Smart Restaurant Demo Simulation Plan

## Done
- Added a richer demo menu seed command with 55 dishes across multiple categories.
- Added demo restaurant seed data for manager, waiter, kitchen staff, customers, and tables.
- Added an order simulation command that creates orders, paid invoices, and popularity changes.
- Fixed frontend menu handling for paginated API responses.
- Moved the exposed Ollama container port to 11435 to avoid conflicts with local Ollama.
- Implemented full billing module (Invoice model + API).
- Implemented auth API (register, login, logout, me).
- Implemented menu CRUD API.
- Implemented manager API (analytics, staff, invoices, pricing rules).
- Added live simulation endpoint with demand trends and price change explanations.
- Added /ws/simulation/ WebSocket channel for live event streaming.
- Added Manager Dashboard simulation tab with controls and live cards.

## Remaining Work
- Pull the Ollama model before first use:
  `docker compose -f docker-compose.local.yml exec ollama ollama pull llama3.2`
- Wire Celery beat to run `update_prices` every 5 minutes (optional).
- Add demo reset endpoint to the API for UI-driven resets without shell access.

## Useful Commands
```bash
docker compose -f docker-compose.local.yml exec django python manage.py seed_demo_menu
docker compose -f docker-compose.local.yml exec django python manage.py seed_demo_restaurant --reset-tables
docker compose -f docker-compose.local.yml exec django python manage.py run_order_simulation --orders 100 --interval 0.5
docker compose -f docker-compose.local.yml exec django python manage.py run_order_simulation --infinite --interval 2
```
