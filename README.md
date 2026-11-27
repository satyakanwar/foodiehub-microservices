# FoodieHub — Microservices Food Ordering Application

A runnable learning project inspired by a Zomato-style food ordering platform.

## What is included

- React + Vite customer frontend
- FastAPI API Gateway (single frontend entry point)
- Independent User, Catalogue, Cart, Order, and Payment services
- Separate SQLite database files per service (database-per-service demonstration)
- RabbitMQ event publishing from Order Service and a Notification Service consumer
- JWT authentication, password hashing, basic role field, service timeouts
- Docker Compose setup for the complete stack
- Seeded restaurants and food items

> This is an educational MVP, not a production payment or delivery platform. Payments are simulated. It does not charge real money or provide live delivery-driver tracking.

## Architecture

```text
React UI :5173
    |
    v
API Gateway :8000
    |-- User Service       :8001  -> users.db
    |-- Catalogue Service  :8002  -> catalogue.db
    |-- Cart Service       :8003  -> cart.db
    |-- Order Service      :8004  -> orders.db ----> RabbitMQ
    |-- Payment Service    :8005  -> payments.db        |
    |                                                  v
    +------------------------------------------ Notification Service
                                                       -> notifications.db
```

The frontend only calls the API Gateway. The gateway validates JWTs and forwards requests to the relevant service. The Order Service publishes `order.created` events; the Notification Service consumes them asynchronously.

## Option A — Run everything with Docker (recommended)

Requirements:
- Docker Desktop installed and running
- VS Code
- Git (optional)

Steps:
1. Extract this ZIP.
2. Open the `foodiehub-microservices` folder in VS Code.
3. Open VS Code Terminal: **Terminal → New Terminal**.
4. Run:

   ```bash
   docker compose up --build
   ```

5. Wait until the services finish starting.
6. Open:
   - Frontend: http://localhost:5173
   - API docs: http://localhost:8000/docs
   - RabbitMQ dashboard: http://localhost:15672 (username `guest`, password `guest`)

To stop:
```bash
docker compose down
```
To stop and delete the local database volumes:
```bash
docker compose down -v
```

## Option B — Run locally in VS Code (without Docker)

Requirements:
- Python 3.11+
- Node.js 20+
- RabbitMQ (optional; asynchronous notification events require it)

### 1. Start RabbitMQ
If Docker is installed, run only RabbitMQ:
```bash
docker compose up rabbitmq -d
```
If RabbitMQ is not available, the order still succeeds; the Order Service logs a warning and skips event publication.

### 2. Start the backend services
Open **six separate VS Code terminals** at the project root. In each terminal:

Windows PowerShell:
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
Do this setup once, then reuse the same `.venv` in the other terminals. If PowerShell blocks activation:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Run one command per terminal:
```bash
uvicorn services.user.main:app --reload --port 8001
uvicorn services.catalogue.main:app --reload --port 8002
uvicorn services.cart.main:app --reload --port 8003
uvicorn services.payment.main:app --reload --port 8005
uvicorn services.order.main:app --reload --port 8004
uvicorn gateway.main:app --reload --port 8000
```

### 3. Start the notification consumer
In another terminal:
```bash
python -m services.notification.consumer
```
It will retry until RabbitMQ is available.

### 4. Start the frontend
In another terminal:
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173.

## First use

1. Register a new account in the UI.
2. Log in.
3. Browse restaurants and menu items.
4. Add items to cart.
5. Open Cart and place an order.
6. Choose a simulated payment method.
7. View your order history.

## Useful development commands

Backend tests:
```bash
pytest -q
```

Frontend:
```bash
cd frontend
npm run build
```

Health checks:
- Gateway: http://localhost:8000/health
- User: http://localhost:8001/health
- Catalogue: http://localhost:8002/health
- Cart: http://localhost:8003/health
- Order: http://localhost:8004/health
- Payment: http://localhost:8005/health

## Important implementation notes

- Each service owns its own SQLite file under `data/`; no service reads another service's database.
- The gateway uses HTTP calls between services and applies request timeouts.
- The checkout flow is a learning-oriented saga-like sequence: the gateway creates a simulated payment, then creates the order. A production system would need idempotency, durable compensation/refunds, inventory reservation, stronger authorization, observability, and a real payment provider.
- The demo uses a single shared JWT secret in `.env` for local development. Change it before any deployment.
