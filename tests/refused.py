#!/usr/bin/env python3
"""Plants each bug of bugs.py in the source, and fails unless the proofs refuse it.

Run it from a copy that has a user.bazelrc, since it changes the files in place. It puts them back after each bug.
"""

import pathlib
import subprocess
import sys

from bugs import BUGS

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCE = ROOT / "coilson/src"
# What Rattle says when a proof is missing, or one in proofs/ no longer fits. Any other failure, such as a type error
# in the source, would prove nothing here.
REFUSALS = ("has goals that its tactic doesn't prove", "--> coilson/proofs/")


def proofs():
    """Whether the proofs pass, and what was printed."""
    run = subprocess.run(
        ["bazel", "run", "--noshow_progress", "//coilson:coilson.dev"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return run.returncode == 0, run.stdout + run.stderr


def main():
    passed, output = proofs()
    if not passed:
        sys.exit(f"the proofs fail even without a bug\n{output}")

    missed = []
    for name, old, new in BUGS:
        path = SOURCE / name
        source = path.read_bytes()
        if source.count(old.encode()) != 1:
            sys.exit(f"{name} doesn't have this once: {old}")
        try:
            path.write_bytes(source.replace(old.encode(), new.encode()))
            passed, output = proofs()
        finally:
            path.write_bytes(source)
        if passed:
            missed.append(f"{name}: {old} -> {new}")
        elif not any(refusal in output for refusal in REFUSALS):
            sys.exit(f"{name}: {new}: failed for another reason\n{output}")
        print(f"{'MISSED ' if passed else 'refused'} {name}: {old.strip()} -> {new.strip()}", flush=True)

    if missed:
        sys.exit(f"the proofs let {len(missed)} of {len(BUGS)} bugs through")
    print(f"the proofs refuse all {len(BUGS)} bugs")


if __name__ == "__main__":
    main()
