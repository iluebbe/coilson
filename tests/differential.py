#!/usr/bin/env python3
"""Compares the built program with Python's json, with serde_json and with the JSONTestSuite.

The proofs are about MIR, and the front end that writes MIR is trusted. So this tests the executable.
"""

import argparse
import decimal
import fractions
import itertools
import json
import math
import pathlib
import random
import re
import struct
import subprocess
import sys
import zipfile

REWRITE, NUMBER, FROM_FLOAT, FROM_SIGNED, FROM_UNSIGNED, GET = range(6)
NAMES = ["rewriting", "the number", "the float", "the signed integer", "the unsigned integer", "the member"]
NUMBER_GRAMMAR = re.compile(rb"-?(0|[1-9][0-9]*)(\.[0-9]+)?([eE][+-]?[0-9]+)?")
SUITE = pathlib.Path(__file__).resolve().parent / "json_test_suite.zip"
SPACES = ["", "", "", " ", "\n", "\t", "\r\n"]


class Digits(str):
    """A number's text."""


class Members(list):
    """An object's names and values, in order, with every name that occurs twice."""


def refuse(constant):
    raise ValueError(constant)  # Python takes NaN and Infinity.


def parsed(data):
    """The tree that Python reads, or None."""
    try:
        return (json.loads(
            data.decode("utf-8"),
            object_pairs_hook=Members,
            parse_int=Digits,
            parse_float=Digits,
            parse_constant=refuse,
        ),)
    except (ValueError, RecursionError):
        return None


def written(tree):
    if isinstance(tree, Digits):
        return str(tree)
    if isinstance(tree, Members):
        return "{" + ",".join(f"{written(name)}:{written(value)}" for name, value in tree) + "}"
    if isinstance(tree, list):
        return "[" + ",".join(map(written, tree)) + "]"
    return json.dumps(tree, ensure_ascii=False)


def packed(value):
    return b"\1" + value if value is not None else bytes(9)


def shortest(value):
    """The fewest digits that are read back as the float, and of those the nearest. Rattle takes the larger at a tie,
    and Python the even one."""
    digits = decimal.Decimal(repr(value)).normalize()
    larger = digits + decimal.Decimal((digits.is_signed(), (1,), digits.as_tuple().exponent))
    distance = lambda number: abs(fractions.Fraction(number) - fractions.Fraction(value))
    return larger if distance(larger) == distance(digits) and float(larger) == value else digits


def expected(operation, data):
    if operation == REWRITE:
        tree = parsed(data)
        try:
            return None if tree is None else written(tree[0]).encode("utf-8")
        except UnicodeEncodeError:
            return None  # Python takes half a surrogate pair.
    if operation == NUMBER:
        if not NUMBER_GRAMMAR.fullmatch(data):
            return None
        whole = int(data) if re.fullmatch(rb"-?[0-9]+", data) and len(data) < 30 else None
        signed = whole is not None and -(2**63) <= whole < 2**63
        unsigned = whole is not None and data[:1] != b"-" and whole < 2**64
        return (
            packed(struct.pack("<q", whole) if signed else None)
            + packed(struct.pack("<Q", whole) if unsigned else None)
            + packed(struct.pack("<d", float(data)))
        )
    if operation == FROM_SIGNED:
        return b"%d" % struct.unpack("<q", data)
    if operation == FROM_UNSIGNED:
        return b"%d" % struct.unpack("<Q", data)
    if operation == GET:
        name, text = data[1 : 1 + data[0]].decode("utf-8"), data[1 + data[0] :]
        tree = parsed(text)
        if tree is None or not isinstance(tree[0], Members) or name not in dict(tree[0]):
            return None
        return written(dict(tree[0])[name]).encode("utf-8")  # A dict keeps the last value of a name.
    (value,) = struct.unpack("<d", data)
    if not math.isfinite(value):
        return None
    return format(shortest(value), "f").encode()


# ---- Cases


