#!/bin/sh
set -eu
: "${1:?ticket number required}"
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 \
  -c "DELETE FROM intake WHERE received_at < now() - interval '10 years'"
