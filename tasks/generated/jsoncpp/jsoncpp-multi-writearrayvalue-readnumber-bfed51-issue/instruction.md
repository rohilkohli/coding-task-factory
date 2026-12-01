# 2 regressions after the latest changes

After updating to the latest version of JsonCpp from this repository, I ran into 2 separate problems. They look unrelated, so I'm reporting them together.

## Problem 1: wrong output for a JSON comment document (StyledStreamWriter)

### Steps to reproduce

Running `jsontestrunner --json-writer StyledStreamWriter` on this JSON document gives the wrong result. (The runner parses the document, prints every value, writes the document back out with the writer and parses that again, as `test/runjsontests.py` does.)

```json
// Comment for array
[
   // Comment within array
   "one-element"
]
```

### What happens

```
Parsing failed
```

### What I expected

The runner should print:

```
// Comment for array
.=[]
// Comment within array
.[0]="one-element"
```

## Problem 2: wrong output for a JSON array document (BuiltStyledStreamWriter)

### Steps to reproduce

Running `jsontestrunner --json-writer BuiltStyledStreamWriter` on this JSON document gives the wrong result. (The runner parses the document, prints every value, writes the document back out with the writer and parses that again, as `test/runjsontests.py` does.)

```json
[1]
```

### What happens

```
Parsing failed
```

### What I expected

The runner should print:

```
.=[]
.[0]=1
```

---

The repository in `/app` is the JsonCpp library (source under `/app/src/lib_json`). These are independent defects in different parts of the library. Please find and fix every one of them; fixing only some is not enough. The project's tests that cover this behaviour are not included in your copy of the repository. Grading runs the project's full original test suite, including those tests, and every test that passes now must still pass. Do not modify the tests.

CMake is not installed; build and run the unit tests with:

```bash
mkdir -p /tmp/b && g++ -std=c++17 -O1 -Iinclude -Isrc/test_lib_json src/lib_json/*.cpp src/test_lib_json/{main,jsontest,fuzz}.cpp -o /tmp/b/jsoncpp_test && /tmp/b/jsoncpp_test
```

Data-driven tests: build `src/jsontestrunner/main.cpp` with the library as `/tmp/b/jsontestrunner` and run `python3 test/runjsontests.py /tmp/b/jsontestrunner test/data`.
