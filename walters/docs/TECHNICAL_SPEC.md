# Техническая спецификация: Smart Restaurant

## Стек
- **Backend:** Python 3.12, Django 5.x, Django REST Framework, Django Channels
- **Frontend:** React 18, JavaScript (без TypeScript)
- **БД:** PostgreSQL 16, Redis 7
- **AI:** Ollama (llama3.2 локально)
- **Деплой:** Docker Compose
- **Без TypeScript, без основного Python-скрипта вне Django**

---

## Модуль 1: User Module

### User Stories
- Как новый клиент, я хочу зарегистрироваться по username/email/phone, чтобы делать заказы
- Как сотрудник, я хочу войти по username/password, чтобы попасть в свой дашборд
- Как менеджер, я хочу создавать аккаунты для персонала с нужными ролями
- Как система, я должна редиректить пользователя на нужный дашборд по его роли

### Модель данных
```sql
users:
  id          SERIAL PRIMARY KEY
  username    VARCHAR(150) UNIQUE NOT NULL
  email       VARCHAR(254) UNIQUE NOT NULL
  phone       VARCHAR(20)
  password    VARCHAR(128) NOT NULL  -- bcrypt hash
  role        VARCHAR(20) NOT NULL DEFAULT 'customer'
              CHECK (role IN ('customer','kitchen_staff','waiter','manager'))
  is_active   BOOLEAN DEFAULT true
  created_at  TIMESTAMPTZ DEFAULT NOW()
```

### API
```
POST /api/auth/register/
  Body: {username, email, phone, password}
  Response 201: {id, username, email, role}
  Response 400: {field: [error]}
  Response 409: {detail: "Username or email already exists"}

POST /api/auth/login/
  Body: {username, password}
  Response 200: {token, user: {id, username, role}}
  Response 401: {detail: "Invalid credentials"}

POST /api/auth/logout/
  Headers: Authorization: Token {token}
  Response 204

GET /api/auth/me/
  Headers: Authorization: Token {token}
  Response 200: {id, username, email, role}

POST /api/manager/staff/
  Headers: Authorization: Token {token} (role=manager)
  Body: {username, email, password, role}
  Response 201: {id, username, role}
  Response 403: {detail: "Only managers can create staff"}
```

### Бизнес-логика
- После логина система определяет role и возвращает redirect_url: customer→/menu, kitchen→/kitchen, waiter→/waiter, manager→/manager
- Менеджер единственный кто может создавать аккаунты с role=kitchen_staff|waiter|manager
- Регистрация через /register всегда создаёт role=customer

### Edge Cases
- Попытка регистрации с занятым username → 409
- Попытка создать staff через /register (не /manager/staff/) → создаётся customer
- Токен протух → 401, клиент редиректится на /login

---

## Модуль 2: Menu & AI Recommendations

### User Stories
- Как клиент, я хочу видеть меню с категориями, ценами и изображениями
- Как клиент, я хочу получить AI-рекомендации на основе моей истории заказов
- Как клиент, я хочу искать блюда по названию/категории/ингредиентам
- Как менеджер, я хочу добавлять/редактировать/удалять блюда

### Модель данных
```sql
menu_items:
  id            SERIAL PRIMARY KEY
  name          VARCHAR(200) NOT NULL
  description   TEXT
  price         DECIMAL(10,2) NOT NULL
  category      VARCHAR(100) NOT NULL
  image_url     VARCHAR(500)
  available     BOOLEAN DEFAULT true
  created_at    TIMESTAMPTZ DEFAULT NOW()
  updated_at    TIMESTAMPTZ DEFAULT NOW()

pricing_rules:
  id                SERIAL PRIMARY KEY
  demand_threshold  INTEGER NOT NULL  -- заказов в час для повышения цены
  multiplier        DECIMAL(4,2) NOT NULL DEFAULT 1.0
  time_start        TIME
  time_end          TIME
  created_by        INTEGER REFERENCES users(id)
  created_at        TIMESTAMPTZ DEFAULT NOW()

pricing_history:
  id          SERIAL PRIMARY KEY
  item_id     INTEGER REFERENCES menu_items(id)
  price       DECIMAL(10,2) NOT NULL
  rule_id     INTEGER REFERENCES pricing_rules(id)
  applied_at  TIMESTAMPTZ DEFAULT NOW()
```

