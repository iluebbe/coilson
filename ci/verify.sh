#!/bin/bash
# Everything that has to pass. CASES sets how many random texts the last step tries.
set -euo pipefail
cd "$(dirname "$0")/.."
serde=${XDG_CACHE_HOME:-$HOME/.cache}/coilson-serde

python3 ci/check_policy.py
bazel build //...   # checks every proof
bazel test //...
cargo build --quiet --release --locked --manifest-path tests/serde/Cargo.toml --target-dir "$serde"
python3 tests/differential.py --cases "${CASES:-20000}" --serde "$serde/release/serde-oracle" \
  "$(bazel info bazel-bin)/cli/coilson_cli"
