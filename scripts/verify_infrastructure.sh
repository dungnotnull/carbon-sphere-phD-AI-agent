#!/bin/bash
# scripts/verify_infrastructure.sh

echo "=== CarbonSphere AI Infrastructure Verification ==="

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running"
    exit 1
fi
echo "✓ Docker is running"

# Check if services are up
if ! docker ps | grep -q carbonsphere-backend; then
    echo "❌ Backend container not running"
    echo "Run: docker-compose up -d"
    exit 1
fi
echo "✓ Backend container running"

if ! docker ps | grep -q carbonsphere-db; then
    echo "❌ Database container not running"
    exit 1
fi
echo "✓ Database container running"

# Test health endpoint
HEALTH_RESPONSE=$(curl -s http://localhost:8000/health)
if echo "$HEALTH_RESPONSE" | grep -q "healthy"; then
    echo "✓ Health check responding"
else
    echo "❌ Health check failed"
    echo "Response: $HEALTH_RESPONSE"
    exit 1
fi

# Test API root
API_RESPONSE=$(curl -s http://localhost:8000/api/v1/)
if echo "$API_RESPONSE" | grep -q "CarbonSphere AI API"; then
    echo "✓ API root responding"
else
    echo "❌ API root check failed"
    exit 1
fi

# Test frontend
FRONTEND_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:80/)
if [ "$FRONTEND_RESPONSE" = "200" ]; then
    echo "✓ Frontend responding"
else
    echo "❌ Frontend check failed (HTTP $FRONTEND_RESPONSE)"
    exit 1
fi

echo ""
echo "=== All checks passed! ==="
echo "Infrastructure is ready for development."
