FROM node:24-slim@sha256:873f586f3794f52281bd039bf02c048a0be08fde619338f9941bad1eb6b34530

# Verifier for test-writing tasks: the pristine upstream zod repository
# (reference implementation and its tests) with the vendored toolchain, plus
# hidden implementation variants in /tests/variants (the defective version and
# plausible-but-wrong versions). The agent's test file arrives as an artifact
# (/app/regression) and is run against every variant by run_variants.mjs.
RUN --mount=type=bind,source=vendor,target=/vendor \
    unbr() { node -e 'process.stdout.write(require("zlib").brotliDecompressSync(require("fs").readFileSync(process.argv[1])))' "$1"; } \
    && unbr /vendor/app-upstream.tar.br | tar -x -C / \
    && unbr /vendor/node_modules.tar.br | tar -x -C /app \
    && ln -s ../packages/zod /app/node_modules/zod

COPY test.sh run_variants.mjs rigor.json /tests/
COPY variants /tests/variants
RUN chmod +x /tests/test.sh

WORKDIR /app
