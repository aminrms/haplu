# Database Schema Design — Django Central Backend

## Core Models

### `auth.User` (Django default, extended)
- `id`, `username`, `email`, `password`, `is_active`, `date_joined`
- `Profile` one-to-one extension adds: `full_name`, `company`, `role` (merchant/admin), `telegram_id`, `bale_user_id`, `eitaa_user_id`, `rubika_user_id`

### `licensing.LicenseKey`
- `id` (UUID PK)
- `key` (CharField, unique, 32-char generated)
- `user` (FK → auth.User)
- `plan` (Enum: FREE, PRO, VIP)
- `status` (Enum: ACTIVE, EXPIRED, REVOKED, PENDING)
- `created_at`, `expires_at`, `revoked_at`
- `max_seats` (Integer)
- `active_seats` (Integer, computed from domain bindings)

### `licensing.DomainSeat`
- `id` (UUID PK)
- `license` (FK → LicenseKey)
- `domain` (CharField) — merchant store domain
- `fingerprint` (CharField) — WordPress site hash / machine ID
- `bound_at`, `last_seen_at`
- `is_active` (Boolean)

### `commerce.Subscription`
- `id` (UUID PK)
- `user` (FK → auth.User)
- `plan` (Enum: FREE, PRO, VIP)
- `amount`, `currency` (CharField, ISO 4217)
- `interval` (Enum: MONTHLY, YEARLY)
- `started_at`, `current_period_start`, `current_period_end`
- `status` (Enum: ACTIVE, CANCELED, PAST_DUE, TRIALING)
- `stripe_subscription_id` (nullable)

### `commerce.Coupon`
- `id` (UUID PK)
- `code` (CharField, unique)
- `discount_percent` (Decimal)
- `max_uses`, `used_count`
- `expires_at`, `is_active`

### `ai_support.Conversation`
- `id` (UUID PK)
- `user` (FK → auth.User, nullable — guest chats allowed)
- `platform` (Enum: TELEGRAM, BALE, EITAA, RUBIKA)
- `bot_chat_id` (CharField) — originating chat identifier
- `merchant_domain` (CharField) — the store the bot serves
- `opened_at`, `closed_at`
- `is_active` (Boolean)

### `ai_support.ChatMessage`
- `id` (UUID PK)
- `conversation` (FK → Conversation)
- `role` (Enum: CUSTOMER, ASSISTANT, SYSTEM)
- `content` (TextField)
- `entities` (JSONField — extracted product IDs, order refs)
- `created_at`

### `bot_engine.Platform`
- `id` (BigAuto PK)
- `name` (Enum: TELEGRAM, BALE, EITAA, RUBIKA)
- `bot_username` (CharField)
- `bot_token_hash` (CharField) — hashed, never stored plaintext
- `is_active` (Boolean)
- `webhook_url` (URLField)
- `created_at`

### `bot_engine.UnifiedMessage` (Normalized)
- `id` (UUID PK)
- `platform` (FK → Platform)
- `external_message_id` (CharField) — platform-specific message ID
- `chat_id` (CharField) — platform chat identifier
- `user_id` (CharField) — platform user identifier
- `text` (TextField)
- `entities` (JSONField — inline keyboards, images, etc.)
- `normalized_at` (DateTime)
- `processed` (Boolean, default False)

### `bot_engine.WebhookLog`
- `id` (UUID PK)
- `platform` (CharField)
- `payload_hash` (CharField)
- `received_at`, `processed_at`
- `status` (Enum: RECEIVED, PROCESSING, COMPLETED, FAILED)
- `error_detail` (nullable TextField)

### `commerce.OrderSync`
- `id` (UUID PK)
- `merchant_domain` (CharField)
- `woocommerce_order_id` (BigInteger)
- `local_order_ref` (CharField)
- `status` (JSONField) — synced WooCommerce order status
- `synced_at`
- `last_synced_at`