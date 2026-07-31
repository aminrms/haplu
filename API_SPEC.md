# API Specification — Central Django API (hapale.ir)

## Base URL
`https://hapale.ir/api/v1/`

---

## Authentication Endpoints

### `POST /auth/register/`
Register a new merchant account.
- **Body:** `{ "email", "password", "full_name", "company" }`
- **Returns:** `{ "user_id", "email", "token" }`

### `POST /auth/login/`
Authenticate and receive JWT.
- **Body:** `{ "email", "password" }`
- **Returns:** `{ "token", "refresh_token", "user": {...} }`

### `POST /auth/refresh/`
Refresh expired JWT using refresh token.
- **Body:** `{ "refresh_token" }`
- **Returns:** `{ "token" }`

---

## Licensing Endpoints (protected)

### `POST /licensing/keys/`
Generate a new license key for a user.
- **Requires:** `Authorization: Bearer <token>`, Pro or VIP plan
- **Body:** `{ "plan": "PRO" | "VIP", "max_seats": int }`
- **Returns:** `{ "key": "UUID-string", "plan", "expires_at" }`

### `GET /licensing/keys/`
List all license keys for the authenticated user.

### `POST /licensing/keys/{key}/activate/`
Activate a license key for a domain.
- **Body:** `{ "domain": "https://merchant.com", "fingerprint": "sha256-hash" }`
- **Returns:** `{ "status": "activated", "plan", "expires_at" }`

### `GET /licensing/keys/{key}/validate/`
Validate a license key for a domain (WP plugin calls this).
- **Query:** `?domain=merchant.com&fingerprint=...`
- **Returns:** `{ "valid": bool, "plan": str, "expires_at": "ISO8601" }`

### `GET /licensing/subscription/`
Get current subscription details.

### `POST /licensing/subscription/`
Create a new subscription (Stripe checkout session creation).

---

## Bot Engine Endpoints (protected)

### `POST /bots/webhook/telegram/`
Receive Telegram bot webhook payload.

### `POST /bots/webhook/bale/`
Receive Bale bot webhook payload.

### `POST /bots/webhook/eitaa/`
Receive Eitaa bot webhook payload.

### `POST /bots/webhook/rubika/`
Receive Rubika bot webhook payload.

### `GET /bots/conversations/`
List active bot conversations for the authenticated merchant.
- **Query:** `?platform=telegram&merchant_domain=merchant.com`

### `POST /bots/broadcast/`
Send a broadcast message to all connected platform subscribers for a merchant.
- **Body:** `{ "platforms": ["telegram", "bale"], "message": "Your order has shipped!" }`

---

## AI Support Endpoints (protected)

### `POST /ai/chat/`
Send a message to the AI support engine.
- **Body:** `{ "message": "...", "merchant_domain": "merchant.com", "platform": "telegram", "chat_id": "12345" }`
- **Returns:** `{ "reply": "...", "conversation_id": "uuid" }`
- **Async:** Returns immediately with a `conversation_id`; processing dispatched via Celery.

### `GET /ai/conversations/{id}/`
Retrieve full conversation history.

### `GET /ai/products/{merchant_domain}/`
Search the merchant's synced product catalog.
- **Query:** `?q=laptop&limit=10`
- **Returns:** `{ "products": [{ "id", "name", "price", "image_url", "stock_status" }] }`

---

## Commerce Endpoints (protected)

### `GET /commerce/orders/{woocommerce_order_id}/`
Retrieve order status from merchant WooCommerce store (via synced data).

### `GET /commerce/products/`
List synced products for a merchant domain.

### `GET /commerce/coupons/`
List available coupons for the authenticated merchant.

---

## WP Plugin Internal Endpoints (internal-only, no auth or secret header)

### `POST /internal/plugin/heartbeat/`
WP plugin sends periodic heartbeat with domain, license key, and status.
- **Headers:** `X-Plugin-Secret: <shared_secret>`

### `POST /internal/plugin/sync/`
WP plugin syncs merchant order/product data to the central DB.

### `POST /internal/plugin/license-check/`
WP plugin validates license key for the current domain.