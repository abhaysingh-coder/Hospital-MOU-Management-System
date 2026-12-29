#!/usr/bin/env bash
set -o errexit

attempt=1
attempt_limit="${MIGRATION_MAX_ATTEMPTS:-12}"
while ! python manage.py migrate --noinput; do
    if [ "$attempt" -ge "$attempt_limit" ]; then
        echo "Database migrations failed after $attempt attempts."
        exit 1
    fi
    echo "Database unavailable; retrying migrations in 10 seconds ($attempt/$attempt_limit)..."
    attempt=$((attempt + 1))
    sleep 10
done
python manage.py create_superuser

exec gunicorn Contract.wsgi:application