### API
```
GET /api/menu/
  Query: ?category=&search=&available=true
  Response 200: [{id, name, description, price, category, image_url, available}]

GET /api/menu/{id}/
  Response 200: {id, name, description, price, category, image_url, available}
  Response 404: {detail: "Not found"}

POST /api/menu/
  Headers: Authorization: Token (role=manager)
  Body: {name, description, price, category, image_url, available}
  Response 201: {id, ...}
  Response 403

PATCH /api/menu/{id}/
  Headers: Authorization: Token (role=manager)
  Body: {name?, description?, price?, category?, image_url?, available?}
  Response 200: {id, ...}

DELETE /api/menu/{id}/
  Headers: Authorization: Token (role=manager)
  Response 204

GET /api/menu/recommendations/
  Headers: Authorization: Token (role=customer)
  Response 200: {recommendations: [{id, name, price, reason}], daily_specials: [{id, name, price}]}
```

### AI-пайплайн (Ollama)
```
1. Получить последние 20 заказов пользователя из order_items
2. Получить все доступные menu_items
3. Сформировать промпт:
   "Based on order history: {history}. 
    Available menu: {menu}. 
    Recommend 3 dishes. Return JSON: [{id, name, reason}]"
4. Отправить в Ollama /api/generate (model: llama3.2)
5. Парсить JSON из ответа
6. Fallback: если Ollama недоступна → вернуть топ-3 по популярности из order_items
```

### Бизнес-логика Dynamic Pricing
- Каждые 15 минут cron проверяет количество заказов каждого блюда за последний час
- Если count > pricing_rules.demand_threshold → price *= multiplier
- Если time входит в [time_start, time_end] → применяется time-based multiplier
- Цена фиксируется в order_items.price_at_order в момент подтверждения заказа
- Клиент видит цену уже с учётом dynamic pricing

### Edge Cases
- Ollama не отвечает → fallback на топ-3 популярных блюд
- У клиента нет истории → рекомендовать топ-3 по total заказам
- Блюдо стало недоступным после добавления в корзину → при confirm order → 409 с указанием блюда

---

## Модуль 3: Order Processing

### User Stories
- Как клиент, я хочу собрать корзину и разместить заказ с указанием стола
- Как клиент, я хочу видеть real-time статус своего заказа
- Как повар, я хочу видеть входящие заказы отсортированные по времени
- Как повар, я хочу менять статус заказа (Pending→Preparing→Ready)
- Как официант, я хочу видеть готовые заказы и отмечать их доставленными

### Модель данных
```sql
tables:
  id                SERIAL PRIMARY KEY
  table_number      INTEGER UNIQUE NOT NULL
  status            VARCHAR(20) DEFAULT 'free'
                    CHECK (status IN ('free','occupied','awaiting_delivery'))
  assigned_customer INTEGER REFERENCES users(id)
  updated_at        TIMESTAMPTZ DEFAULT NOW()

orders:
  id               SERIAL PRIMARY KEY
  table_id         INTEGER REFERENCES tables(id) NOT NULL
  customer_id      INTEGER REFERENCES users(id) NOT NULL
  status           VARCHAR(20) DEFAULT 'pending'
                   CHECK (status IN ('pending','preparing','ready','delivered'))
  special_requests TEXT
  created_at       TIMESTAMPTZ DEFAULT NOW()
  updated_at       TIMESTAMPTZ DEFAULT NOW()

order_items:
  id             SERIAL PRIMARY KEY
  order_id       INTEGER REFERENCES orders(id) NOT NULL
  menu_item_id   INTEGER REFERENCES menu_items(id) NOT NULL
  quantity       INTEGER NOT NULL CHECK (quantity > 0)
  price_at_order DECIMAL(10,2) NOT NULL  -- зафиксирована в момент заказа
```

