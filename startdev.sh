#!/usr/bin/env sh
# Starts the full local environment (API + web app). Same as `npm run dev`.
cd "$(dirname "$0")" || exit 1
if ! command -v node >/dev/null 2>&1; then
  echo "Node.js 18+ is required: https://nodejs.org/" >&2
  exit 1
fi
exec node scripts/dev.mjs "$@"
