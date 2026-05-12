#!/usr/bin/env sh
set -eu

state_dir="${DEPLOY_STATE_DIR:-/app/.deploy-state}"
sync_marker="${state_dir}/ygl-sync-complete"

is_truthy() {
    case "${1:-}" in
        1|true|TRUE|yes|YES|on|ON) return 0 ;;
        *) return 1 ;;
    esac
}

manage() {
    uv run python manage.py "$@"
}

wait_for_db() {
    attempts="${DATABASE_WAIT_ATTEMPTS:-30}"
    delay="${DATABASE_WAIT_SECONDS:-2}"

    i=1
    while [ "$i" -le "$attempts" ]; do
        if uv run python - <<'PY'
import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "listing_insights.settings")

import django
from django.db import connections

django.setup()
connections["default"].ensure_connection()
PY
        then
            return 0
        fi

        echo "Database unavailable, retrying in ${delay}s (${i}/${attempts})..."
        i=$((i + 1))
        sleep "$delay"
    done

    echo "Database did not become available after ${attempts} attempts." >&2
    return 1
}

mkdir -p "$state_dir"

if is_truthy "${RUN_MIGRATIONS_ON_START:-0}"; then
    wait_for_db
    manage migrate --noinput
fi

if is_truthy "${RUN_COLLECTSTATIC_ON_START:-0}"; then
    manage collectstatic --noinput
fi

if is_truthy "${RUN_YGL_SYNC_ON_START:-0}"; then
    wait_for_db
    if [ -f "$sync_marker" ]; then
        echo "Skipping one-time YGL sync; marker exists at ${sync_marker}."
    else
        manage sync_ygl
        date -u +"%Y-%m-%dT%H:%M:%SZ" > "$sync_marker"
    fi
fi

exec "$@"