### API
```
POST /api/orders/
  Headers: Authorization: Token (role=customer)
  Body: {table_id, items: [{menu_item_id, quantity}], special_requests?}
  Response 201: {id, status, items, total_price, created_at}
  Response 400: {detail: "Table not assigned to you"} | {detail: "Item {name} not available"}
  Response 409: {detail: "You already have an active order"}

GET /api/orders/{id}/
  Headers: Authorization: Token
  Response 200: {id, status, items, total_price, special_requests, created_at, updated_at}
  Response 403: {detail: "Not your order"}

PATCH /api/orders/{id}/status/
  Headers: Authorization: Token (role=kitchen_staff|waiter)
  Body: {status: "preparing"|"ready"|"delivered"}
  Response 200: {id, status, updated_at}
  Response 403: {detail: "Not authorized for this transition"}
  Response 400: {detail: "Invalid status transition"}

GET /api/orders/kitchen/
  Headers: Authorization: Token (role=kitchen_staff)
  Response 200: [{id, table_number, status, items, special_requests, created_at}]
  -- только pending и preparing, отсортированы по created_at ASC

GET /api/orders/waiter/
  Headers: Authorization: Token (role=waiter)
  Response 200: [{id, table_number, status, items, created_at}]
  -- только ready

GET /api/tables/
  Headers: Authorization: Token (role=waiter|manager)
  Response 200: [{id, table_number, status, assigned_customer}]

POST /api/tables/{id}/assign/
  Headers: Authorization: Token (role=waiter)
  Body: {customer_id}
  Response 200: {id, table_number, status: "occupied", assigned_customer}
  Response 400: {detail: "Table is not free"}
```

### WebSocket (Django Channels)
```
WS /ws/orders/{order_id}/
  → Клиент подписывается на обновления своего заказа
  ← {type: "order_status_update", order_id, status, updated_at}

WS /ws/kitchen/
  → Повар подписывается на новые заказы
  ← {type: "new_order", order_id, table_number, items, created_at}
  ← {type: "order_cancelled", order_id}

WS /ws/waiter/
  → Официант подписывается на готовые заказы
  ← {type: "order_ready", order_id, table_number}
```

### Бизнес-логика
- Нельзя разместить заказ если стол не назначен текущему клиенту
- Статусные переходы: pending→preparing (только kitchen_staff), preparing→ready (только kitchen_staff), ready→delivered (только waiter)
- После delivered → проверить есть ли незакрытые заказы на столе → если нет → таблица awaiting_delivery
- После оплаты инвойса → table.status = 'free', assigned_customer = NULL

### Edge Cases
- Клиент пытается разместить второй заказ при активном → 409
- Повар меняет статус чужого заказа → 403
- WebSocket разрывается → клиент делает GET /api/orders/{id}/ для текущего статуса
- Блюдо стало недоступным после добавления в корзину → validate при POST /api/orders/

---

## Модуль 4: Billing Module

### User Stories
- Как клиент, я хочу видеть сумму своего заказа с разбивкой
- Как клиент, я хочу оплатить инвойс
- Как менеджер, я хочу видеть историю всех инвойсов

### Модель данных
```sql
invoices:
  id             SERIAL PRIMARY KEY
  order_id       INTEGER REFERENCES orders(id) UNIQUE NOT NULL
  table_id       INTEGER REFERENCES tables(id) NOT NULL
  total_amount   DECIMAL(10,2) NOT NULL
  payment_status VARCHAR(20) DEFAULT 'pending'
                 CHECK (payment_status IN ('pending','paid'))
  created_at     TIMESTAMPTZ DEFAULT NOW()
  paid_at        TIMESTAMPTZ
```

