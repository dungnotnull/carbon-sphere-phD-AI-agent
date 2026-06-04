#!/bin/bash
# scripts/setup_database.sh

echo "=== Setting up CarbonSphere AI Database ==="

if [ -z "$SUPABASE_URL" ]; then
    echo "Error: SUPABASE_URL environment variable not set"
    echo "Set it in .env file or export it:"
    echo "  export SUPABASE_URL='your-supabase-url'"
    exit 1
fi

echo "Using Supabase URL: $SUPABASE_URL"

if [ -f "supabase/migrations/001_initial_auth_schema.sql" ]; then
    if [[ "$SUPABASE_URL" == *"localhost"* ]] || [[ "$SUPABASE_URL" == *"supabase"* ]]; then
        echo "Running migration via psql..."
        psql "$SUPABASE_URL" -f supabase/migrations/001_initial_auth_schema.sql
    else
        echo "For remote Supabase, run the migration manually in Supabase SQL Editor"
        echo "File: supabase/migrations/001_initial_auth_schema.sql"
    fi
else
    echo "Error: Migration file not found"
    exit 1
fi

echo "=== Database setup complete ==="
