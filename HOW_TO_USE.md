# ShoxjahonRMS — Restaurant Management System
## How to Use

---

## Project Structure

```
ShoxjahonRMS/
├── main.py                          # FastAPI entry point
├── database.py                      # DB initialisation & connections
├── auth.py                          # Role-based access control
├── requirements.txt                 # Python dependencies
│
├── domain/                          # Pure domain models & design patterns
│   ├── models.py                    # Order, Table, MenuItem + Command pattern
│   ├── patterns.py                  # Factory, Composite, Strategy, Facade
│   ├── state_machine.py             # TableState enum + transition rules
│   └── user.py                      # User dataclass + password hashing
│
├── services/                        # Business logic layer
│   ├── reservation.py               # ReservationService (locking, hold timers)
│   ├── kitchen.py                   # KitchenQueue (Command pattern, undo/redo)
│   ├── menu_service.py              # Availability-aware menu
│   ├── billing.py                   # Cost calculations
│   ├── websocket_manager.py         # ConnectionManager (real-time push)
│   └── admin_service.py             # Audit helpers
│
├── api/                             # FastAPI routers
│   ├── auth_api.py                  # POST /auth/login, /auth/register
│   ├── client.py                    # Client reservation endpoints
│   ├── waiter.py                    # Waiter HTTP + WebSocket
│   ├── chef.py                      # Chef HTTP + WebSocket
│   └── admin.py                     # Admin CRUD + audit
│
├── repository/                      # Data access layer (async SQLite)
│   ├── tables.py
│   ├── reservations.py
│   ├── orders.py
│   ├── inventory.py
│   ├── users.py
│   └── search_index.py              # Async search-index sync mock
│
├── middleware/
│   └── rate_limiter.py              # Token-bucket rate limiter (100 req/min)
│
└── frontend/                        # Static HTML/CSS/JS (optional)
```

---

## 1. Installation

### Step 1 — Clone / copy the project
```bash
# If using git
git clone <your-repo-url>
cd ShoxjahonRMS

# Or just copy the folder
cd ShoxjahonRMS
```

### Step 2 — Create virtual environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 3 — Install dependencies
```bash
pip install -r requirements.txt
```

### Step 4 — Run the server
```bash
python main.py
# or
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

The API is available at **http://localhost:8000**  
Interactive docs: **http://localhost:8000/docs**

---

## 2. Default Accounts

| Username | Password | Role   | Token (static)  |
|----------|----------|--------|-----------------|
| admin    | admin    | admin  | (login to get)  |
| waiter   | waiter   | waiter | `waiter_token`  |
| chef     | chef     | chef   | `chef_token`    |

---

## 3. API Quick Reference

### Authentication
```
POST /auth/register      Body: {"username":"ali","password":"pass","role":"client"}
POST /auth/login         Body: {"username":"ali","password":"pass"}
                         Returns: {"token":"...","role":"client"}
```

All protected endpoints require the header:
```
Authorization: Bearer <token>
```

### Client
```
GET  /api/client/tables?date=2026-06-15&start_time=19:00&end_time=21:00
POST /api/client/tables/{table_id}/hold        Body: {"date":...,"start_time":...,"end_time":...}
POST /api/client/tables/{table_id}/confirm     Body: {"card_number":"1234...","total_paid":65000,"food_items":[{"menu_id":1,"qty":2}]}
POST /api/client/tables/{table_id}/cancel
POST /api/client/tables/{table_id}/release
GET  /api/client/menu
GET  /api/client/reservations
POST /api/client/bookings/{booking_id}/cancel
```

### Waiter
```
GET  /api/waiter/tables
GET  /api/waiter/tables/{table_id}/active-session
POST /api/waiter/orders                         Body: {"table_id":"T3","items":[{"name":"Plov","qty":1,"price":45000}]}
POST /api/waiter/orders/{order_id}/pay_cash
POST /api/waiter/orders/{order_id}/pay_card
POST /api/waiter/orders/{order_id}/close_table
GET  /api/waiter/menu
WS   /api/waiter/ws?token=<waiter_token>
```

### Chef
```
GET  /api/chef/orders
POST /api/chef/orders/{order_id}/accept
POST /api/chef/orders/{order_id}/ready
POST /api/chef/undo
POST /api/chef/redo
WS   /api/chef/ws?token=<chef_token>
```

### Admin
```
GET  /api/admin/stock
POST /api/admin/stock/buy?item=meat&quantity=1000
GET  /api/admin/meals
POST /api/admin/meals              Body: {"name":"New Dish","price":30000,"recipe":{"meat":200}}
PUT  /api/admin/meals/{meal_id}
DEL  /api/admin/meals/{meal_id}
GET  /api/admin/tables/audit
GET  /api/admin/tables/{table_id}/history
```

---

## 4. Table State Machine

```
FREE
 └─► HOLD_15MIN  (client holds a table)
      ├─► FREE        (timer expires or user cancels)
      └─► RESERVED    (payment confirmed)
           ├─► FREE       (cancelled)
           └─► OCCUPIED   (waiter check-in)
                └─► AWAITING_BILL
                     └─► CLEARED
                          └─► FREE
