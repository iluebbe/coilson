# coilson

JSON from [RFC 8259](https://www.rfc-editor.org/rfc/rfc8259), written in [Rattle](https://github.com/anthropics/rattle), with contracts that say exactly which texts are read, and as what.

```rust
let json = coilson::read(b"{\"name\": \"coilson\", \"size\": 1.50}")?;
json.get("size");       // the number 1.50, with every digit
coilson::write(&json);  // {"name":"coilson","size":1.50}
```

> [!WARNING]
> **No code here is proved, and Rattle hasn't checked any of it yet.** The code is only tested, as ordinary Rust. What is proved is about the specifications, and was checked by AnTT alone, with a stand-in for the types that Rattle generates. Rattle itself is an unaudited research preview with known holes.

| Function | Is to promise |
|---|---|
| `read` | The result is what [`specs/Read.antt`](coilson/specs/Read.antt) gives, and `None` for every other text |
| `write` | The result is what [`specs/Write.antt`](coilson/specs/Write.antt) gives |
| Both | `read (write x)` gives `x` back, if it nests no deeper than 128 |

None of them panics. It is as strict as the RFC, and where the RFC leaves a choice:

- **Numbers keep their text**, so none is rounded. `as_i64`, `as_u64` and `as_f64` convert them.
- **Objects keep their order and repeated names.** `get` takes the last of them.
- **Strings are UTF-8.** Invalid bytes and half a surrogate pair, like `"\ud834"`, are refused.
- **Arrays and objects nest up to 128 deep**, so that a hostile text can't use up the stack.

It gives a tree. It can't fill your own structs, as serde does.

## To do

- [x] Prove that the specifications fit together: `read (write x)` is `x` if its numbers are valid and it nests no deeper than 128 ([`read-write`](coilson/proofs/RoundTripLaws.antt)), and so for whatever was read ([`read-write-read`](coilson/proofs/FitsLaws.antt))
- [ ] Build it with Rattle
- [ ] Prove the contracts
- [ ] Carry that over to the code, once its contracts are proved
- [ ] Give `get`, `from_f64` and the conversions of `Number` contracts
- [ ] Say where in the text an error is
- [ ] Pin the compiler's hash in [`toolchain/pin.env`](toolchain/pin.env) and publish it as a release, with [`pack_toolchain.sh`](ci/pack_toolchain.sh). Until then no proof is checked.

## Checks

`ci/verify.sh` runs them all. GitHub's machines are too small for Rattle while this repository is private, so [`prove_locally.sh`](ci/prove_locally.sh) runs it on your own, and can show the result at the commit. [`logic.py`](tests/logic.py) needs no Rattle: it takes the contracts out, tests what is left as ordinary Rust, and plants bugs that the tests have to find.

1. [`check_policy.py`](ci/check_policy.py) refuses build files that skip proofs, assume axioms or call foreign code.
2. `bazel build //...` checks the proofs.
3. `bazel test //...` runs the RFC's examples.
4. [`differential.py`](tests/differential.py) runs the executable on the [JSONTestSuite](https://github.com/nst/JSONTestSuite), and compares it with Python's `json` and with `serde_json`. The proofs don't replace this, since Rattle's front end is trusted and not verified.

## Building

You need x86-64 Linux with AVX2 and 16 GiB of memory, Rattle at the commit in `toolchain/pin.env`, and Cargo for the comparison with `serde_json`. Once that file has the compiler's hash:

```sh
ci/install_toolchain.sh ~/rattle   # writes user.bazelrc
ci/verify.sh
```

Without a release, [bootstrap the compiler](https://github.com/anthropics/rattle/blob/main/rattle/README.md#building-from-source) first, which takes hours and 32 GiB of memory.

## License

[Apache License 2.0](LICENSE), the same as Rattle. `tests/json_test_suite.zip` holds `test_parsing` of the JSONTestSuite at commit `1ef36fa`, under its own MIT license.
