#!/bin/bash
# Reference solution: the upstream tests for this behaviour, as one regression file
# (https://github.com/colinhacks/zod @ d40c329910436e528d3c26cb1b9179e05abebf05).
set -euo pipefail
mkdir -p /app/regression
cp /solution/files/regression/regression.test.ts /app/regression/regression.test.ts
