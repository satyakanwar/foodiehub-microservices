# FoodieHub — Developer Walkthrough

## 1. Understand the request flow

### Browse
1. React calls `GET /api/restaurants` or `GET /api/foods`.
2. API Gateway forwards the request to Catalogue Service.
3. Catalogue Service reads only `catalogue.db`.
4. The response is returned to React.

### Add to cart
1. User logs in and receives a JWT.
2. React sends the JWT as `Authorization: Bearer <token>`.
3. Gateway validates the token and extracts the user ID.
4. Gateway forwards the item to Cart Service.
5. Cart Service stores the item in `cart.db`.

### Checkout
1. Gateway reads the customer's cart.
2. Gateway asks Payment Service to create a simulated payment.
3. Gateway asks Order Service to create an order.
4. Order Service saves the order in `orders.db`.
5. Order Service publishes `order.created` to RabbitMQ.
6. Notification Service consumes the event and records a notification.
7. Gateway clears the cart and returns the order to React.

## 2. Why each service exists

- **User Service:** owns registration, password hashing, login and token creation.
- **Catalogue Service:** owns restaurants and food catalogue data.
- **Cart Service:** owns each user's current cart.
- **Payment Service:** owns payment records; current implementation is a safe mock.
- **Order Service:** owns order history and order status.
- **Notification Service:** reacts to events without blocking the order request.
- **API Gateway:** hides internal service addresses from the browser and centralizes authentication.

## 3. Architectural concepts demonstrated

| Concept | Where it appears |
|---|---|
| Domain boundaries / SRP | One FastAPI app per business capability |
| Database per service | Separate SQLite files and Docker volumes |
| Stateless API | JWT carries identity; services do not store web sessions |
| Synchronous integration | Gateway calls services over HTTP |
| Asynchronous integration | Order Service publishes RabbitMQ event |
| Eventual consistency | Notification appears after event consumption |
| API Gateway | React uses only port 8000 |
| Timeouts | Gateway HTTP client timeout is 4 seconds |
| Graceful degradation | Order remains saved if RabbitMQ is unavailable |
| Secrets management | JWT secret is environment-configured |
| API docs | Each FastAPI service exposes `/docs` |

## 4. Suggested learning sequence

1. Run the whole project and use the UI.
2. Open `gateway/main.py`; trace `/api/foods`.
3. Open `services/catalogue/main.py`; understand its database.
4. Register/login; inspect JWT handling in User Service and Gateway.
5. Add an item; trace Gateway → Cart Service.
6. Checkout; trace Payment → Order → RabbitMQ → Notification.
7. Stop Notification Service and place an order. Notice that the order can still be created.
8. Stop Catalogue Service and try loading the menu. Observe the gateway's 503 response.
9. Read the limitations below before extending the project.

## 5. Production improvements (not included in this MVP)

- Replace SQLite with PostgreSQL per service.
- Use Alembic migrations and repository/service layers.
- Use a real payment provider with webhook verification and idempotency.
- Implement transactional outbox and durable saga compensation.
- Add inventory, delivery/driver tracking, restaurant admin workflows.
- Add refresh tokens, rate limiting, stricter validation and role permissions.
- Add structured logs, metrics, tracing, centralized secrets and CI/CD.
- Add automated integration tests and API contract tests.
