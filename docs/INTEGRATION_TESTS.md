# Integration Testing Guide

## Test Strategy

### 1. Django API Tests
Run unit and integration tests for each app:
```bash
cd hapale-saas/backend-django
python manage.py test apps.authentication.tests
python manage.py test apps.licensing.tests
python manage.py test apps.commerce.tests
python manage.py test apps.ai_support.tests
python manage.py test apps.bot_engine.tests
```

### 2. API Endpoint Tests
Test each endpoint with expected responses:

| Endpoint | Method | Expected | Auth |
|---|---|---|---|
| `/api/v1/auth/register/` | POST | 201 + token | None |
| `/api/v1/auth/login/` | POST | 200 + token | None |
| `/api/v1/licensing/keys/` | POST | 201 + key | JWT |
| `/api/v1/licensing/keys/{key}/validate/` | POST | 200 + valid | None |
| `/api/v1/commerce/subscriptions/` | GET | 200 + list | JWT |
| `/api/v1/ai/chat/` | POST | 200 + reply | JWT |
| `/api/v1/bots/webhook/telegram/` | POST | 200 + ok | None |
| `/api/v1/bots/webhook/bale/` | POST | 200 + ok | None |
| `/api/v1/bots/webhook/eitaa/` | POST | 200 + ok | None |
| `/api/v1/bots/webhook/rubika/` | POST | 200 + ok | None |
| `/api/v1/bots/broadcast/` | POST | 200 + count | JWT (admin) |
| `/api/v1/internal/plugin/heartbeat/` | POST | 200 + ok | None |
| `/api/v1/internal/plugin/license-check/` | POST | 200 + valid | None |

### 3. Bot Webhook Simulation
Test webhook handling by sending sample payloads:
```bash
# Telegram webhook test
curl -X POST http://localhost:8000/api/v1/bots/webhook/telegram/ \
  -H "Content-Type: application/json" \
  -d '{"update_id": 123456789, "message": {"message_id": 1, "chat": {"id": 987654321}, "from": {"id": 12345}, "text": "Hello"}}'
```

### 4. Licensing Validation Flow
1. Register a user via `/api/v1/auth/register/`
2. Generate a license key via `/api/v1/licensing/keys/`
3. Validate the key for a domain via `/api/v1/licensing/keys/{key}/validate/`
4. Verify domain seat is created in `DomainSeat` table
5. Revoke the key and confirm validation fails

### 5. Plugin Integration Tests
Test WP plugin against local Django instance:
```bash
# Test heartbeat
curl -X POST http://localhost:8000/api/v1/internal/plugin/heartbeat/ \
  -H "X-Plugin-Secret: change-me" \
  -H "Content-Type: application/json" \
  -d '{"domain": "test.com", "license_key": "ABC123", "version": "1.0.0"}'

# Test license check
curl -X POST http://localhost:8000/api/v1/internal/plugin/license-check/ \
  -H "Content-Type: application/json" \
  -d '{"license_key": "ABC123", "domain": "test.com", "fingerprint": "abc123"}'
```

### 6. Celery Task Tests
Verify scheduled tasks work:
```bash
# Run Celery worker
docker-compose exec backend celery -A config worker --loglevel=info

# Run Celery Beat (scheduler)
docker-compose exec backend celery -A config beat --loglevel=info

# Manually trigger a task
python manage.py shell
>>> from apps.licensing.tasks import expire_pending_licenses
>>> expire_pending_licenses.delay()
```

### 7. End-to-End Flow Test
1. WP plugin (free mode) registers Bale gateway → checkout works
2. WP plugin (pro mode) connects to hapale.ir API → license validates
3. Customer messages Telegram bot → Django receives webhook
4. AI engine processes message → responds in bot chat
5. Order notification dispatched to all 4 platforms
6. License key syncs from WP plugin to central DB
