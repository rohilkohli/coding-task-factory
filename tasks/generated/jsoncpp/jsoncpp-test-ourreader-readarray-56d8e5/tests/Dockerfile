FROM python:3.12@sha256:9dd21fafb95870b99f9faa703a947d08feeb673048ad556e92ce503d0c086a95

# Verifier for test-writing tasks: the pristine upstream jsoncpp repository
# (reference implementation, headers and the jsontest harness) plus hidden
# implementation variants in /tests/variants (the defective version and
# plausible-but-wrong versions). The reference library and the jsontest
# harness are compiled once here; run_variants.py recompiles only the file a
# variant changes. The agent's test program arrives as an artifact
# (/app/regression) and is run against every variant.
RUN --mount=type=bind,source=vendor,target=/vendor \
    tar -xzf /vendor/app-upstream.tar.gz -C / \
    && mkdir -p /opt/ref \
    && cd /app \
    && for f in json_reader json_value json_writer; do \
         g++ -std=c++17 -O1 -Iinclude -c src/lib_json/$f.cpp -o /opt/ref/$f.o; done \
    && g++ -std=c++17 -O1 -Iinclude -Isrc/test_lib_json -c src/test_lib_json/jsontest.cpp -o /opt/ref/jsontest.o

COPY test.sh run_variants.py rigor.json /tests/
COPY variants /tests/variants
RUN chmod +x /tests/test.sh

WORKDIR /app
