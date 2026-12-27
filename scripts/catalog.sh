#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
case "${1:-}" in
  start) exec docker compose up --build --wait --wait-timeout 60 ;;
  mcp) exec docker compose exec -T core govapi-mcp --core-port 8765 ;;
  check) exec docker compose exec -T core python scripts/check_catalog.py ;;
  stop) exec docker compose down ;;
  *) echo "Usage: catalog.sh start|mcp|check|stop" >&2; exit 2 ;;
esac
