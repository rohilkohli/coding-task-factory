In the JsonCpp library in `/app`, the implementation of `BuiltStyledStreamWriter::writeValue` in `src/lib_json/json_writer.cpp` has been removed. Its body is now a stub that fails with "not implemented". Re-implement it so it behaves the way the rest of the codebase and its documentation expect.

Current signature and documentation:

```cpp
void BuiltStyledStreamWriter::writeValue(Value const& value) { ... }
```

## Expected behaviour

- **Example.** In an object with a null in `emptyValue` and the text `"null"` in `null`, emit the JSON token `null` for the first field and the quoted string `"null"` for the second.
- **Edge case.** A 3-byte string containing `hi` followed by a NUL byte must be written as `"hi\u0000"`.

The project's test suite exercises this code. These tests currently fail:

- `data/legacy_test_array_01.json [BuiltStyledStreamWriter]`
- `data/legacy_test_array_02.json [BuiltStyledStreamWriter]`
- `data/legacy_test_array_03.json [BuiltStyledStreamWriter]`
- `data/legacy_test_array_04.json [BuiltStyledStreamWriter]`
- `data/legacy_test_array_05.json [BuiltStyledStreamWriter]`
- ... and 71 more

Make them pass without modifying any tests, and keep the rest of the test suite passing.

CMake is not installed; build and run the unit tests with:

```bash
mkdir -p /tmp/b && g++ -std=c++17 -O1 -Iinclude -Isrc/test_lib_json src/lib_json/*.cpp src/test_lib_json/{main,jsontest,fuzz}.cpp -o /tmp/b/jsoncpp_test && /tmp/b/jsoncpp_test
```

Data-driven tests: build `src/jsontestrunner/main.cpp` with the library as `/tmp/b/jsontestrunner` and run `python3 test/runjsontests.py /tmp/b/jsontestrunner test/data`.
