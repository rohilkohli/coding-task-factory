#!/bin/bash
# Reference solution: the upstream tests for this behaviour, as one regression file
# (https://github.com/open-source-parsers/jsoncpp @ 93acc7b155048f1a66c43235cc205519f1e7a6ea).
set -euo pipefail
mkdir -p /app/regression
cp /solution/files/regression/regression.cpp /app/regression/regression.cpp
