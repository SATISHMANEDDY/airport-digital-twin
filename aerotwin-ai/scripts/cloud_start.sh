#!/usr/bin/env bash
# Run on the approved EC2 host, from the extracted project root.
set -euo pipefail
compose=(docker compose -p aerotwin -f docker-compose.yml -f infrastructure/cloud-compose.yml)
"${compose[@]}" config --quiet
"${compose[@]}" build
"${compose[@]}" up -d --wait
"${compose[@]}" ps
