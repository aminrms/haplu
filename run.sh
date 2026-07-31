#!/bin/bash
set -e

echo "=== Bot Commerce Ecosystem - Quick Start ==="
echo ""

cd "$(dirname "$0")"

# Step 1: Copy env file
if [ ! -f .env ]; then
    cp .env.example .env
    echo "✅ Created .env from .env.example"
else
    echo "ℹ️  .env already exists"
fi

# Step 2: Start infrastructure
echo ""
echo "🚀 Starting PostgreSQL + Redis..."
docker-compose up -d db redis

# Step 3: Wait for services
echo "⏳ Waiting for services to be ready..."
sleep 5

# Step 4: Start Django backend
echo ""
echo "🚀 Starting Django backend..."
docker-compose up -d backend

# Step 5: Run migrations
echo ""
echo "📦 Running database migrations..."
docker-compose exec -T backend python manage.py migrate --noinput

# Step 6: Start Nuxt frontend (separate terminal or use docker-compose)
echo ""
echo "=== Services Started ==="
echo "  Django API:   http://localhost:8000"
echo "  API Docs:     http://localhost:8000/api/docs"
echo "  Nuxt Portal:  http://localhost:3000 (see nuxt command below)"
echo ""
echo "=== Useful Commands ==="
echo "  docker-compose up -d          # Start all services"
echo "  docker-compose down           # Stop all services"
echo "  docker-compose logs -f backend # View Django logs"
echo "  docker-compose exec backend python manage.py shell  # Django shell"
echo "  docker-compose exec backend python manage.py createsuperuser"
