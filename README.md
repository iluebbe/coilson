# coilson

JSON from [RFC 8259](https://www.rfc-editor.org/rfc/rfc8259), written in [Rattle](https://github.com/anthropics/rattle), with contracts that say exactly which texts are read, and as what.

```rust
let json = coilson::read(b"{\"name\": \"coilson\", \"size\": 1.50}")?;
json.get("size");       // the number 1.50, with every digit
coilson::write(&json);  // {"name":"coilson","size":1.50}
```

> [!WARNING]
> **Rattle proves every contract here, but Rattle itself is an unaudited research preview with known holes.** Its front end is trusted and not verified, and these specifications have had no independent review.

| Function | Promises |
|---|---|
| `read` | The result is what [`specs/Read.antt`](coilson/specs/Read.antt) gives, and `None` for every other text. Each string in it is UTF-8 |
| `write` | The result is what [`specs/Write.antt`](coilson/specs/Write.antt) gives, and `read` there gives the same tree back, if its numbers are valid and it nests no deeper than 128 |
| `Number::new`, `Number::as_str` | A number for exactly the texts that are one, and its text |
| `as_i64`, `as_u64` | The integer that the text writes, and `None` exactly if it has a fraction or an exponent, or is out of range |
| `as_f64` | The nearest float, and at a tie the even one. It is infinite beyond the largest |
| `Number::from`, `Number::from_f64` | The integer's digits, and the fewest that are read back as the float, or `None` if it isn't finite. The result is always a valid number, so `write` and `read` give it back |
| `get` | The value of the [last member](coilson/specs/Find.antt) with this name, and `None` exactly if the tree is no object or has none |
| `clone` and `==` of `Json` | The same tree, and whether [two trees are the same](coilson/specs/Equal.antt) |

Every function of the library ends and doesn't panic, which Rattle proves too. It is as strict as the RFC, and where the RFC leaves a choice:

- **Numbers keep their text**, so none is rounded. `as_i64`, `as_u64` and `as_f64` convert them. `==` compares the texts, so `1.0` isn't `1`.
- **Objects keep their order and repeated names.** `get` takes the last of them. `==` compares the order too.
- **Strings are UTF-8.** Invalid bytes and half a surrogate pair, like `"\ud834"`, are refused.
- **Arrays and objects nest up to 128 deep**, so that a hostile text can't use up the stack. serde_json stops at 127.
- **A number is read whatever its size.** `1e400` is a number here, and `as_f64` makes it infinite. serde_json refuses that text.
- **A byte order mark is refused**, since RFC 8259 doesn't require taking one.

It gives a tree. It can't fill your own structs, as serde does.

## To do

- [x] Prove that the specifications fit together: `read (write x)` is `x` if its numbers are valid and it nests no deeper than 128 ([`read-write`](coilson/proofs/RoundTripLaws.antt)), and so for whatever was read ([`read-write-read`](coilson/proofs/FitsLaws.antt))
- [x] Prove the contracts of the code ([`Goals`](coilson/proofs/Goals.antt)), which promise that round trip too
- [x] Give `get`, `from_f64` and the conversions of `Number` contracts, and prove that what they make of integers and floats is a JSON number ([`MadeLaws`](coilson/proofs/MadeLaws.antt))
- [x] Plant the bugs of [`bugs.py`](tests/bugs.py), and require that the proofs refuse each ([`refused.py`](tests/refused.py))
- [ ] Say where in the text an error is

## Checks

`ci/verify.sh` runs the first four. GitHub [runs all five](.github/workflows/ci.yml) where its machine has enough memory for Rattle, and [`prove_locally.sh`](ci/prove_locally.sh) does on your own, and can show the result at the commit. [`logic.py`](tests/logic.py) needs no Rattle: it takes the contracts out, tests what is left as ordinary Rust, and plants bugs that the tests have to find.

1. [`check_policy.py`](ci/check_policy.py) refuses build files that skip proofs, assume axioms or call foreign code, and proofs that nothing checks.
2. `bazel build //...` checks the proofs.
3. `bazel test //...` runs the RFC's examples.
4. [`differential.py`](tests/differential.py) runs the executable on the [JSONTestSuite](https://github.com/nst/JSONTestSuite), and compares it with Python's `json` and with `serde_json`. The proofs don't replace this, since Rattle's front end is trusted and not verified.
5. [`refused.py`](tests/refused.py) plants bugs in the source, and fails unless the proofs refuse each. `prove_locally.sh` and GitHub run it after the others, in their own copy, since it changes files.

## Using it

Rattle itself has no package registry. Copy the folder `coilson/` to your own Bazel workspace, and add `//coilson` to the `deps` of your crate. The build then checks the proofs on your side too.

## Building

You need x86-64 Linux with AVX2 and 16 GiB of memory, and Cargo for the comparison with `serde_json`.

```sh
ci/install_toolchain.sh ~/rattle   # gets Rattle, its compiler and Bazel, and writes user.bazelrc
ci/verify.sh
```

Rattle has no releases yet, so the compiler is [our build](https://github.com/iluebbe/coilback/releases/tag/toolchain-3237c14) of the commit in [`toolchain/pin.env`](toolchain/pin.env), which also has its hash. To trust nobody, [bootstrap it](https://github.com/anthropics/rattle/blob/main/rattle/README.md#building-from-source) yourself, in hours and with 32 GiB of memory, put it in `~/rattle/rattle/build/rattle`, and write its hash there.

## License

[Apache License 2.0](LICENSE), the same as Rattle. [`NOTICE`](NOTICE) says whose work this is. This project isn't by Anthropic. `tests/json_test_suite.zip` holds `test_parsing` of the JSONTestSuite at commit `1ef36fa`, under its own MIT license.
