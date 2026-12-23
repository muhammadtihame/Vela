#!/usr/bin/env bash
set -euo pipefail

echo "==> Setting up Vela workspace..."
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e "./backend[dev]"

echo "==> Installing Node workspace dependencies..."
npm install
npm run build:types

echo "==> Done. Copy .env.example to .env and configure provider keys."
