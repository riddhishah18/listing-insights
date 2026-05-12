#!/usr/bin/env sh
set -eu

apt-get update
apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    libpq-dev
rm -rf /var/lib/apt/lists/*

pip install --no-cache-dir uv
