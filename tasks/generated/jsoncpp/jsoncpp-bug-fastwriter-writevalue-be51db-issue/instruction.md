# Regression: FastWriter: enable yamlcompatibility

After updating to the latest version of JsonCpp from this repository, something that used to work no longer does.

## Steps to reproduce

Here is a small test case for the project's own test harness (`src/test_lib_json/main.cpp`) that shows the problem:

```cpp
JSONTEST_FIXTURE_LOCAL(FastWriterTest, enableYAMLCompatibility) {
  Json::FastWriter writer;
  Json::Value root;
  root["hello"] = "world";

  JSONTEST_ASSERT(writer.write(root) == "{\"hello\":\"world\"}\n");

  writer.enableYAMLCompatibility();
  JSONTEST_ASSERT(writer.write(root) == "{\"hello\": \"world\"}\n");
}
```

## What happens

```
writer.write(root) == "{\"hello\":\"world\"}\n"
writer.write(root) == "{\"hello\": \"world\"}\n"
```

## What I expected

The `Expected` value above, as before.

---

The repository in `/app` is the JsonCpp library (source under `/app/src/lib_json`). Please find the cause in the library source and fix it. The project's tests that cover this behaviour are not included in your copy of the repository. Grading runs the project's full original test suite, including those tests, and every test that passes now must still pass. Do not modify the tests.

CMake is not installed; build and run the unit tests with:

```bash
mkdir -p /tmp/b && g++ -std=c++17 -O1 -Iinclude -Isrc/test_lib_json src/lib_json/*.cpp src/test_lib_json/{main,jsontest,fuzz}.cpp -o /tmp/b/jsoncpp_test && /tmp/b/jsoncpp_test
```

Data-driven tests: build `src/jsontestrunner/main.cpp` with the library as `/tmp/b/jsontestrunner` and run `python3 test/runjsontests.py /tmp/b/jsontestrunner test/data`.
