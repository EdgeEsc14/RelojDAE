#!/usr/bin/env bash
set -euo pipefail

MIGRATION_DIR="${MIGRATION_DIR:-$(dirname "$0")/migrations}"
PGHOST="${POSTGRES_HOST:-localhost}"
PGUSER="${POSTGRES_USER:-reloj_app}"
PGDATABASE="${POSTGRES_DB:-dae_reloj}"
export PGPASSWORD="${POSTGRES_PASSWORD}"

echo "Waiting for PostgreSQL at $PGHOST..."
until psql -h "$PGHOST" -U "$PGUSER" -d "$PGDATABASE" -c '\q' 2>/dev/null; do
    sleep 1
done
echo "PostgreSQL ready."

for f in $(ls "$MIGRATION_DIR"/*.sql | sort -V); do
    echo "  → $(basename "$f")"
    psql -h "$PGHOST" -U "$PGUSER" -d "$PGDATABASE" -v ON_ERROR_STOP=1 -f "$f"
done

echo "All migrations applied."
