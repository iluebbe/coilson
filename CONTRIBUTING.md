# Contributing

Bug reports, reviews of the specifications and patches are welcome. A specification that doesn't say what the standard says is the worst bug that this project can have, since the proofs can't find it.

```sh
ci/install_toolchain.sh ~/rattle                # once
ci/verify.sh                                    # proofs, unit tests and the comparison
python3 tests/refused.py                        # plants bugs that the proofs have to refuse
python3 tests/logic.py --bugs --serde PROGRAM   # needs no Rattle, only rustc
```

`PROGRAM` is what `cargo build --release --manifest-path tests/serde/Cargo.toml` builds.

- Don't weaken a contract, or strengthen a `requires`, to get a proof through. If a contract has to change, say so in the pull request.
- `unproved`, `axioms`, `proved = False` and foreign code aren't allowed. `ci/check_policy.py` refuses them.
- If you add a function, add its contract, a comparison in `tests/differential.py`, and a bug in `tests/bugs.py`.

By contributing you agree that your work is under the [Apache License 2.0](LICENSE).
