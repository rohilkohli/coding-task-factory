A defect has been introduced into `StyledStreamWriter::unindent` in `src/lib_json/json_writer.cpp` of the JsonCpp library in `/app`. The project's tests that would have caught it have been removed. Your job is **not** to fix the defect, but to write a regression test that exposes it.

Create `/app/regression/regression.cpp`: a small C++ program whose `main()` exits with status 0 when the behaviour is correct, and with a non-zero status (or by crashing or aborting) when the defect is present. In other words, it should:

1. **fail** on the current code, because of the defect, and
2. **pass** once `StyledStreamWriter::unindent` behaves correctly again.

Grading runs your test against the correct implementation, the current defective one, and 3 other plausible-but-wrong implementations of the same code that you cannot see. Your test earns credit only if it passes on the correct implementation, fails on the defective one, **and** fails on at least 75% of the wrong implementations. Pin down the intended behaviour precisely; assertions about the source text rather than behaviour will not meet the bar. Do not modify the library source, which is ignored for grading.

You can write plain checks in `main()`, or use the project's own test harness (`src/test_lib_json/jsontest.h`) the way `src/test_lib_json/main.cpp` does; near its top it defines the `local_` registry and the `JSONTEST_FIXTURE_LOCAL` macro, and its `main()` runs every registered test. The program is compiled with `src/test_lib_json/jsontest.cpp` and the library, and run from a scratch directory. To try it from `/app`:

```bash
g++ -std=c++17 -Iinclude -Isrc/test_lib_json regression/regression.cpp src/test_lib_json/jsontest.cpp src/lib_json/*.cpp -o /tmp/regression && /tmp/regression
```
