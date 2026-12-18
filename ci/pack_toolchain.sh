#!/bin/bash
# pack_toolchain.sh COMPILER FILE.zst pins a compiler that was bootstrapped from RATTLE_REV. It writes its hash to
# toolchain/pin.env, packs it for install_toolchain.sh, and prints the command that publishes it.
set -euo pipefail
compiler=$(realpath "${1:?usage: pack_toolchain.sh COMPILER FILE.zst}")
packed=$(realpath -m "${2:?usage: pack_toolchain.sh COMPILER FILE.zst}")
cd "$(dirname "$0")/.."
source toolchain/pin.env

[ "$(basename "$packed")" = rattle.zst ] || { echo "error: the release needs the name rattle.zst" >&2; exit 1; }
hash=$(sha256sum < "$compiler" | cut -d ' ' -f 1)
zstd --quiet --force -19 --threads=0 "$compiler" -o "$packed"
[ "$(zstd --decompress --quiet --stdout "$packed" | sha256sum | cut -d ' ' -f 1)" = "$hash" ]
sed -i "s/^RATTLE_SHA256=.*/RATTLE_SHA256=$hash/" toolchain/pin.env

echo "packed $(stat --format %s "$compiler") bytes into $(stat --format %s "$packed"), $hash"
echo "gh release create $RATTLE_RELEASE '$packed' --title 'Rattle ${RATTLE_REV:0:7}' --notes 'The compiler, bootstrapped from $RATTLE_REV. SHA-256 $hash'"
