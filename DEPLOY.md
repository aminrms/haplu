# Deployment Guide — Bot Commerce Ecosystem (hapale.ir)

## Prerequisites
- Docker & Docker Compose installed
- Domain pointing to server (`hapale.ir` or staging)
- SSL certificates via Let's Encrypt or uploaded to `hapale-saas/ssl/`

## Quick Start (Development)

```bash
# Clone and navigate
cd bot-commerce

# Set environment variables
cp .env.example .env
# Edit .env with your values

# Start all services
docker-compose up -d

# Run Django migrations
docker-compose exec backend python manage.py migrate

# Create superuser
docker-compose exec backend python manage.py createsuperuser

# Access:
# - Nuxt Portal:  http://localhost:3000
# - Django Admin:  http://localhost:8000/admin
# - API Docs:     http://localhost:8000/api/docs
# - API Schema:   http://localhost:8000/api/schema
```

## Production Deployment

### 1. Server Setup
```bash
# Install Docker, Docker Compose, Certbot
sudo apt update && sudo apt install -y docker.io docker-compose-plugin certbot
```

### 2. SSL Certificates
```bash
# Place certificates in hapale-saas/ssl/
# Or use Certbot:
sudo certbot certonly --standalone -d hapale.ir
```

### 3. Configure `.env` for Production
```bash
cp .env.example .env
# Set:
# - SECRET_KEY (long random string)
# - DEBUG=False
# - DATABASE_URL (production PostgreSQL)
# - REDIS_URL
# - STRIPE_SECRET_KEY (live key)
# - LLM_API_KEY (OpenAI or provider)
# - ALLOWED_HOSTS=hapale.ir,www.hapale.ir
```

### 4. Deploy
```bash
docker-compose up -d --build

# Run migrations
docker-compose exec backend python manage.py migrate

# Collect static files
docker-compose exec backend python manage.py collectstatic --noinput

# Setup bot webhooks
docker-compose exec backend python manage.py setup_bot_webhooks --base-url https://hapale.ir
```

### 5. Nginx Configuration (included in docker-compose)
See `hapale-saas/nginx/` for reverse proxy config that routes:
- `https://hapale.ir` → Nuxt frontend (port 3000)
- `https://hapale.ir/api/` → Django backend (port 8000)

## WordPress Plugin Deployment
1. Zip `wp-plugin-client/` directory
2. Upload via WordPress Admin → Plugins → Add New → Upload Plugin
3. Activate and configure via Bot Commerce Settings page
4. Set mode to `free` (standalone) or `pro` (connected to hapale.ir)
5. Enter API URL, API Key, and License Key in Pro mode

## Health Checks
All services include health checks in `docker-compose.yml`:
- PostgreSQL: `pg_isready`
- Redis: `redis-cli ping`
- Django: Built-in `health/` endpoint per app

## Monitoring
- Django logs: `docker-compose logs -f backend`
- Nuxt logs: `docker-compose logs -f frontend`
- Redis logs: `docker-compose logs -f redis`
- Celery Beat: Configured in `config/settings.py` for scheduled tasks

## CI/CD (Recommended)
Add a `.github/workflows/deploy.yml` for automated deployment on push to `main`.

## Rollback
```bash
# Revert to previous docker-compose image tag
docker-compose pull backend
docker-compose up -d backend
```
