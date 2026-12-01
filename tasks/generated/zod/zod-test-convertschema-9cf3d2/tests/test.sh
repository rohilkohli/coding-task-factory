#!/bin/bash
# Grades the agent's regression test (/app/regression/regression.test.ts) by
# running it against the reference, the defective and the hidden wrong
# implementations. Writes /logs/verifier/results.json and reward.json.
set -u
mkdir -p /logs/verifier
node /tests/run_variants.mjs --test /app/regression/regression.test.ts \
  --variants /tests/variants --config /tests/rigor.json --out /logs/verifier