### API
```
GET /api/billing/invoice/{order_id}/
  Headers: Authorization: Token
  Response 200: {id, order_id, items: [{name, quantity, price_at_order, subtotal}], total_amount, payment_status}
  Response 404

POST /api/billing/invoice/{order_id}/pay/
  Headers: Authorization: Token (role=customer)
  Response 200: {id, payment_status: "paid", paid_at}
  Response 400: {detail: "Order not fully delivered"}
  Response 409: {detail: "Already paid"}

GET /api/manager/invoices/
  Headers: Authorization: Token (role=manager)
  Query: ?date_from=&date_to=&table_id=
  Response 200: [{id, order_id, table_number, total_amount, payment_status, created_at, paid_at}]
```

### Бизнес-логика
- Инвойс создаётся автоматически когда все order_items получили статус delivered
- total_amount = SUM(order_items.price_at_order * order_items.quantity)
- После оплаты → table.status = 'free', table.assigned_customer = NULL

### Edge Cases
- Оплата при не доставленном заказе → 400
- Повторная оплата → 409
- Инвойс запрашивается не владельцем заказа → 403

---

## Модуль 5: Manager Analytics

### User Stories
- Как менеджер, я хочу видеть выручку за день/неделю/месяц
- Как менеджер, я хочу видеть топ-10 популярных блюд
- Как менеджер, я хочу видеть пиковые часы загрузки

### API
```
GET /api/manager/analytics/
  Headers: Authorization: Token (role=manager)
  Query: ?period=day|week|month
  Response 200: {
    revenue: {total, by_day: [{date, amount}]},
    top_dishes: [{menu_item_id, name, order_count, revenue}],
    peak_hours: [{hour: 0-23, order_count}],
    table_turnover: {avg_minutes_per_table}
  }
```

---

## Экраны UI (React)

### /login — Login Page
- Форма: username, password
- Кнопка "Sign In" → POST /api/auth/login/ → redirect по role
- Ссылка "Register" → /register
- Состояния: loading (кнопка disabled), error (alert под формой)

### /register — Register Page
- Форма: username, email, phone, password
- Кнопка "Create Account" → POST /api/auth/register/ → redirect /login
- Состояния: loading, field-level errors, success toast

### /menu — Customer Dashboard
- Шапка: "SMART RESTAURANT" + "Welcome, {username}" + Logout
- Поиск: input с debounce 300ms → GET /api/menu/?search=
- Секция AI RECOMMENDATIONS: карточки с reason
- Сетка блюд: IMG + name + price + status AVAILABLE/UNAVAILABLE + кнопка ADD
- Нижняя навигация: MENU | MY ORDER | TRACK | BILL
- Состояния: skeleton loading, empty state "No items found"

### /order — Order Placement
- Заголовок: "PLACE ORDER" + "Table: {number}"
- Список items: name + qty controls (- N +) + subtotal
- Textarea: SPECIAL REQUESTS
- TOTAL: сумма
- Кнопки: BACK TO MENU | CONFIRM ORDER
- Состояния: loading при confirm, error toast

### /track — Order Tracking
- Progress bar: PENDING → PREPARING → READY → DELIVERED
- Current Status + описание
- ORDER ITEMS: список
- Total
- Real-time через WebSocket

### /kitchen — Kitchen Display
- Заголовок: "KITCHEN DISPLAY" + "Orders: N active"
- Сетка карточек заказов: Order #N + время + table + status badge + items list + кнопка START PREPARING / MARK AS READY
- Real-time через WebSocket
- Состояния: empty "No active orders"

### /waiter — Waiter Dashboard
- DELIVERY QUEUE: список Ready заказов с кнопкой DELIVER
- TABLE MAP: визуальная сетка столиков (FREE/OCCUPIED/READY) 
- ASSIGN TABLE: input customer name + table # + GO
- Real-time через WebSocket

### /manager — Manager Dashboard
- Табы: Menu | Staff | Pricing | Analytics
- Menu: таблица блюд + кнопки Edit/Delete + форма Add Item
- Staff: таблица аккаунтов + форма Create Staff
- Pricing: форма настройки правил dynamic pricing
- Analytics: графики (recharts) — выручка по дням, топ блюд, пиковые часы