```

---

## 5. Kitchen Workflow (Command Pattern)

```
Waiter creates order  →  status: PENDING
Chef accepts          →  status: PREPARING   (undo → back to PENDING)
Chef marks ready      →  status: READY       (undo → back to PREPARING)
                                              WebSocket push to all waiters
```

---

## 6. Design Patterns Used

| Pattern   | Location                    | Purpose                            |
|-----------|-----------------------------|------------------------------------|
| Command   | `domain/models.py`          | AcceptOrder / MarkReady + undo/redo|
| Factory   | `domain/patterns.py`        | StarterFactory, MainFactory …      |
| Composite | `domain/patterns.py`        | ComboSet (nested menu pricing)     |
| Strategy  | `domain/patterns.py`        | HappyHour / LoyaltyCard / Group    |
| Facade    | `domain/patterns.py`        | BillingFacade (one-call billing)   |
| Singleton | `services/websocket_manager`| Single `waiter_manager` instance   |

---

## 7. WebSocket Usage (JavaScript)

```javascript
// Waiter — receive order-ready notifications
const ws = new WebSocket('ws://localhost:8000/api/waiter/ws?token=waiter_token');
ws.onmessage = (event) => {
    const msg = JSON.parse(event.data);
    if (msg.event === 'order_ready') {
        console.log(`Table ${msg.table_id} is ready: ${msg.items.join(', ')}`);
    }
};

// Chef — keep connection alive (receives new-order pings)
const ws = new WebSocket('ws://localhost:8000/api/chef/ws?token=chef_token');
ws.onmessage = (event) => {
    const msg = JSON.parse(event.data);
    if (msg.event === 'new_order') {
        console.log('New order:', msg.items);
    }
};
```

---

## 8. Resetting the Database

```bash
rm inventory.db reservations.db
python main.py   # recreates with seed data
```

---

## 9. Running Tests (curl examples)

```bash
# Register a client
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"shoxjahon","password":"pass123","role":"client"}'

# Login
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"shoxjahon","password":"pass123"}'
# → {"token":"<TOKEN>","role":"client"}

# Check free tables
curl "http://localhost:8000/api/client/tables?date=2026-06-20&start_time=19:00&end_time=21:00" \
  -H "Authorization: Bearer <TOKEN>"

# Hold a table
curl -X POST http://localhost:8000/api/client/tables/T1/hold \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"date":"2026-06-20","start_time":"19:00","end_time":"21:00"}'

# Confirm with food order
curl -X POST http://localhost:8000/api/client/tables/T1/confirm \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"card_number":"1234567890123456","total_paid":115000,"food_items":[{"menu_id":1,"qty":2}]}'

# Waiter creates an order
curl -X POST http://localhost:8000/api/waiter/orders \
  -H "Authorization: Bearer waiter_token" \
  -H "Content-Type: application/json" \
  -d '{"table_id":"T1","items":[{"name":"Plov Toshkentcha","qty":1,"price":45000}]}'

# Chef accepts order
curl -X POST http://localhost:8000/api/chef/orders/<ORDER_ID>/accept \
  -H "Authorization: Bearer chef_token"

# Chef marks ready
curl -X POST http://localhost:8000/api/chef/orders/<ORDER_ID>/ready \
  -H "Authorization: Bearer chef_token"

# Chef undo
curl -X POST http://localhost:8000/api/chef/undo \
  -H "Authorization: Bearer chef_token"

# Waiter closes table
curl -X POST http://localhost:8000/api/waiter/orders/<ORDER_ID>/close_table \
  -H "Authorization: Bearer waiter_token"
```

---

*ShoxjahonRMS — Python 3.10+ / FastAPI / SQLite / WebSocket*
