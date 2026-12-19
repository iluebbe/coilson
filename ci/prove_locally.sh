#!/bin/bash
# prove_locally.sh RATTLE [--report] runs verify.sh and refused.py on the last commit, on this machine, with the
# Rattle in the folder RATTLE (see install_toolchain.sh). --report shows the result at that commit on GitHub, which
# has to have it.
set -euo pipefail
rattle=$(realpath -m "${1:?usage: prove_locally.sh RATTLE [--report]}")
report=${2:-}
[ -z "$report" ] || [ "$report" = --report ] || { echo "error: unknown option $report" >&2; exit 2; }
cd "$(dirname "$0")/.."
commit=$(git rev-parse HEAD)
name=$(basename "$(git config remote.origin.url)" .git)
cache=${XDG_CACHE_HOME:-$HOME/.cache}/prove_locally
[ -z "$(git status --porcelain)" ] || echo "note: this checks $commit, without what isn't committed"

# In WSL this can be the one of Windows.
gh=$(command -v gh || command -v gh.exe || true)
tell() {
  [ "$report" ] || return 0
  "$gh" api --silent "repos/{owner}/{repo}/statuses/$commit" \
    -f context="proofs on a local machine" -f state="$1" -f description="$2"
}

# Only one at a time, also of other projects, since each can take 16 GiB of memory.
mkdir -p "$cache"
exec 9> "$cache/lock"
flock 9

# A copy of the commit, always in the same place, so that Bazel keeps what it has checked.
copy=$cache/$name
[ -d "$copy/.git" ] || git init --quiet "$copy"
git -C "$copy" fetch --quiet --depth 1 "file://$PWD" "$commit"
git -C "$copy" checkout --quiet --force --detach "$commit"
git -C "$copy" clean --quiet -ffdx

tell pending "running"
# The projects share what they check of Rattle's own library, which takes most of a first run.
if "$copy/ci/install_toolchain.sh" "$rattle" &&
  echo "common --disk_cache=$cache/bazel-disk" >> "$copy/user.bazelrc" &&
  nice -n 10 "$copy/ci/verify.sh" 9>&- &&
  nice -n 10 python3 "$copy/tests/refused.py" 9>&-; then
  tell success "verify.sh and refused.py passed"
  echo "$name ${commit:0:7} is proved and tested"
else
  tell failure "verify.sh or refused.py failed"
  echo "error: $name ${commit:0:7} failed" >&2
  exit 1
fi
