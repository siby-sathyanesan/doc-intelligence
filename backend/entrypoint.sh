#!/bin/bash
set -e

# Wait for Postgres before doing anything else.
# pg_isready comes from postgresql-client, installed in the runtime image.
echo "Waiting for Postgres to be ready..."
until pg_isready -h "${POSTGRES_HOST:-db}" -p "${POSTGRES_PORT:-5432}" -U "${POSTGRES_USER:-postgres}" -d "${POSTGRES_DB:-doc_intelligence_local_db}"; do
  echo "Postgres is unavailable, sleeping 2s"
  sleep 2
done
echo "Postgres is ready."

echo "Starting application..."

# If a command is provided (taskiq worker, etc.):
#   Skip migrations. The API owns them, which avoids races from several
#   processes running `alembic upgrade head` at once.
#
# If no command is provided (default API path):
#   Run migrations, then start uvicorn. Extra uvicorn flags (e.g. --reload)
#   can be passed through UVICORN_ARGS.
if [ $# -gt 0 ]; then
  exec "$@"
else
  echo "Running Alembic migrations..."
  alembic upgrade head
  # shellcheck disable=SC2086
  exec uvicorn app.main:app --host 0.0.0.0 --port 8000 ${UVICORN_ARGS:-}
fi
