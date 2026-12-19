#!/bin/bash
# install_toolchain.sh FOLDER puts Rattle at the pinned commit in FOLDER, outside this repository,
# takes the compiler from our release unless it is there, checks its hash, and writes user.bazelrc.
set -euo pipefail
folder=$(realpath -m "${1:?usage: install_toolchain.sh FOLDER}")
cd "$(dirname "$0")/.."
source toolchain/pin.env

if [ -z "$RATTLE_SHA256" ]; then
  echo "error: toolchain/pin.env has no RATTLE_SHA256, so there is no compiler to trust yet" >&2
  exit 1
fi

mkdir -p "$folder"
[ -d "$folder/.git" ] || git -C "$folder" init --quiet
if [ "$(git -C "$folder" rev-parse --quiet --verify HEAD)" != "$RATTLE_REV" ]; then
  git -C "$folder" fetch --quiet --depth 1 https://github.com/anthropics/rattle.git "$RATTLE_REV"
  git -C "$folder" checkout --quiet --detach FETCH_HEAD
fi

compiler=$folder/rattle/build/rattle
if [ ! -e "$compiler" ]; then
  mkdir -p "$(dirname "$compiler")"
  curl --fail --silent --show-error --location "$RATTLE_URL" | zstd --decompress --quiet > "$compiler.new"
  echo "$RATTLE_SHA256  $compiler.new" | sha256sum --check --quiet
  chmod +x "$compiler.new"
  mv "$compiler.new" "$compiler"
fi
echo "$RATTLE_SHA256  $compiler" | sha256sum --check --quiet

if ! command -v bazel > /dev/null; then
  mkdir -p "$folder/bin"
  curl --fail --silent --show-error --location --output "$folder/bin/bazel.new" "$BAZELISK_URL"
  echo "$BAZELISK_SHA256  $folder/bin/bazel.new" | sha256sum --check --quiet
  chmod +x "$folder/bin/bazel.new"
  mv "$folder/bin/bazel.new" "$folder/bin/bazel"
  if [ "${GITHUB_PATH:-}" ]; then echo "$folder/bin" >> "$GITHUB_PATH"; else echo "Add $folder/bin to your PATH."; fi
fi

echo "common --override_module=rattle=$folder/rattle" > user.bazelrc
