# Architecture Blueprint — Bot Commerce Ecosystem

## High-Level Topology

```
                        +---------------------------+
                        |   hapale.ir (SaaS)        |
                        |                           |
                        |  +---------------------+ |
                        |  | Nuxt 3 Frontend     | |
                        |  | (Portal + Dashboard)| |
                        |  +----------+----------+ |
                        |             |            |
                        |  +----------v----------+ |
                        |  | Django API Gateway  | |
                        |  +----------+----------+ |
                        |             |            |
          +-------------+--+   +----+-----+  +---+------------------+
          | Multi-Bot      |   | AI       |  | Licensing &          |
          | Webhook Router |   | Support  |  | Subscription Engine  |
          +----------------+   +----------+  +----------------------+
                                                         |
                              +--------------------------+-------------------------+
                              |                                            |
                        +-----v------+                               +-------v-------+
                        | Telegram    |                               | Celery + Redis |
                        | Bale (بازو) |                               | (Background    |
                        | Eitaa (ایتا)|                               |  Queues)        |
                        | Rubika      |                               +---------------+
                        +-------------+

        +---------------------------+
        | WooCommerce Merchant Site |
        |  wp-plugin-client/        |
        |  (Lightweight Plugin)     |
        +---------------------------+
```

## Decoupling Principle

- **Central Server (hapale.ir):** Handles ALL heavy lifting — AI chat, bot webhooks, notification dispatch, licensing, billing.
- **WP Plugin:** Thin client. Only responsible for payment gateway registration, webhook relay to central server, and license key validation via transient cache. No AI, no bot engine on the merchant side.

## Bot Network Normalization

All four bot platforms send webhooks to the Django backend. Each platform receives a platform-specific adapter that normalizes the payload into a unified `BotMessage` schema before processing.

| Platform | Webhook Ingress | Auth Method |
|---|---|---|
| Telegram | `POST /api/bots/telegram/webhook/` | Bot Token (header) |
| Bale (بازوی بله) | `POST /api/bots/bale/webhook/` | Bot Token (header) |
| Eitaa (ایتا) | `POST /api/bots/eitaa/webhook/` | Bot Token (header) |
| Rubika (روبیکا) | `POST /api/bots/rubika/webhook/` | Bot Token (header) |

## Data Flow

1. Customer sends message to bot on Telegram/Bale/Eitaa/Rubika.
2. Platform sends webhook to Django `bot_engine` app.
3. `BotMessage` normalizer creates unified message object.
4. Router dispatches to:
   - **AI Support** (if query matches support intent) — Celery async task.
   - **Commerce** (if query matches order/catalog intent) — queries merchant WooCommerce REST API.
   - **Notification Dispatcher** (for order status pushes to all connected platforms).
5. Response routed back to the originating platform.

## Plugin Tier Split

| Capability | Free (Standalone) | Pro (Connected to hapale.ir) |
|---|---|---|
| Bale Payment Gateway | ✅ | ✅ |
| Dynamic Multi-Gateway | ❌ | ✅ |
| Central API Connection | ❌ | ✅ (Bearer token) |
| AI Private Chat | ❌ | ✅ |
| Multi-Platform Push | Email only | Telegram, Bale, Eitaa, Rubika |
| Bot Catalog Search | Basic list | Rich images + live sync |