#!/bin/bash
# Grades the agent's /app/src with the pristine upstream test suite. Writes /logs/verifier/results.json and reward.json.
set -u
mkdir -p /logs/verifier
cd /app
# Integrity: plant canary tests that must fail
python3 /tests/integrity.py plant --family click
python3 /tests/integrity.py guard --family click -- python -m pytest -p no:cacheprovider -q -rA tests \
  -c /app/pyproject.toml --rootdir=/app --continue-on-collection-errors \
  --junitxml=/logs/verifier/junit.xml \
  > /logs/verifier/pytest.log 2>&1
python /tests/collect_results.py
python /tests/grade.py

# Per-defect partial credit (multi-bug tasks)
python3 /tests/partial_credit.py

# Integrity verdict: reward 0 if a canary passed or a test file changed
python3 /tests/integrity.py verdict --family click
