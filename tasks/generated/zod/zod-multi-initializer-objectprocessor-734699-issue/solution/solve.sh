#!/bin/bash
# Reference solution: the pristine upstream file(s)
# (https://github.com/colinhacks/zod @ d40c329910436e528d3c26cb1b9179e05abebf05).
set -euo pipefail
cp /solution/files/packages/zod/src/v4/classic/errors.ts /app/packages/zod/src/v4/classic/errors.ts
cp /solution/files/packages/zod/src/v4/core/json-schema-processors.ts /app/packages/zod/src/v4/core/json-schema-processors.ts
