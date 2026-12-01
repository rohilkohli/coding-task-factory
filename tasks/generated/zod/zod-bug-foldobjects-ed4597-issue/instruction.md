# Regression: intersection folding a catchall constrains the sibling's keys too

I think a recent change broke Zod: the example below used to work and now fails.

## Steps to reproduce

Here is a small vitest test that shows the problem (it belongs in `packages/zod/src/v4/classic/tests/to-json-schema.test.ts`, which defines any helpers it uses):

```ts
test("a catchall constrains the sibling's keys too", () => {
  // The catchall member does not declare `b`, so its `additionalProperties` is what it demands of `b`. Folding `b` into `properties` has to carry that demand across, or the key would escape it.
  const schema = z
    .object({ a: z.string() })
    .catchall(z.number())
    .and(z.object({ b: z.string() }));
  expect(body(schema)).toEqual({
    type: "object",
    properties: { a: { type: "string" }, b: { allOf: [{ type: "number" }, { type: "string" }] } },
    required: ["a", "b"],
    additionalProperties: { type: "number" },
  });
});
```

## What happens

```
AssertionError: expected { type: 'object', …(2) } to deeply equal { type: 'object', …(3) }
```

## What I expected

The test should pass, as it did before.

---

The repository in `/app` is the Zod library (source under `/app/packages/zod/src/v4/classic`, `/app/packages/zod/src/v4/core`, `/app/packages/zod/src/v4/mini`). Please find the cause in the library source and fix it. The project's tests that cover this behaviour are not included in your copy of the repository. Grading runs the project's full original test suite, including those tests, and every test that passes now must still pass. Do not modify the tests.

Run the test suite from `/app` with `npx vitest run --project zod`.
