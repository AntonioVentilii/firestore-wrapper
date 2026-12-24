#!/usr/bin/env bash
# The duplication part of the quality gate, run by ci.yml and by hand before a pull request. The threshold is in .jscpd.json.
set -euo pipefail

npx --yes jscpd@5.4.2 .
