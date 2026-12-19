#!/usr/bin/env python3
"""Fails if a build file skips proofs or assumes axioms, or no module lists a proof, since a build would still pass."""

import ast
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

# Each of these weakens what a passing build means, whatever its value.
FORBIDDEN = {"axioms", "cc_deps", "rust_deps", "unproved", "unproved_tests"}
# These do so only if they are off.
REQUIRED_TRUE = {"proved", "proves_on_build"}


def problems(path):
    # Starlark's syntax is a subset of Python's.
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"), str(path))):
        if not isinstance(node, ast.Call):
            continue
        for argument in node.keywords:
            place = f"{path.relative_to(ROOT).as_posix()}:{argument.value.lineno}"
            if argument.arg is None:
                yield f"{place}: `**` can hide an attribute"
            elif argument.arg in FORBIDDEN:
                yield f"{place}: `{argument.arg}` isn't allowed"
            elif argument.arg in REQUIRED_TRUE:
                if not (isinstance(argument.value, ast.Constant) and argument.value.value is True):
                    yield f"{place}: `{argument.arg}` has to be True"


def unlisted(library):
    # Rattle finds Invariants.antt by itself, but any other file only where a module names it.
    listed = set(re.findall(r"^(?:pub )?mod (\w+)$", library.read_text(encoding="utf-8"), re.MULTILINE))
    for path in sorted(library.parent.glob("*.antt")):
        if path.stem not in listed | {"Invariants", "Lib"}:
            yield f"{path.relative_to(ROOT).as_posix()}: {library.name} doesn't list it, so nothing checks it"


def main():
    files = [
        path
        for pattern in ("BUILD", "BUILD.bazel", "*.bzl")
        for path in ROOT.rglob(pattern)
    ]
    if not files:
        sys.exit("found no build files")
    libraries = [path for folder in ("proofs", "specs") for path in ROOT.glob(f"*/{folder}/Lib.antt")]
    if not libraries:
        sys.exit("found no proofs")
    found = [problem for path in sorted(files) for problem in problems(path)]
    found += [problem for path in sorted(libraries) for problem in unlisted(path)]
    if found:
        sys.exit("\n".join(found))
    print(f"{len(files)} build files prove everything, and {len(libraries)} modules list every file")


if __name__ == "__main__":
    main()
