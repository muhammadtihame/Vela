#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

if [[ -f ".venv/bin/activate" ]]; then
  source .venv/bin/activate
fi

if [[ "${1:-}" == "--backend-only" ]]; then
  PYTHONPATH=backend pytest -c backend/pyproject.toml tests -v
  exit 0
fi

echo "==> Running backend tests..."
PYTHONPATH=backend pytest -c backend/pyproject.toml tests -v

echo "==> Typechecking shared types & mobile..."
npm run typecheck:types
npm run typecheck:mobile

echo "==> Running mobile unit tests..."
npm run test:mobile
