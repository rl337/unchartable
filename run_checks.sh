#!/bin/sh
set -eu
cd "$(dirname "$0")"
exec python scripts/run_checks.py
