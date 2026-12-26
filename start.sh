#!/usr/bin/env bash
set -o errexit

python manage.py migrate --noinput
python manage.py create_superuser

exec gunicorn Contract.wsgi:application
