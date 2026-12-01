# 3 regressions after the latest changes

Several things broke in JsonCpp with the latest changes. I found 3 problems that look independent of each other.

## Problem 1: wrong output for a JSON comment document (StyledStreamWriter)

### Steps to reproduce

Running `jsontestrunner --json-writer StyledStreamWriter` on this JSON document gives the wrong result. (The runner parses the document, prints every value, writes the document back out with the writer and parses that again, as `test/runjsontests.py` does.)

```json
{
   /* C-style comment

    C-style-2 comment */
   "c-test" : {
      "a" : 1,
      /* Internal comment c-style */
      "b" : 2
   },
   // C++-style comment
   "cpp-test" : {
      // Multiline comment cpp-style
      // Second line
      "c" : 3,
      // Comment before double
      "d" : 4.1,
      // Comment before string
      "e" : "e-string",
      // Comment before true
      "f" : true,
      // Comment before false
      "g" : false,
      // Comment before null
      "h" : null
   }
}
```

### What happens

```
Parsing failed:
Test results: 57 passed, 12 failed.
```

### What I expected

The runner should print:

```
.={}
/* C-style comment

    C-style-2 comment */
.c-test={}
.c-test.a=1
/* Internal comment c-style */
.c-test.b=2
// C++-style comment
.cpp-test={}
// Multiline comment cpp-style
// Second line
.cpp-test.c=3
// Comment before double
.cpp-test.d=4.1
// Comment before string
.cpp-test.e="e-string"
// Comment before true
.cpp-test.f=true
// Comment before false
.cpp-test.g=false
// Comment before null
.cpp-test.h=null
```

## Problem 2: Value: strings

### Steps to reproduce

Here is a small test case for the project's own test harness (`src/test_lib_json/main.cpp`) that shows the problem:

```cpp
JSONTEST_FIXTURE_LOCAL(ValueTest, strings) {
  JSONTEST_ASSERT_EQUAL(Json::stringValue, string1_.type());

  IsCheck checks;
  checks.isString_ = true;
  JSONTEST_ASSERT_PRED(checkIs(emptyString_, checks));
  JSONTEST_ASSERT_PRED(checkIs(string_, checks));
  JSONTEST_ASSERT_PRED(checkIs(string1_, checks));

  // Empty string okay
  JSONTEST_ASSERT(emptyString_.isConvertibleTo(Json::nullValue));

  // Non-empty string not okay
  JSONTEST_ASSERT(!string1_.isConvertibleTo(Json::nullValue));

  // Always okay
  JSONTEST_ASSERT(string1_.isConvertibleTo(Json::stringValue));

  // Never okay
  JSONTEST_ASSERT(!string1_.isConvertibleTo(Json::objectValue));
  JSONTEST_ASSERT(!string1_.isConvertibleTo(Json::arrayValue));
  JSONTEST_ASSERT(!string1_.isConvertibleTo(Json::intValue));
  JSONTEST_ASSERT(!string1_.isConvertibleTo(Json::uintValue));
  JSONTEST_ASSERT(!string1_.isConvertibleTo(Json::realValue));

  JSONTEST_ASSERT_STRING_EQUAL("a", string1_.asString());
  JSONTEST_ASSERT_STRING_EQUAL("a", string1_.asCString());
}
```

### What happens

```
src/test_lib_json/jsontest.cpp(244): Unexpected exception caught:
  Value is not convertible to double.
```

### What I expected

The `Expected` value above, as before.

## Problem 3: wrong output for a JSON array document (BuiltStyledStreamWriter)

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
