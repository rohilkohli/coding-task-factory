A defect has been introduced into `stringifyKeyNames` in `packages/zod/src/v4/core/json-schema-processors.ts` of the Zod library in `/app`. The project's tests that would have caught it have been removed. Your job is **not** to fix the defect, but to write a regression test that exposes it.

Create `/app/regression/regression.test.ts` (vitest) with one or more tests that:

1. **fail** on the current code, because of the defect, and
2. **pass** once `stringifyKeyNames` behaves correctly again.

Grading runs your test against the correct implementation, the current defective one, and 4 other plausible-but-wrong implementations of the same code that you cannot see. Your test earns credit only if it passes on the correct implementation, fails on the defective one, **and** fails on at least 75% of the wrong implementations. Pin down the intended behaviour precisely; assertions about the source text rather than behaviour will not meet the bar. Do not modify the library source, which is ignored for grading.

During grading your file is placed at `/app/packages/zod/src/v4/classic/tests/regression.test.ts`, next to the project's own tests, so import the library the way the tests in that directory do. For example, the test file whose tests were removed (`packages/zod/src/v4/classic/tests/to-json-schema.test.ts`) starts with:

```ts
import { Validator } from "@seriousme/openapi-schema-validator";
import { describe, expect, test, vi } from "vitest";
import * as z from "zod";
```

Grading checks behaviour only (type checking is off). To try it locally: `cp /app/regression/regression.test.ts /app/packages/zod/src/v4/classic/tests/regression.test.ts && cd /app && npx vitest run --project zod packages/zod/src/v4/classic/tests/regression.test.ts`.
