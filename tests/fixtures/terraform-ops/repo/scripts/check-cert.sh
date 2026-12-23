#!/bin/sh
set -eu
openssl x509 -in "$1" -noout -serial -enddate -subject