def fixed_cases():
    """Every text of up to six tokens, and of up to four characters. Every one or two bytes in a string."""
    for size in range(7):
        for tokens in itertools.product([b"[", b"]", b"{", b"}", b",", b":", b'"a"', b"1"], repeat=size):
            yield REWRITE, b"".join(tokens)
    for size in range(5):
        for characters in itertools.product(b'[]{},:" \\01-.e+n', repeat=size):
            yield REWRITE, bytes(characters)
            if size < 4:
                yield REWRITE, b"[" + bytes(characters) + b"]"
                yield NUMBER, bytes(characters)
    for first in range(256):
        yield REWRITE, bytes([first])
        yield REWRITE, b'"' + bytes([first]) + b'"'
        yield REWRITE, b'"\\' + bytes([first]) + b'"'
        yield REWRITE, b'"\\u00' + bytes([first]) + b'0"'
        yield REWRITE, b'"\\u000' + bytes([first]) + b'"'
        for second in range(256):
            yield REWRITE, b'"' + bytes([first, second]) + b'"'
    for unit in range(0x10000):
        yield REWRITE, b'"\\u%04x"' % unit
    for high, low in itertools.product([0xD7FF, 0xD800, 0xDBFF, 0xDC00], [0xDBFF, 0xDC00, 0xDFFF, 0xE000]):
        yield REWRITE, b'"\\u%04X\\u%04x"' % (high, low)
    for whole in [2**63 - 1, 2**63, 2**63 + 1, 2**64 - 1, 2**64, 0]:
        yield NUMBER, b"%d" % whole
        yield NUMBER, b"-%d" % whole
    for value in [0.0, -0.0, 1.0, -1.5, 5e-324, 1e22, 1e23, sys.float_info.max, math.inf, -math.inf, math.nan]:
        yield FROM_FLOAT, struct.pack("<d", value)
    for value in [0, 1, -1, 9, 10, -10, 99, 100, 2**63 - 1, -(2**63)]:
        yield FROM_SIGNED, struct.pack("<q", value)
    for value in [0, 1, 9, 10, 99, 100, 2**63, 2**64 - 1]:
        yield FROM_UNSIGNED, struct.pack("<Q", value)
    for size in range(5):
        for names in itertools.product(["", "a", "b", "ab"], repeat=size):
            text = "{" + ",".join(f'"{name}":{at}' for at, name in enumerate(names)) + "}"
            for name in ["", "a", "b", "ab", "c"]:
                yield get(name, text)
    for text in ["null", "true", "1", '"a"', "[]", '["a"]', '[{"a":1}]', '{"b":{"a":1}}', '{"a":{"a":1}}', '{"\\u0061":1}']:
        yield get("a", text)


def get(name, text):
    name = name.encode("utf-8")
    return GET, bytes([len(name)]) + name + text.encode("utf-8")


def random_number(source):
    digits = lambda most: "".join(source.choices("0123456789", k=source.randint(1, most)))
    whole = source.choice(["0", source.choice("123456789") + digits(source.choice([2, 20]))])
    fraction = source.choice(["", "." + digits(source.choice([2, 20]))])
    power = source.choice(["", source.choice("eE") + source.choice(["", "+", "-"]) + digits(3)])
    return source.choice(["", "-"]) + whole + fraction + power


def random_string(source):
    parts = []
    for _ in range(source.choice([0, 1, 3, 12])):
        kind = source.randrange(6)
        if kind < 3:
            parts.append(source.choice("abc /'\x7f"))
        elif kind == 3:
            parts.append(source.choice(['\\"', "\\\\", "\\/", "\\b", "\\f", "\\n", "\\r", "\\t"]))
        else:
            character = chr(source.choice([source.randrange(0x80), source.randrange(0xD800), source.randrange(0xE000, 0x110000)]))
            if kind == 4 or character < " " or character in '"\\':
                units = character.encode("utf-16-be").hex()
                character = "".join("\\u" + units[i : i + 4] for i in range(0, len(units), 4))
            parts.append(character)
    return '"' + "".join(parts) + '"'


def random_json(source, depth):
    space = lambda: source.choice(SPACES)
    kind = source.randrange(6 if depth else 4)
    if kind == 0:
        text = source.choice(["null", "true", "false"])
    elif kind == 1:
        text = random_number(source)
    elif kind < 4:
        text = random_string(source)
    elif kind == 4:
        text = "[" + (",".join(random_json(source, depth - 1) for _ in range(source.randrange(5))) or space()) + "]"
    else:
        member = lambda: f"{space()}{random_string(source)}{space()}:{random_json(source, depth - 1)}"
        text = "{" + (",".join(member() for _ in range(source.randrange(5))) or space()) + "}"
    return space() + text + space()


