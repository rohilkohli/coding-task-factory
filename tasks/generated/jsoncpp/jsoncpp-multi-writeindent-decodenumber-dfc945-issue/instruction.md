# 2 regressions after the latest changes

Several things broke in JsonCpp with the latest changes. I found 2 problems that look independent of each other.

## Problem 1: wrong output for a JSON comment document (StyledWriter)

### Steps to reproduce

Running `jsontestrunner --json-writer StyledWriter` on this JSON document gives the wrong result. (The runner parses the document, prints every value, writes the document back out with the writer and parses that again, as `test/runjsontests.py` does.)

```json
{
    "test":
    // Comment for array
    [
       // Comment within array
       { "a" : "aaa" }, // Comment for a
       { "b" : "bbb" }, // Comment for b
       { "c" : "ccc" } // Comment for c
    ]
}
```

### What happens

```
Parsing failed
```

### What I expected

The runner should print:

```
.={}
// Comment for array
.test=[]
// Comment within array
.test[0]={}
.test[0].a="aaa"
.test[1]={}
.test[1].b="bbb"
.test[2]={}
.test[2].c="ccc"
```

## Problem 2: wrong output for a JSON array document (BuiltStyledStreamWriter)

### Steps to reproduce

Running `jsontestrunner --json-writer BuiltStyledStreamWriter` on this JSON document gives the wrong result. (The runner parses the document, prints every value, writes the document back out with the writer and parses that again, as `test/runjsontests.py` does.)

```json
[1]
```

### What happens

```
Difference in input at line 2:
Expected: '.[0]=1'
Actual:   '.[0]=11'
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
