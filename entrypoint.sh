
#!/bin/sh

set -e

echo "Preparing storage directories..."

if [ -n "${SQLITE_DB_PATH:-}" ]; then
    mkdir -p "$(dirname "$SQLITE_DB_PATH")"
fi

if [ -n "${CHROMA_DB_PATH:-}" ]; then
    mkdir -p "$CHROMA_DB_PATH"
fi

if [ -n "${FASTEMBED_CACHE_PATH:-}" ]; then
    mkdir -p "$FASTEMBED_CACHE_PATH"
fi

echo "Applying database migrations..."
python manage.py migrate --noinput

echo "Starting Gunicorn..."
exec gunicorn config.wsgi:application \
    --bind "0.0.0.0:${PORT:-8000}" \
    --workers 1 \
    --timeout 120