def broken(source, text):
    """Changes, adds, removes or repeats a little. The result may still be valid."""
    text = bytearray(text)
    at = source.randrange(len(text) + 1)
    character = source.choice([source.randrange(256), source.choice(b'[]{},:"\\ 0123456789+-.eEtfnu')])
    change = source.randrange(4)
    if change == 0 and at < len(text):
        text[at] = character
    elif change == 1:
        text.insert(at, character)
    elif change == 2:
        del text[at : at + source.randrange(1, 4)]
    else:
        text[at:at] = text[at : at + source.randrange(1, 8)]
    return bytes(text)


def random_cases(source, count):
    for _ in range(count):
        text = random_json(source, source.randrange(6)).encode("utf-8")
        yield REWRITE, text
        yield REWRITE, broken(source, text)
        number = random_number(source).encode()
        yield NUMBER, number
        yield NUMBER, broken(source, number)
        yield FROM_FLOAT, source.randbytes(8)
        yield FROM_FLOAT, struct.pack("<d", source.randrange(10**6) / 10 ** source.randrange(6))
        yield FROM_SIGNED, struct.pack("<q", source.getrandbits(source.randrange(64)) * source.choice([1, -1]))
        yield FROM_UNSIGNED, struct.pack("<Q", source.getrandbits(source.randrange(65)))
        members = [f'"{source.choice("abc")}":{random_json(source, 1)}' for _ in range(source.randrange(6))]
        yield get(source.choice("abc"), "{" + ",".join(members) + "}")


# ---- Comparing


def answers(program, cases):
    sent = b"".join(struct.pack("<BI", operation, len(data)) + data for operation, data in cases)
    output = subprocess.run([program], input=sent, stdout=subprocess.PIPE, check=True).stdout
    found = []
    at = 0
    for _ in cases:
        if output[at] == 0:
            at += 1
            found.append(None)
            continue
        (size,) = struct.unpack_from("<I", output, at + 1)
        found.append(output[at + 5 : at + 5 + size])
        at += 5 + size
    if at != len(output):
        raise SystemExit(f"the program wrote {len(output) - at} bytes too many")
    return found


def loose(answer):
    """serde_json keeps the last of two members, and may write an exponent's sign and letter otherwise."""

    def shape(tree):
        if isinstance(tree, Digits):
            return ("number", tree.lower().replace("+", ""))
        if isinstance(tree, Members):
            return {name: shape(value) for name, value in tree}
        return list(map(shape, tree)) if isinstance(tree, list) else tree

    return None if answer is None else shape(parsed(answer)[0])


def differ(who, operation, data, answer, right):
    raise SystemExit(f"{NAMES[operation]} of {data[:500]!r}\n  gives {answer!r}\n  {who} gives {right!r}")


def compare(options, cases):
    found = answers(options.program, cases)
    for (operation, data), answer in zip(cases, found, strict=True):
        right = expected(operation, data)
        if answer != right:
            differ("Python", operation, data, answer, right)
    texts = [(case, answer) for case, answer in zip(cases, found) if case[0] == REWRITE]
    if options.serde:
        for ((operation, data), answer), right in zip(texts, answers(options.serde, [case for case, _ in texts]), strict=True):
            if answer != right and loose(answer) != loose(right):
                differ("serde_json", operation, data, answer, right)
    return len(cases)


def check_suite(program):
    """Its names begin with y for texts to take, n for texts to refuse, and i for either."""
    with zipfile.ZipFile(SUITE) as suite:
        files = [(name.rsplit("/", 1)[1], suite.read(name)) for name in suite.namelist() if name.endswith(".json")]
    for (name, data), answer in zip(files, answers(program, [(REWRITE, data) for _, data in files]), strict=True):
        if name[0] != "i" and (name[0] == "y") != (answer is not None):
            raise SystemExit(f"{name} gives {answer!r}")
    return len(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("program")
    parser.add_argument("--serde", help="the program in tests/serde, to compare with it too")
    parser.add_argument("--cases", type=int, default=20_000, help="random texts, each of which makes six cases")
    parser.add_argument("--seed", type=int, default=random.SystemRandom().randrange(2**32))
    options = parser.parse_args()
    print(f"seed {options.seed}", flush=True)

    print(f"{check_suite(options.program)} files of the JSONTestSuite pass", flush=True)
    total = compare(options, list(fixed_cases()))
    source = random.Random(options.seed)
    left = options.cases
    while left > 0:
        batch = min(left, 20_000)
        total += compare(options, list(random_cases(source, batch)))
        left -= batch
    print(f"{total} cases agree" + (", also with serde_json" if options.serde else ""))


if __name__ == "__main__":
    sys.exit(main())
