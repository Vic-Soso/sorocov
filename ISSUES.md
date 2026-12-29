# Issues

70 scoped issues, grouped by module and tagged **trivial** / **medium** / **high** by implementation effort, not importance.

Every issue says what is true today (naming real files and functions in this repository), what to change, and how a reviewer knows it is done.

**All of them are filed as [GitHub issues](https://github.com/sorocov-labs/sorocov/issues) with the same numbers.** This file is the readable index; claiming, assignment and discussion happen on GitHub. Read [CONTRIBUTING.md](CONTRIBUTING.md) first.

## Where to start

New here? These are small and have an obvious finished state: [#1](https://github.com/sorocov-labs/sorocov/issues/1), [#2](https://github.com/sorocov-labs/sorocov/issues/2), [#3](https://github.com/sorocov-labs/sorocov/issues/3), [#13](https://github.com/sorocov-labs/sorocov/issues/13), [#14](https://github.com/sorocov-labs/sorocov/issues/14), [#25](https://github.com/sorocov-labs/sorocov/issues/25), [#26](https://github.com/sorocov-labs/sorocov/issues/26), [#37](https://github.com/sorocov-labs/sorocov/issues/37), [#38](https://github.com/sorocov-labs/sorocov/issues/38), [#49](https://github.com/sorocov-labs/sorocov/issues/49), [#50](https://github.com/sorocov-labs/sorocov/issues/50), [#59](https://github.com/sorocov-labs/sorocov/issues/59), [#60](https://github.com/sorocov-labs/sorocov/issues/60).

Biggest impact: **#39** (coverage for JS/TS integration tests on a local network), **#16** (branch coverage) and **#4** (`sorocov run`, one command).

| Module | Issues | trivial | medium | high |
|---|---|---|---|---|
| Module 1 — Core & CLI (`src/main.rs, src/lib.rs`) | 1–12 | 5 | 5 | 2 |
| Module 2 — Instrumentation (`src/instrument.rs`) | 13–24 | 3 | 6 | 3 |
| Module 3 — Source lines & map (`src/dwarf.rs, src/map.rs`) | 25–36 | 4 | 6 | 2 |
| Module 4 — Collection (`src/host_patch/, new event sources`) | 37–48 | 3 | 6 | 3 |
| Module 5 — Report (`src/report.rs`) | 49–58 | 3 | 6 | 1 |
| Module 6 — DX, CI & docs (`docs/, examples/, action.yml, .github/`) | 59–70 | 4 | 7 | 1 |

## Module 1 — Core & CLI

Paths: `src/main.rs, src/lib.rs` · label `module:core`

### trivial

- **[#1](https://github.com/sorocov-labs/sorocov/issues/1) Print the instrumented probe count per function with `instrument --verbose`** (enhancement · good first issue). `sorocov instrument` prints one line: total probes, functions and sizes (`main.rs`, `Cmd::Instrument`). When a contract's coverage looks odd there's no quick way to see which functions got probes.
- **[#2](https://github.com/sorocov-labs/sorocov/issues/2) Exit 2, not 1, for usage and input errors** (bug · good first issue). Every error goes through `anyhow` out of `main`, which exits 1. A missing WASM file, a bad map and `--fail-under` not being met all look the same to a CI script.
- **[#3](https://github.com/sorocov-labs/sorocov/issues/3) Generate shell completions** (enhancement · good first issue). There's no tab completion for the subcommands and flags defined in `src/main.rs`.
- **[#7](https://github.com/sorocov-labs/sorocov/issues/7) Accept several WASM files in one `instrument` call** (enhancement). `instrument` takes one path, so a workspace with three contracts needs three invocations (and the action loops in bash).
- **[#11](https://github.com/sorocov-labs/sorocov/issues/11) Print sorocov's supported soroban-env-host range in `--version`** (enhancement). `host_patch.rs` says the patch anchor is the same in soroban-env-host 22 to 30, but users can only find that in the source.

### medium

- **[#4](https://github.com/sorocov-labs/sorocov/issues/4) `sorocov run`: build, instrument, test and report in one command** (enhancement). The README needs four commands, and the contract package name has to be turned into a WASM file name by hand (`-` becomes `_`). `action.yml` repeats the same logic in bash.
- **[#5](https://github.com/sorocov-labs/sorocov/issues/5) Check the coverage profile before building** (enhancement). If `[profile.coverage]` is missing, `cargo build --profile coverage` fails with a cargo error that doesn't mention sorocov, and if it has `opt-level = "z"` the coverage is silently less precise (docs/limitations.md).
- **[#6](https://github.com/sorocov-labs/sorocov/issues/6) Restore an instrumented WASM with `sorocov uninstrument`** (enhancement). `instrument` overwrites the input by default so `contractimport!` picks it up. Afterwards the coverage build is instrumented until it is rebuilt, which surprises people who reuse it.
- **[#8](https://github.com/sorocov-labs/sorocov/issues/8) Show progress and timing for `sorocov test`** (enhancement). `sorocov test` prints cargo's output and then `recorded coverage events in …`. Whether the host patch was reused or rebuilt, and how many events were recorded, isn't shown.
- **[#12](https://github.com/sorocov-labs/sorocov/issues/12) Warn when the tests didn't load the instrumented WASM** (enhancement). If a test imports a different path than the one instrumented, `report` prints `no counter events` but nothing explains why. It's the most likely first-run mistake.

### high

- **[#9](https://github.com/sorocov-labs/sorocov/issues/9) Publish documented library API on docs.rs** (enhancement). `src/lib.rs` exposes `instrument`, `report`, `map` and `host_patch`, but most items have no rustdoc and there's no crate-level example. sorocov-web and other tools want to call the library directly.
- **[#10](https://github.com/sorocov-labs/sorocov/issues/10) Read options from `sorocov.toml`** (enhancement). Contracts, test arguments, flush mode and `--fail-under` are all flags. A repository that always uses the same set repeats them in scripts and in the action.

## Module 2 — Instrumentation

Paths: `src/instrument.rs` · label `module:instrument`

### trivial

- **[#13](https://github.com/sorocov-labs/sorocov/issues/13) Refuse modules that already import a function under sorocov's names with another type** (enhancement · good first issue). `HostImports::find_or_add` reuses an existing `v._`, `v.6` or `x.1` import by name without checking its type. A module whose import has a different signature would produce an invalid WASM.
- **[#14](https://github.com/sorocov-labs/sorocov/issues/14) Name the counter globals and the flush wrappers** (enhancement · good first issue). `build_flush` names `__sorocov_flush`, but the counter globals and export wrappers in `wrap_exports` are anonymous, so `wasm-tools print` output is hard to read when debugging.
- **[#21](https://github.com/sorocov-labs/sorocov/issues/21) Report the extra size and instruction cost of instrumentation** (enhancement). `instrument` prints the file size before and after, but the size after is also smaller because debug sections are stripped, so it hides the real overhead.

### medium

- **[#15](https://github.com/sorocov-labs/sorocov/issues/15) Probe fewer blocks: don't split after calls to functions that always return** (enhancement). `plan_seq` starts a new probe after every `call`, because the callee might trap. In the example that gives 823 probes for 33 source lines, and every probe costs four instructions.
- **[#16](https://github.com/sorocov-labs/sorocov/issues/16) Branch coverage: count both sides of every `if` and `br_if`** (enhancement). Probes record which blocks ran, but the report only shows lines. A line like `if next > limit {` is covered when either side runs, so an untested branch on one line is invisible.
- **[#18](https://github.com/sorocov-labs/sorocov/issues/18) Keep the `name` section after instrumenting** (bug). walrus may drop or rewrite the `name` section depending on `ModuleConfig`. Without it, stack traces from failed tests on the instrumented build show `func123` instead of Rust names.
- **[#19](https://github.com/sorocov-labs/sorocov/issues/19) Flush before host calls that commonly fail, without the cost of `--flush calls`** (enhancement). In `exit` mode, a call that fails inside a host function (`require_auth`, a missing storage key) reports nothing (docs/limitations.md). `--flush calls` fixes that but flushes before every host call.
- **[#22](https://github.com/sorocov-labs/sorocov/issues/22) Validate the instrumented module before writing it** (enhancement). If a bug in `insert_probe` or `wrap_exports` produced an invalid module, it would only show up later as an obscure host error in a test.
- **[#24](https://github.com/sorocov-labs/sorocov/issues/24) Record which export each probe can be reached from** (enhancement). The map knows each probe's function but not which contract entry points reach it, so the report can't say `set_limit was never called`.

### high

- **[#17](https://github.com/sorocov-labs/sorocov/issues/17) Hit counts instead of bits** (enhancement). Each probe is one bit, so the report can say a line ran but not how often. Hot loops and rarely hit paths look the same.
- **[#20](https://github.com/sorocov-labs/sorocov/issues/20) Exclude dependency code from probing** (enhancement). Probes are added to every function, including soroban-sdk and core library code that the report later hides. They cost instructions and events for nothing.
- **[#23](https://github.com/sorocov-labs/sorocov/issues/23) Support contracts built for `wasm32-unknown-unknown` with older SDKs** (enhancement). The examples use soroban-sdk 30 and `wasm32v1-none`. Contracts on soroban-sdk 21–22 are often built for `wasm32-unknown-unknown`, which can contain features (bulk memory, reference types) that walrus emits differently.

## Module 3 — Source lines & map

Paths: `src/dwarf.rs, src/map.rs` · label `module:lines`

### trivial

- **[#25](https://github.com/sorocov-labs/sorocov/issues/25) Make source paths relative to the workspace** (enhancement · good first issue). The map stores absolute paths from DWARF (`/Users/…/counter/src/lib.rs`), so lcov files from CI don't match paths in the repository for Codecov, and maps aren't portable.
- **[#26](https://github.com/sorocov-labs/sorocov/issues/26) Handle Windows paths in DWARF** (bug · good first issue). `report::is_dependency` looks for `/.cargo/registry/` and other forward-slash patterns. A contract built on Windows has backslash paths, so dependency lines leak into the report.
- **[#29](https://github.com/sorocov-labs/sorocov/issues/29) Demangle function names in the map** (enhancement). `map.functions` holds whatever walrus read from the name section, which can be mangled Rust symbols.
- **[#34](https://github.com/sorocov-labs/sorocov/issues/34) Skip lines with no code of their own** (enhancement). Some DWARF rows point at a function's opening line or a closing `}` with only prologue/epilogue instructions. They show up as covered or missed lines that aren't really statements.

### medium

- **[#27](https://github.com/sorocov-labs/sorocov/issues/27) Map inlined code to the caller's line too** (enhancement). `LineTable::lookup` uses `find_location`, which returns the innermost (inlined) location. A helper inlined into `increment` covers the helper's lines but never the call site in `increment`.
- **[#28](https://github.com/sorocov-labs/sorocov/issues/28) Record function line ranges for lcov `FN`/`FNDA` records** (enhancement). lcov supports function coverage (`FN:<line>,<name>`), but the map has function names without lines, so the report can't emit it.
- **[#30](https://github.com/sorocov-labs/sorocov/issues/30) Version and validate the coverage map on load** (enhancement). `main.rs` checks `map.sorocov == MAP_VERSION`, but nothing checks that probe line indexes are in range or that `words` matches the probe count. A hand-edited or truncated map panics in `report::line_coverage`.
- **[#32](https://github.com/sorocov-labs/sorocov/issues/32) Embed source file hashes in the map** (enhancement). If the source changes after the coverage build, a report silently maps counters onto the wrong lines.
- **[#33](https://github.com/sorocov-labs/sorocov/issues/33) Support split DWARF and external debug files** (enhancement). `LineTable::new` reads `.debug_*` custom sections from the same file. Some build setups strip debug info into a separate file, which today gives `no DWARF line tables`.
- **[#36](https://github.com/sorocov-labs/sorocov/issues/36) Write the map in a compact binary form for large contracts** (enhancement). `serde_json::to_string_pretty` writes one entry per probe with line arrays; for large contracts the map can reach megabytes, which matters for sorocov-web uploads.

### high

- **[#31](https://github.com/sorocov-labs/sorocov/issues/31) Column-level spans for partially covered lines** (enhancement). A line like `let x = if a { 1 } else { 2 };` is fully covered when either branch runs. DWARF line rows also carry columns.
- **[#35](https://github.com/sorocov-labs/sorocov/issues/35) Map coverage back to the contract spec's functions** (enhancement). The map knows WASM function names, not contract entry points as users see them (the `contractspecv0` section).

## Module 4 — Collection

Paths: `src/host_patch/, new event sources` · label `module:collect`

### trivial

- **[#37](https://github.com/sorocov-labs/sorocov/issues/37) Restore `Cargo.lock` when `sorocov test` is interrupted** (bug · good first issue). `run_tests` restores `Cargo.lock` after `cargo test` returns, but Ctrl-C kills sorocov too and the lock file is left pointing at the patched host.
- **[#38](https://github.com/sorocov-labs/sorocov/issues/38) Keep the events of each test in a separate file** (enhancement · good first issue). All tests append to one `events.jsonl`, so the report can't say which test covered what.
- **[#45](https://github.com/sorocov-labs/sorocov/issues/45) Pass `--locked` and other cargo flags through cleanly** (enhancement). `run_tests` builds the cargo command itself and appends user arguments after `--config`. Flags like `--locked` conflict with the lock file change, and the error doesn't explain why.

### medium

- **[#39](https://github.com/sorocov-labs/sorocov/issues/39) Collect events from a local network for JS/TS integration tests** (enhancement). Integration tests that deploy to `stellar/quickstart` and call the contract from JavaScript never go through the patched host, so they report nothing.
- **[#41](https://github.com/sorocov-labs/sorocov/issues/41) Support soroban-env-host versions outside 22–30 with a fallback anchor** (enhancement). `patch_source` fails if the anchor text changes. A new host release could break every user until sorocov is updated.
- **[#42](https://github.com/sorocov-labs/sorocov/issues/42) Handle workspaces where Cargo.lock lives above the test package** (bug). `run_tests` reads `Cargo.lock` from `--workspace`. Running it from a member crate directory fails with `reading …/Cargo.lock`.
- **[#43](https://github.com/sorocov-labs/sorocov/issues/43) Avoid re-copying the host when the registry copy is unchanged** (enhancement). `prepare_patched_host` reuses the copy only if the marker matches the sorocov version. A sorocov upgrade re-copies and rebuilds soroban-env-host, which takes minutes.
- **[#46](https://github.com/sorocov-labs/sorocov/issues/46) Read events from `cargo nextest` runs** (enhancement). Many projects run tests with `cargo nextest`, which runs each test in its own process. The patched host still works, but `sorocov test` only calls `cargo test`.
- **[#48](https://github.com/sorocov-labs/sorocov/issues/48) Write `events.jsonl` atomically and dedupe identical events** (enhancement). A long test suite appends one line per call, so `events.jsonl` can grow to many megabytes of identical words.

### high

- **[#40](https://github.com/sorocov-labs/sorocov/issues/40) Collect events from failed transactions on a network** (enhancement). `getEvents` only returns events from successful transactions, so a failed integration call reports nothing (the same gap the host patch closes for unit tests).
- **[#44](https://github.com/sorocov-labs/sorocov/issues/44) Collect without patching the host on SDKs that expose an event hook** (enhancement). Patching the host works but is heavy: a second build of soroban-env-host and its dependents. If soroban-sdk adds a public way to observe events before they are cleared, sorocov should use it.
- **[#47](https://github.com/sorocov-labs/sorocov/issues/47) Cross-contract coverage: record events from contracts called by the one under test** (enhancement). If contract A calls contract B and both are instrumented, B's events appear under its own module id, but only if the test loads the instrumented B. The flow for this isn't documented or tested.

## Module 5 — Report

Paths: `src/report.rs` · label `module:report`

### trivial

- **[#49](https://github.com/sorocov-labs/sorocov/issues/49) Add `--format json`** (enhancement · good first issue). Only `summary` and `lcov` exist (`report::LineCoverage`). sorocov-web and scripts need structured output with totals per file and function.
- **[#50](https://github.com/sorocov-labs/sorocov/issues/50) Sort the summary by coverage and show a totals table** (enhancement · good first issue). `LineCoverage::summary` lists files alphabetically. In a workspace with many files the least covered ones get lost.
- **[#56](https://github.com/sorocov-labs/sorocov/issues/56) `--fail-under` per file** (enhancement). `--fail-under` checks the total. A team may want every contract file above a threshold.

### medium

- **[#51](https://github.com/sorocov-labs/sorocov/issues/51) Markdown report for pull request comments** (enhancement). The action writes the plain summary into a code block in the job summary. A table with per-file percentages and links reads much better in a PR.
- **[#52](https://github.com/sorocov-labs/sorocov/issues/52) Show uncovered source lines, not just numbers** (enhancement). `not covered: 33, 51-55, 57-58` makes you open the file to see what that is.
- **[#53](https://github.com/sorocov-labs/sorocov/issues/53) Emit lcov `FN`/`FNDA` function records** (enhancement). The lcov output has only line records, so Codecov and editors don't show function coverage.
- **[#54](https://github.com/sorocov-labs/sorocov/issues/54) Cobertura XML output for GitLab and Azure** (enhancement). lcov covers Codecov and Coveralls, but GitLab merge request coverage and Azure Pipelines expect Cobertura XML.
- **[#55](https://github.com/sorocov-labs/sorocov/issues/55) Branch coverage in lcov and the summary** (enhancement). Once the map records branches (#16), the report should show them.
- **[#58](https://github.com/sorocov-labs/sorocov/issues/58) Per-entry-point coverage** (enhancement). Users think in contract functions. `set_limit was never called` is clearer than a list of lines.

### high

- **[#57](https://github.com/sorocov-labs/sorocov/issues/57) Show which tests covered each line** (enhancement). With test names in events (#38), the report can answer `which test covers this line?`.

## Module 6 — DX, CI & docs

Paths: `docs/, examples/, action.yml, .github/` · label `module:dx`

### trivial

- **[#59](https://github.com/sorocov-labs/sorocov/issues/59) Write docs/build-profile.md** (documentation · good first issue). `instrument` tells users to read `docs/build-profile.md` when a WASM has no line tables, but the file doesn't exist yet.
- **[#60](https://github.com/sorocov-labs/sorocov/issues/60) Add a troubleshooting page** (documentation · good first issue). Common first-run problems (no events, `soroban-sdk requires stellar-cli`, missing `wasm32v1-none`, tests importing the release build) are only explained across the README and the source.
- **[#65](https://github.com/sorocov-labs/sorocov/issues/65) Add a `sorocov` badge and screenshot to the README** (enhancement). The README is text only.
- **[#68](https://github.com/sorocov-labs/sorocov/issues/68) Add a reading order to CONTRIBUTING** (enhancement). New contributors ask which crates to read first. CONTRIBUTING has the module map but no reading order.

### medium

- **[#61](https://github.com/sorocov-labs/sorocov/issues/61) Publish the docs as an mdBook on GitHub Pages** (enhancement). The docs are Markdown files in `docs/` with no index or navigation.
- **[#62](https://github.com/sorocov-labs/sorocov/issues/62) Release binaries for Linux, macOS and Windows** (enhancement). Users install with `cargo install`, which compiles walrus and gimli, and the action builds sorocov from source on every run.
- **[#63](https://github.com/sorocov-labs/sorocov/issues/63) Codecov upload example** (enhancement). The action writes `lcov.info`, but the docs don't show how to send it to Codecov or show coverage in PRs.
- **[#64](https://github.com/sorocov-labs/sorocov/issues/64) Example: merge native and WASM coverage** (enhancement). Most projects already run `cargo llvm-cov` for native tests. They want one number covering both.
- **[#66](https://github.com/sorocov-labs/sorocov/issues/66) Test the instrumented example on Windows and macOS in CI** (enhancement). The `example` job runs on Linux only. `host_patch` uses `HOME`/`USERPROFILE` and copies files; path handling on Windows isn't exercised end to end.
- **[#69](https://github.com/sorocov-labs/sorocov/issues/69) Dependabot for cargo and GitHub Actions** (enhancement). Workflows pin actions by SHA and dependencies are locked, but nothing proposes updates.
- **[#70](https://github.com/sorocov-labs/sorocov/issues/70) Benchmark the instrumentation overhead** (enhancement). Nobody knows how much slower instrumented tests run, which decides whether projects run coverage on every PR.

### high

- **[#67](https://github.com/sorocov-labs/sorocov/issues/67) A larger real-world example: token contract with WASM tests** (enhancement). The counter example is small. Wider coverage of instrumentation (loops, cross-contract calls, storage maps, events) needs a bigger contract.
