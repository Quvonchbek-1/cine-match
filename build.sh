#!/usr/bin/env bash
# Render (yoki boshqa hosting) da har deployda ishlaydi
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input

# Admin foydalanuvchini avtomatik yaratish (DJANGO_SUPERUSER_USERNAME va DJANGO_SUPERUSER_PASSWORD berilgan bo'lsa)
if [[ -n "${DJANGO_SUPERUSER_USERNAME:-}" && -n "${DJANGO_SUPERUSER_PASSWORD:-}" ]]; then
  python manage.py createsuperuser --no-input --email "${DJANGO_SUPERUSER_EMAIL:-admin@example.com}" || true
fi
