#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

if [ ! -f .env ]; then
    cp .env.example .env
    chmod 600 .env
    echo "Created .env from .env.example. Edit placeholder values, then rerun this script." >&2
    exit 1
fi

docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
