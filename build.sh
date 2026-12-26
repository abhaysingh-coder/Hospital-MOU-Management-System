#!/usr/bin/env bash
set -o errexit

python -m pip install --upgrade pip
pip install -r requirements.txt

# Run database migrations and superuser setup at service startup or pre-deploy.
python manage.py collectstatic --noinput

echo "Build complete."
