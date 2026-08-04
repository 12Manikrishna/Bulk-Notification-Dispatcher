#!/bin/sh

set -eu

if [ "${RUN_MIGRATIONS:-false}" = "true" ]; then
 echo "Collecting static files..."
 python manage.py collectstatic --noinput

 echo "Applying database migrations..."
 python manage.py migrate --noinput
fi

exec "$@"