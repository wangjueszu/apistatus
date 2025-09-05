#!/bin/bash

# Status Dashboard Startup Script

set -e

echo "🚀 Starting API Status Dashboard..."

# Check if Docker is running
if ! docker info >/dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    echo "⚠️  Please edit .env file with your configuration before continuing."
    read -p "Press Enter after editing .env file..."
fi

echo "🔧 Building and starting services..."

# Start services
docker-compose up -d --build

echo "⏳ Waiting for services to be ready..."

# Wait for database
echo "Waiting for database..."
until docker-compose exec -T db mysqladmin ping -h localhost --silent; do
    sleep 1
done

# Wait for API
echo "Waiting for API..."
until curl -f http://localhost:${API_PORT:-8000}/healthz >/dev/null 2>&1; do
    sleep 2
done

echo "✅ All services are ready!"
echo ""
echo "🌐 Access the dashboard:"
echo "   User Dashboard: http://localhost:${FRONTEND_PORT:-3000}"
echo "   Admin Panel:    http://localhost:${FRONTEND_PORT:-3000}/admin"
echo "   API Docs:       http://localhost:${API_PORT:-8000}/docs"
echo ""
echo "🔑 Default admin credentials:"
echo "   Username: admin"
echo "   Password: admin123"
echo ""
echo "📊 To view logs:"
echo "   docker-compose logs -f [service-name]"
echo ""
echo "🛑 To stop all services:"
echo "   docker-compose down"