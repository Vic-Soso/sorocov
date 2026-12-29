# Changelog

All notable changes to sorocov are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- `sorocov instrument`: adds a counter bit to every basic block of a Soroban contract and an exported `__sorocov_flush` that reports the bits as a `("sorocov", module_id)` contract event, without touching linear memory. Flushes on return, before `unreachable` and before `fail_with_error`; `--flush calls` also flushes before every host call.
- Coverage map (`<wasm>.sorocov.json`, version 1): source lines per probe, read from the original build's DWARF line tables.
- `sorocov test`: runs `cargo test` against a patched copy of the locked `soroban-env-host` that saves sorocov events to `target/sorocov/events.jsonl` before the host clears them, so every call counts, failed ones included. Restores `Cargo.lock`.
- `sorocov report`: merges events from `events.jsonl` and `test_snapshots`, and prints a per-file summary with uncovered line ranges, or writes lcov. `--fail-under` sets a minimum.
- Example workspace (`examples/`): a counter contract and tests that only run its WASM.
