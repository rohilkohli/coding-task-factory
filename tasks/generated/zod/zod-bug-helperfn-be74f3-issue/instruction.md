# Regression: superRefine adds issues

I think a recent change broke Zod: the example below used to work and now fails.

## Steps to reproduce

Here is a small vitest test that shows the problem (it belongs in `packages/zod/src/v4/core/tests/compile-differential.test.ts`, which defines any helpers it uses):

```ts
test("superRefine adds issues", () => {
  const schema = z.string().superRefine((val, ctx) => {
    if (!val.includes("@")) ctx.addIssue({ code: "custom", message: "missing @" });
  });
  differential(schema, ["a@b", "ab", 1]);
});
```

## What happens

```
AssertionError: fast path fell back on valid input "a@b": expected true to be false // Object.is equality
```

## What I expected

The test should pass, as it did before.

---

The repository in `/app` is the Zod library (source under `/app/packages/zod/src/v4/classic`, `/app/packages/zod/src/v4/core`, `/app/packages/zod/src/v4/mini`). Please find the cause in the library source and fix it. The project's tests that cover this behaviour are not included in your copy of the repository. Grading runs the project's full original test suite, including those tests, and every test that passes now must still pass. Do not modify the tests.

Run the test suite from `/app` with `npx vitest run --project zod`.
