#!/bin/sh
# Fails if shared code imports a service.
if grep -rn '"example.com/parcelhub/services/' internal/; then
  echo "internal/ must not import from services/" >&2
  exit 1
fi
