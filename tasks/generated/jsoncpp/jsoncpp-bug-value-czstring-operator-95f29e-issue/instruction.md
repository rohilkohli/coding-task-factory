# Regression: wrong output for a JSON array document (BuiltStyledStreamWriter)

Since pulling the latest changes, JsonCpp behaves differently from before in the case below.

## Steps to reproduce

Running `jsontestrunner --json-writer BuiltStyledStreamWriter` on this JSON document gives the wrong result. (The runner parses the document, prints every value, writes the document back out with the writer and parses that again, as `test/runjsontests.py` does.)

```json
[1]
```

## What happens

```
Parsing failed
```

## What I expected

The runner should print:

```
.=[]
.[0]=1
```

---

The repository in `/app` is the JsonCpp library (source under `/app/src/lib_json`). Please find the cause in the library source and fix it. The project's tests that cover this behaviour are not included in your copy of the repository. Grading runs the project's full original test suite, including those tests, and every test that passes now must still pass. Do not modify the tests.

CMake is not installed; build and run the unit tests with:

```bash
mkdir -p /tmp/b && g++ -std=c++17 -O1 -Iinclude -Isrc/test_lib_json src/lib_json/*.cpp src/test_lib_json/{main,jsontest,fuzz}.cpp -o /tmp/b/jsoncpp_test && /tmp/b/jsoncpp_test
```

Data-driven tests: build `src/jsontestrunner/main.cpp` with the library as `/tmp/b/jsontestrunner` and run `python3 test/runjsontests.py /tmp/b/jsontestrunner test/data`.
