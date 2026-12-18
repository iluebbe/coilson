"""Bugs that the tests have to find, and later the proofs: a file, what it has once, and what to put there."""

BUGS = [
    ("read.rt", "low < 0xDC00", "low < 0xDBFF"),
    ("read.rt", "high > 0xDBFF", "high > 0xDBFE"),
    ("read.rt", "(high - 0xD800) * 0x400", "(high - 0xD800) * 0x200"),
    ("read.rt", "*byte < 32 ", "*byte < 31 "),
    ("read.rt", "byte < 103", "byte < 104"),
    ("read.rt", " && *byte != b'\\r'", ""),
    ("read.rt", "        b'/' => '/',\n", ""),
    ("read.rt", "skip_space(rest).is_empty()", "skip_space(rest).len() < 2"),
    ("read.rt", "[b'}', rest @ ..] => return", "[b'}' | b']', rest @ ..] => return"),
    ("read.rt", "[b']', rest @ ..] => return", "[b'}' | b']', rest @ ..] => return"),
    ("number.rt", "[b'0', rest @ ..] => Some(rest)", "[b'0', b'0', rest @ ..] => Some(rest)"),
    ("number.rt", "rest.len() < text.len()", "rest.len() <= text.len()"),
    ("number.rt", "b'+' | b'-'", "b'-'"),
    ("number.rt", "*byte > b'9'", "*byte > b'8'"),
    ("write.rt", "byte >= 32", "byte >= 31"),
    ("write.rt", "value + 87", "value + 55"),
    ("write.rt", "                put_string(name.as_str(), text);\n                text.push(b':');", "                put_string(name.as_str(), text);\n                text.push(b',');"),
]
