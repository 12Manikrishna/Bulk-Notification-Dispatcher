#!/bin/sh

set -eu

if [ "${RUN_MIGRATIONS:-false}" = "true" ]; then
 echo "Applying database migrations..."
 python manage.py migrate --noinput
fi

exec "$@"