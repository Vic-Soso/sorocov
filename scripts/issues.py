#!/usr/bin/env python3
"""Single source for the issue backlog: renders ISSUES.md and the GitHub issues.

    python3 -B scripts/issues.py md   > ISSUES.md
    python3 -B scripts/issues.py json > issues.json   (used to file them)

GitHub number = position in ISSUES + FIRST - 1. Inside issue text, `#@N`
refers to the Nth entry and is rendered as its GitHub number.
"""
import json
import re
import sys

REPO = "https://github.com/sorocov-labs/sorocov"
FIRST = 1

MODULES = [
    ("core", "Module 1 — Core & CLI", "src/main.rs, src/lib.rs"),
    ("instrument", "Module 2 — Instrumentation", "src/instrument.rs"),
    ("lines", "Module 3 — Source lines & map", "src/dwarf.rs, src/map.rs"),
    ("collect", "Module 4 — Collection", "src/host_patch/, new event sources"),
    ("report", "Module 5 — Report", "src/report.rs"),
    ("dx", "Module 6 — DX, CI & docs", "docs/, examples/, action.yml, .github/"),
]

GOOD_FIRST = {1, 2, 3, 13, 14, 25, 26, 37, 38, 49, 50, 59, 60}

# (module, effort, type, title, problem, change, done_when)
ISSUES = [
    # ---------------- core ----------------
    ("core", "trivial", "enhancement", "Print the instrumented probe count per function with `instrument --verbose`",
     "`sorocov instrument` prints one line: total probes, functions and sizes (`main.rs`, `Cmd::Instrument`). When a contract's coverage looks odd there's no quick way to see which functions got probes.",
     "Add `-v/--verbose`. After instrumenting, print each entry of `map.functions` with its probe count (count `map.probes` by `function`), largest first.",
     "`sorocov instrument -v` on the example lists `increment` and `set_limit` with non-zero counts; without `-v` the output is unchanged. Test in `tests/cli.rs`."),
    ("core", "trivial", "bug", "Exit 2, not 1, for usage and input errors",
     "Every error goes through `anyhow` out of `main`, which exits 1. A missing WASM file, a bad map and `--fail-under` not being met all look the same to a CI script.",
     "Exit 2 for unreadable inputs and invalid arguments, and keep exit 1 for `--fail-under` and a failed `cargo test`. Document the codes in `docs/cli.md` (create it).",
     "A test runs `report --map missing.json` and asserts exit 2, and one with an unmet `--fail-under` asserts exit 1."),
    ("core", "trivial", "enhancement", "Generate shell completions",
     "There's no tab completion for the subcommands and flags defined in `src/main.rs`.",
     "Add `sorocov completions <bash|zsh|fish|powershell>` using `clap_complete`. Document it in the README.",
     "Each shell produces non-empty output; test in `tests/cli.rs`."),
    ("core", "medium", "enhancement", "`sorocov run`: build, instrument, test and report in one command",
     "The README needs four commands, and the contract package name has to be turned into a WASM file name by hand (`-` becomes `_`). `action.yml` repeats the same logic in bash.",
     "Add `sorocov run -p <contract>... [-- cargo test args]` that runs `cargo build --profile coverage --target wasm32v1-none`, instruments each WASM in place, calls `host_patch::run_tests`, and prints the summary. Set `STELLAR_CLI_VERSION` if it's unset. Reuse the existing functions; don't shell out to `sorocov` itself.",
     "`sorocov run -p counter -- -p counter-tests` in `examples/` prints the same report as the four separate steps. Overlaps #@10 (config file)."),
    ("core", "medium", "enhancement", "Check the coverage profile before building",
     "If `[profile.coverage]` is missing, `cargo build --profile coverage` fails with a cargo error that doesn't mention sorocov, and if it has `opt-level = \"z\"` the coverage is silently less precise (docs/limitations.md).",
     "Add `sorocov doctor` that reads the workspace `Cargo.toml`, checks the profile exists with `debug` line tables, `strip = \"none\"` and `opt-level = 0`, and prints the snippet to add if not. `sorocov run` (#@4) calls the same check.",
     "`sorocov doctor` in `examples/` passes; in a temp workspace without the profile it prints the snippet and exits 1. Tests in `tests/cli.rs`."),
    ("core", "medium", "enhancement", "Restore an instrumented WASM with `sorocov uninstrument`",
     "`instrument` overwrites the input by default so `contractimport!` picks it up. Afterwards the coverage build is instrumented until it is rebuilt, which surprises people who reuse it.",
     "Before overwriting, copy the original to `<wasm>.orig`. Add `sorocov uninstrument <wasm>` that moves it back. Refuse to instrument when `<wasm>.orig` exists and the WASM already exports `__sorocov_flush`.",
     "Instrument, uninstrument, and the file is byte-for-byte the original again. Test in `tests/cli.rs`."),
    ("core", "trivial", "enhancement", "Accept several WASM files in one `instrument` call",
     "`instrument` takes one path, so a workspace with three contracts needs three invocations (and the action loops in bash).",
     "Accept `sorocov instrument a.wasm b.wasm c.wasm`. `-o` and `--map` are only allowed with a single input.",
     "Three inputs produce three instrumented files and three maps; `-o` with two inputs exits 2."),
    ("core", "medium", "enhancement", "Show progress and timing for `sorocov test`",
     "`sorocov test` prints cargo's output and then `recorded coverage events in …`. Whether the host patch was reused or rebuilt, and how many events were recorded, isn't shown.",
     "Print one line when the patched host is created or reused (`host_patch::prepare_patched_host` knows), and after the run print the number of recorded events and the number of contracts seen.",
     "Running `sorocov test` twice in `examples/` shows `created` then `reused`, and an event count. Test the counting helper as a unit test."),
    ("core", "high", "enhancement", "Publish documented library API on docs.rs",
     "`src/lib.rs` exposes `instrument`, `report`, `map` and `host_patch`, but most items have no rustdoc and there's no crate-level example. sorocov-web and other tools want to call the library directly.",
     "Document every public item, add a crate-level example that instruments a WASM and reads the map, and add `#![warn(missing_docs)]`. Make internal helpers private where nothing outside needs them.",
     "`RUSTDOCFLAGS=-Dmissing_docs cargo doc --no-deps` passes and the doc test compiles."),
    ("core", "high", "enhancement", "Read options from `sorocov.toml`",
     "Contracts, test arguments, flush mode and `--fail-under` are all flags. A repository that always uses the same set repeats them in scripts and in the action.",
     "Load `sorocov.toml` from the workspace if present (or `--config <path>`) with keys `contracts`, `test_args`, `flush`, `fail_under`, `exclude`. Flags override the file; unknown keys are an error. Document in `docs/configuration.md`.",
     "`sorocov run` with no arguments works in a workspace whose file names the contract. Tests cover override order and unknown keys. Overlaps #@4."),
    ("core", "trivial", "enhancement", "Print sorocov's supported soroban-env-host range in `--version`",
     "`host_patch.rs` says the patch anchor is the same in soroban-env-host 22 to 30, but users can only find that in the source.",
     "Add a `long_version` that prints `0.1.0 (patches soroban-env-host 22–30)`, using a constant next to `ANCHOR` in `src/host_patch/mod.rs`.",
     "`sorocov --version` shows the range; test in `tests/cli.rs`."),
    ("core", "medium", "enhancement", "Warn when the tests didn't load the instrumented WASM",
     "If a test imports a different path than the one instrumented, `report` prints `no counter events` but nothing explains why. It's the most likely first-run mistake.",
     "When `report` finds no events for a map, search `tests/` and `src/` in the workspace for `contractimport!` paths and list the WASM files they load next to the one that was instrumented.",
     "In a temp workspace whose test imports `release/x.wasm`, the warning names that path. Unit test of the search."),

    # ---------------- instrument ----------------
    ("instrument", "trivial", "enhancement", "Refuse modules that already import a function under sorocov's names with another type",
     "`HostImports::find_or_add` reuses an existing `v._`, `v.6` or `x.1` import by name without checking its type. A module whose import has a different signature would produce an invalid WASM.",
     "Check the existing import's type against `([], [i64])` / `([i64, i64], [i64])` and fail with a clear error if it differs.",
     "Unit test with a hand-built walrus module that imports `x.1` with a wrong type."),
    ("instrument", "trivial", "enhancement", "Name the counter globals and the flush wrappers",
     "`build_flush` names `__sorocov_flush`, but the counter globals and export wrappers in `wrap_exports` are anonymous, so `wasm-tools print` output is hard to read when debugging.",
     "Give globals `__sorocov_word_N` names and wrappers `__sorocov_wrap_<export>` through walrus's `name` fields.",
     "`wasm-tools print` on the instrumented example shows the names; the example report is unchanged."),
    ("instrument", "medium", "enhancement", "Probe fewer blocks: don't split after calls to functions that always return",
     "`plan_seq` starts a new probe after every `call`, because the callee might trap. In the example that gives 823 probes for 33 source lines, and every probe costs four instructions.",
     "Don't split after calls to imported host functions that can't trap in practice (`vec_new`, `obj_to_u64` and other conversions; list them from `env.json` and link it), and after calls to local functions that contain no `unreachable` and no host calls.",
     "The example's probe count drops by at least 25% and the report is unchanged. Unit test on a small module."),
    ("instrument", "medium", "enhancement", "Branch coverage: count both sides of every `if` and `br_if`",
     "Probes record which blocks ran, but the report only shows lines. A line like `if next > limit {` is covered when either side runs, so an untested branch on one line is invisible.",
     "Record, per conditional (`IfElse`, `BrIf`, `BrTable`), which probes are its outcomes, and store them in the map as `branches: [{line, outcomes: [probe…]}]`. Bump the map version. Module:report adds the output (#@55).",
     "The map for the example has a branch entry for line 38 with two outcomes. Coordinate with module:lines on the map format."),
    ("instrument", "high", "enhancement", "Hit counts instead of bits",
     "Each probe is one bit, so the report can say a line ran but not how often. Hot loops and rarely hit paths look the same.",
     "Add `--counts`: one `i32` global per probe that is incremented instead of OR-ed, flushed as one `U32` per probe. Keep bits as the default because they are 32 times smaller. Record the mode in the map.",
     "With `--counts`, lcov `DA:` lines carry real counts and the loop body in a new example test shows its iteration count."),
    ("instrument", "medium", "bug", "Keep the `name` section after instrumenting",
     "walrus may drop or rewrite the `name` section depending on `ModuleConfig`. Without it, stack traces from failed tests on the instrumented build show `func123` instead of Rust names.",
     "Check what `config.generate_name_section` does with the parsed names and make sure function names survive. Add the original names of any functions walrus renames.",
     "A test instruments the example and asserts the output still has a `name` section containing `increment`."),
    ("instrument", "medium", "enhancement", "Flush before host calls that commonly fail, without the cost of `--flush calls`",
     "In `exit` mode, a call that fails inside a host function (`require_auth`, a missing storage key) reports nothing (docs/limitations.md). `--flush calls` fixes that but flushes before every host call.",
     "Add `--flush auth`: flush before calls to the `require_auth*` and storage `get` host functions only. List their `env.json` names and link them in the PR.",
     "A new example test that calls `reset` without auth (expecting failure) shows lines 46-47 covered with `--flush auth` and not with `exit`."),
    ("instrument", "high", "enhancement", "Exclude dependency code from probing",
     "Probes are added to every function, including soroban-sdk and core library code that the report later hides. They cost instructions and events for nothing.",
     "Use the DWARF line info (module:lines) to find functions whose instructions all map to dependency paths (`report::is_dependency`), and skip them in `plan_seq`. Add `--probe-all` to keep the old behaviour.",
     "The example's probe count drops sharply and the report for `counter/src/lib.rs` is unchanged."),
    ("instrument", "trivial", "enhancement", "Report the extra size and instruction cost of instrumentation",
     "`instrument` prints the file size before and after, but the size after is also smaller because debug sections are stripped, so it hides the real overhead.",
     "Print the code section size before and after (from walrus or wasmparser), and the number of probe and flush instructions added.",
     "The example's output shows both sizes and the counts; documented in `docs/how-it-works.md`."),
    ("instrument", "medium", "enhancement", "Validate the instrumented module before writing it",
     "If a bug in `insert_probe` or `wrap_exports` produced an invalid module, it would only show up later as an obscure host error in a test.",
     "Run `wasmparser::Validator` with the features Soroban allows on the output before writing, and fail with the validation error.",
     "A unit test that instruments the example output passes validation; a deliberately broken module fails with a clear message."),
    ("instrument", "high", "enhancement", "Support contracts built for `wasm32-unknown-unknown` with older SDKs",
     "The examples use soroban-sdk 30 and `wasm32v1-none`. Contracts on soroban-sdk 21–22 are often built for `wasm32-unknown-unknown`, which can contain features (bulk memory, reference types) that walrus emits differently.",
     "Build the example contract with soroban-sdk 22 for `wasm32-unknown-unknown` in a second example, instrument it and run its tests. Fix whatever breaks.",
     "A second example workspace on soroban-sdk 22 reports correct coverage in CI. Coordinate with module:collect (host 22 patch)."),
    ("instrument", "medium", "enhancement", "Record which export each probe can be reached from",
     "The map knows each probe's function but not which contract entry points reach it, so the report can't say `set_limit was never called`.",
     "Build a call graph from walrus (`Call` instructions), and for each export record the probes reachable from its wrapper. Store `exports: {name: [probe…]}` in the map.",
     "The example map lists `set_limit` with its probes; module:report can use it (#@58)."),

    # ---------------- lines ----------------
    ("lines", "trivial", "enhancement", "Make source paths relative to the workspace",
     "The map stores absolute paths from DWARF (`/Users/…/counter/src/lib.rs`), so lcov files from CI don't match paths in the repository for Codecov, and maps aren't portable.",
     "Add `--strip-prefix <dir>` to `instrument` (default: the current directory) that turns paths under it into relative ones when building `files` in `instrument::instrument`.",
     "The example map stores `counter/src/lib.rs`. Unit test of the path helper."),
    ("lines", "trivial", "bug", "Handle Windows paths in DWARF",
     "`report::is_dependency` looks for `/.cargo/registry/` and other forward-slash patterns. A contract built on Windows has backslash paths, so dependency lines leak into the report.",
     "Normalise `\\` to `/` in `dwarf::LineTable::lookup` before storing paths, and test `is_dependency` with Windows-style paths.",
     "Unit tests with `C:\\Users\\x\\.cargo\\registry\\…` paths pass."),
    ("lines", "medium", "enhancement", "Map inlined code to the caller's line too",
     "`LineTable::lookup` uses `find_location`, which returns the innermost (inlined) location. A helper inlined into `increment` covers the helper's lines but never the call site in `increment`.",
     "Use `find_frames` and record the outermost frame that is not in a dependency as well as the innermost one, so both the helper body and the call site count.",
     "A new example helper function inlined into two entry points marks both call sites. Explain the choice in docs/how-it-works.md."),
    ("lines", "medium", "enhancement", "Record function line ranges for lcov `FN`/`FNDA` records",
     "lcov supports function coverage (`FN:<line>,<name>`), but the map has function names without lines, so the report can't emit it.",
     "From DWARF subprogram entries (`DW_TAG_subprogram`, `DW_AT_decl_line`), record each function's demangled name and first line in the map.",
     "The map for the example has `increment` with line 31. Module:report emits `FN` records (#@53)."),
    ("lines", "trivial", "enhancement", "Demangle function names in the map",
     "`map.functions` holds whatever walrus read from the name section, which can be mangled Rust symbols.",
     "Run names through `rustc-demangle` (already a walrus dependency) in `instrument::function_name`, without the hash suffix.",
     "The example map contains readable names such as `counter::Counter::increment`."),
    ("lines", "medium", "enhancement", "Version and validate the coverage map on load",
     "`main.rs` checks `map.sorocov == MAP_VERSION`, but nothing checks that probe line indexes are in range or that `words` matches the probe count. A hand-edited or truncated map panics in `report::line_coverage`.",
     "Add `CoverageMap::validate()` in `src/map.rs` that checks file and function indexes and `words == ceil(probes / 32)`, and call it when loading.",
     "Unit tests with an out-of-range file index and a wrong word count return errors, not panics."),
    ("lines", "high", "enhancement", "Column-level spans for partially covered lines",
     "A line like `let x = if a { 1 } else { 2 };` is fully covered when either branch runs. DWARF line rows also carry columns.",
     "Store `(file, line, column)` in probes, and add a `regions` view to the map that groups probes by line and column. Keep the line list for lcov.",
     "The example map carries columns; documented for sorocov-web, which can highlight partial lines."),
    ("lines", "medium", "enhancement", "Embed source file hashes in the map",
     "If the source changes after the coverage build, a report silently maps counters onto the wrong lines.",
     "At instrument time, hash each source file in `files` (when readable) and store the hash. At report time, warn when a file's current hash differs.",
     "Editing `counter/src/lib.rs` after instrumenting produces a warning naming the file."),
    ("lines", "medium", "enhancement", "Support split DWARF and external debug files",
     "`LineTable::new` reads `.debug_*` custom sections from the same file. Some build setups strip debug info into a separate file, which today gives `no DWARF line tables`.",
     "Add `instrument --debug-file <path>` that reads the line tables from another WASM or a `.dwp`-style file, and check that it matches the code (compare the code section size).",
     "A test that strips sections into a second file and passes `--debug-file` gets the same map."),
    ("lines", "trivial", "enhancement", "Skip lines with no code of their own",
     "Some DWARF rows point at a function's opening line or a closing `}` with only prologue/epilogue instructions. They show up as covered or missed lines that aren't really statements.",
     "Ignore rows marked `prologue_end`/`epilogue_begin` boundaries and line 0, and drop lines that only contain `}` when the source is readable. Document the rule.",
     "The example's `LF` doesn't count closing braces; the expected numbers in CI are updated in the same PR with an explanation."),
    ("lines", "high", "enhancement", "Map coverage back to the contract spec's functions",
     "The map knows WASM function names, not contract entry points as users see them (the `contractspecv0` section).",
     "Read `contractspecv0` from the original WASM (with `stellar-xdr`) and store the contract's function names and their export symbols in the map, so reports can talk about `increment` the contract function.",
     "The example map lists all five contract functions; module:report can show per-entry-point coverage."),
    ("lines", "medium", "enhancement", "Write the map in a compact binary form for large contracts",
     "`serde_json::to_string_pretty` writes one entry per probe with line arrays; for large contracts the map can reach megabytes, which matters for sorocov-web uploads.",
     "Keep JSON as the default but write it without pretty-printing, and add `--map-format cbor` behind a feature flag. The loader detects the format.",
     "A size comparison for the example is in the PR; both formats load to the same `CoverageMap`."),

    # ---------------- collect ----------------
    ("collect", "trivial", "bug", "Restore `Cargo.lock` when `sorocov test` is interrupted",
     "`run_tests` restores `Cargo.lock` after `cargo test` returns, but Ctrl-C kills sorocov too and the lock file is left pointing at the patched host.",
     "Install a Ctrl-C handler (the `ctrlc` crate) that restores the saved lock before exiting, or write the backup to `target/sorocov/Cargo.lock.orig` and restore it at the start of the next run.",
     "Manually interrupting a run leaves `Cargo.lock` unchanged, and the next run says it restored a backup."),
    ("collect", "trivial", "enhancement", "Keep the events of each test in a separate file",
     "All tests append to one `events.jsonl`, so the report can't say which test covered what.",
     "Have the patched host write `test` (the current thread name, which cargo sets to the test name) into each JSON line. Keep the line format backwards compatible.",
     "Lines in `events.jsonl` carry the test name; `report` ignores it until #@57 uses it."),
    ("collect", "medium", "enhancement", "Collect events from a local network for JS/TS integration tests",
     "Integration tests that deploy to `stellar/quickstart` and call the contract from JavaScript never go through the patched host, so they report nothing.",
     "Add `sorocov collect --rpc <url> --start-ledger N [--contract C…]` that pages through `getEvents` for contract events with the `sorocov` topic and writes `events.jsonl`. Document deploying the instrumented WASM.",
     "A CI job starts quickstart, deploys the instrumented example, calls it with stellar-cli, and the report shows the lines it hit. Overlaps #@40."),
    ("collect", "high", "enhancement", "Collect events from failed transactions on a network",
     "`getEvents` only returns events from successful transactions, so a failed integration call reports nothing (the same gap the host patch closes for unit tests).",
     "For each transaction hash in a list (or every transaction to the contract in a ledger range), call `getTransaction` and read the diagnostic events in its result meta, which include events from failed calls when the node has diagnostic events enabled.",
     "A failed call against quickstart (with `--enable-soroban-diagnostic-events`) contributes its coverage. Depends on #@39."),
    ("collect", "medium", "enhancement", "Support soroban-env-host versions outside 22–30 with a fallback anchor",
     "`patch_source` fails if the anchor text changes. A new host release could break every user until sorocov is updated.",
     "Add a second, looser anchor (the `.clear();` call inside `push_invocation`, found by parsing with a regex) and use it when the exact one is missing, with a warning. Test it against every soroban-env-host version from 21 on (the registry has them).",
     "A test patches the copies of versions 21, 22, 26, 29 and 30 in a temp dir, or documents why one can't be."),
    ("collect", "medium", "bug", "Handle workspaces where Cargo.lock lives above the test package",
     "`run_tests` reads `Cargo.lock` from `--workspace`. Running it from a member crate directory fails with `reading …/Cargo.lock`.",
     "Use `cargo locate-project --workspace` to find the workspace root when `Cargo.lock` isn't in the given directory.",
     "Running `sorocov test --workspace examples/counter-tests` works."),
    ("collect", "medium", "enhancement", "Avoid re-copying the host when the registry copy is unchanged",
     "`prepare_patched_host` reuses the copy only if the marker matches the sorocov version. A sorocov upgrade re-copies and rebuilds soroban-env-host, which takes minutes.",
     "Store a hash of the snippet in the marker instead of the version, so upgrades that don't change the snippet keep the cached copy.",
     "Unit test: changing the version string but not the snippet reuses the copy."),
    ("collect", "high", "enhancement", "Collect without patching the host on SDKs that expose an event hook",
     "Patching the host works but is heavy: a second build of soroban-env-host and its dependents. If soroban-sdk adds a public way to observe events before they are cleared, sorocov should use it.",
     "Research soroban-sdk and soroban-env-host for any hook added since 30.1, and open an upstream issue describing the need if there isn't one. Implement a `--no-patch` path behind a feature flag when it exists.",
     "A linked upstream issue or PR, and a design note in docs/how-it-works.md. Implementation only if the hook exists."),
    ("collect", "trivial", "enhancement", "Pass `--locked` and other cargo flags through cleanly",
     "`run_tests` builds the cargo command itself and appends user arguments after `--config`. Flags like `--locked` conflict with the lock file change, and the error doesn't explain why.",
     "Detect `--locked`/`--frozen` in the user arguments and print why they can't be used with the patched host (the lock changes temporarily) instead of letting cargo fail.",
     "`sorocov test -- --locked` prints the explanation and exits 2."),
    ("collect", "medium", "enhancement", "Read events from `cargo nextest` runs",
     "Many projects run tests with `cargo nextest`, which runs each test in its own process. The patched host still works, but `sorocov test` only calls `cargo test`.",
     "Add `sorocov test --runner nextest` that runs `cargo nextest run` with the same `--config` patch and environment. Check that concurrent appends to `events.jsonl` from several processes don't interleave lines (open with append, write each event in one `write_all`).",
     "The example runs under nextest and gives the same report. Test the append behaviour with several threads."),
    ("collect", "high", "enhancement", "Cross-contract coverage: record events from contracts called by the one under test",
     "If contract A calls contract B and both are instrumented, B's events appear under its own module id, but only if the test loads the instrumented B. The flow for this isn't documented or tested.",
     "Add a second contract to the example that the counter calls, instrument both, and make sure both maps report correctly. Fix any module id or flush issues found.",
     "CI checks both contracts' expected uncovered lines."),
    ("collect", "medium", "enhancement", "Write `events.jsonl` atomically and dedupe identical events",
     "A long test suite appends one line per call, so `events.jsonl` can grow to many megabytes of identical words.",
     "In the patched snippet, skip writing an event whose words equal the last one written by that process (keep a static), and add `sorocov compact` to merge a file down to one line per module.",
     "The example's events file shrinks; the report is unchanged."),

    # ---------------- report ----------------
    ("report", "trivial", "enhancement", "Add `--format json`",
     "Only `summary` and `lcov` exist (`report::LineCoverage`). sorocov-web and scripts need structured output with totals per file and function.",
     "Add `Format::Json` that serialises files, lines, function totals and the overall percentage. Document the schema in `docs/report-formats.md`.",
     "`report --format json` on the example parses and has `total.lines_hit == 25`. Test in `tests/cli.rs`."),
    ("report", "trivial", "enhancement", "Sort the summary by coverage and show a totals table",
     "`LineCoverage::summary` lists files alphabetically. In a workspace with many files the least covered ones get lost.",
     "Add `--sort coverage|name` (default name) and end the summary with a table of files and percentages.",
     "Unit test of the ordering."),
    ("report", "medium", "enhancement", "Markdown report for pull request comments",
     "The action writes the plain summary into a code block in the job summary. A table with per-file percentages and links reads much better in a PR.",
     "Add `--format markdown`: a table of files, lines hit/total and percentage, then uncovered ranges with links of the form `blob/<sha>/<file>#L33` when `GITHUB_SHA` and `GITHUB_REPOSITORY` are set.",
     "The action uses it for the job summary; unit test of the rendering."),
    ("report", "medium", "enhancement", "Show uncovered source lines, not just numbers",
     "`not covered: 33, 51-55, 57-58` makes you open the file to see what that is.",
     "With `--show-source`, print each uncovered range with its source lines (read the file if it exists, skip quietly if not), prefixed by line numbers.",
     "Running it on the example prints the `return Err(Error::ZeroStep)` line."),
    ("report", "medium", "enhancement", "Emit lcov `FN`/`FNDA` function records",
     "The lcov output has only line records, so Codecov and editors don't show function coverage.",
     "Using the function lines from #@28, write `FN`, `FNDA`, `FNF` and `FNH` records.",
     "The example's lcov has `FN:51,…set_limit` with `FNDA:0`. Depends on #@28."),
    ("report", "medium", "enhancement", "Cobertura XML output for GitLab and Azure",
     "lcov covers Codecov and Coveralls, but GitLab merge request coverage and Azure Pipelines expect Cobertura XML.",
     "Add `--format cobertura`. Write it by hand with escaping; no XML crate needed.",
     "The output validates against the Cobertura DTD (checked in the PR) and GitLab's docs example."),
    ("report", "medium", "enhancement", "Branch coverage in lcov and the summary",
     "Once the map records branches (#@16), the report should show them.",
     "Write lcov `BRDA`/`BRF`/`BRH` records and add `branches: x/y` to the summary.",
     "The example shows line 38 with one of two branches taken when a test is removed. Depends on #@16."),
    ("report", "trivial", "enhancement", "`--fail-under` per file",
     "`--fail-under` checks the total. A team may want every contract file above a threshold.",
     "Add `--fail-under-file N`: fail and list the files below it.",
     "Test with the example and a threshold of 80."),
    ("report", "high", "enhancement", "Show which tests covered each line",
     "With test names in events (#@38), the report can answer `which test covers this line?`.",
     "Add `--format json` fields (or a `--by-test` summary) that list, per line, the tests whose events hit it.",
     "The example shows line 47 covered only by `reset_needs_the_admin`. Depends on #@38."),
    ("report", "medium", "enhancement", "Per-entry-point coverage",
     "Users think in contract functions. `set_limit was never called` is clearer than a list of lines.",
     "Using the export reachability from #@24 (or the spec names from #@35), print each entry point with the share of its reachable probes hit.",
     "The example summary shows `set_limit: 0%`. Depends on #@24."),

    # ---------------- dx ----------------
    ("dx", "trivial", "documentation", "Write docs/build-profile.md",
     "`instrument` tells users to read `docs/build-profile.md` when a WASM has no line tables, but the file doesn't exist yet.",
     "Explain the `coverage` profile line by line (why `opt-level = 0`, `lto = false`, line tables, `strip = \"none\"`), how to point `contractimport!` at the coverage build, and `STELLAR_CLI_VERSION`.",
     "The page exists and the README links it."),
    ("dx", "trivial", "documentation", "Add a troubleshooting page",
     "Common first-run problems (no events, `soroban-sdk requires stellar-cli`, missing `wasm32v1-none`, tests importing the release build) are only explained across the README and the source.",
     "Write `docs/troubleshooting.md` with each error message, what causes it, and the fix.",
     "Each error message sorocov prints today has an entry."),
    ("dx", "medium", "enhancement", "Publish the docs as an mdBook on GitHub Pages",
     "The docs are Markdown files in `docs/` with no index or navigation.",
     "Add `book.toml` and `docs/SUMMARY.md`, and a workflow that builds with mdBook and deploys to Pages on push to main.",
     "The book builds in CI; the README links the Pages URL."),
    ("dx", "medium", "enhancement", "Release binaries for Linux, macOS and Windows",
     "Users install with `cargo install`, which compiles walrus and gimli, and the action builds sorocov from source on every run.",
     "Add a release workflow on tags that builds binaries for the main targets and attaches them with checksums. Let the action download the binary for the runner when `version` is set.",
     "A test tag produces release assets; the action's install step takes seconds."),
    ("dx", "medium", "enhancement", "Codecov upload example",
     "The action writes `lcov.info`, but the docs don't show how to send it to Codecov or show coverage in PRs.",
     "Add `docs/ci.md` with a full workflow: the sorocov action, then `codecov/codecov-action` with the lcov file and a flag for WASM coverage next to `cargo llvm-cov`'s native coverage.",
     "The page exists, and its workflow passes actionlint."),
    ("dx", "medium", "enhancement", "Example: merge native and WASM coverage",
     "Most projects already run `cargo llvm-cov` for native tests. They want one number covering both.",
     "Add a guide and a script to `examples/` that runs both and merges the lcov files with `lcov -a`, explaining how lines from the two sources line up (same source paths) and what each catches.",
     "The merged report for the example contract is in the docs."),
    ("dx", "trivial", "enhancement", "Add a `sorocov` badge and screenshot to the README",
     "The README is text only.",
     "Add CI and crates.io badges and a short terminal screenshot (a text block is fine) of the example report.",
     "README renders with badges."),
    ("dx", "medium", "enhancement", "Test the instrumented example on Windows and macOS in CI",
     "The `example` job runs on Linux only. `host_patch` uses `HOME`/`USERPROFILE` and copies files; path handling on Windows isn't exercised end to end.",
     "Run the example job on `windows-latest` too (macOS if runners are available for the org) with the same expected coverage.",
     "The job passes on Windows."),
    ("dx", "high", "enhancement", "A larger real-world example: token contract with WASM tests",
     "The counter example is small. Wider coverage of instrumentation (loops, cross-contract calls, storage maps, events) needs a bigger contract.",
     "Add a token-like contract (mint, transfer, allowance, burn) with WASM-level tests that deliberately leave some paths untested, and assert the expected uncovered lines in CI.",
     "CI checks the new example's expected coverage."),
    ("dx", "trivial", "enhancement", "Add a reading order to CONTRIBUTING",
     "New contributors ask which crates to read first. CONTRIBUTING has the module map but no reading order.",
     "Add a `Reading the code` section: start at `instrument::instrument`, then `host_patch::run_tests`, then `report::line_coverage`, with a sentence on each.",
     "The section exists."),
    ("dx", "medium", "enhancement", "Dependabot for cargo and GitHub Actions",
     "Workflows pin actions by SHA and dependencies are locked, but nothing proposes updates.",
     "Add `.github/dependabot.yml` for `cargo` (root and `examples/`) and `github-actions`, weekly, grouped.",
     "The file passes GitHub's schema check."),
    ("dx", "medium", "enhancement", "Benchmark the instrumentation overhead",
     "Nobody knows how much slower instrumented tests run, which decides whether projects run coverage on every PR.",
     "Add a `docs/performance.md` with timing of the example test suite uninstrumented vs instrumented (`exit` and `calls`), and the CPU instruction counts from `env.cost_estimate()` for one call.",
     "Numbers and the commands to reproduce them are in the page."),
]


def num(i):  # 1-based index -> GitHub number
    return FIRST + i - 1


def expand(text):
    return re.sub(r"#@(\d+)", lambda m: f"#{num(int(m.group(1)))}", text)


def body(i, issue):
    mod, effort, typ, title, problem, change, done = issue
    return (f"## Problem\n\n{expand(problem)}\n\n## What to do\n\n{expand(change)}\n\n"
            f"## Acceptance criteria\n\n- [ ] {expand(done)}\n- [ ] `cargo fmt`, `cargo clippy --all-targets -- -D warnings` and `cargo test` pass\n"
            f"- [ ] Docs and `CHANGELOG.md` updated if behaviour changed\n\n"
            f"Module: `module:{mod}` · Effort: `{effort}`. Comment to claim this issue and wait to be assigned; see [CONTRIBUTING.md]({REPO}/blob/main/CONTRIBUTING.md).\n")


def labels(i, issue):
    mod, effort, typ = issue[:3]
    out = [typ, f"module:{mod}", effort, "Stellar Wave"]
    if i in GOOD_FIRST:
        out.append("good first issue")
    return out


def md():
    o = ["# Issues", "",
         f"{len(ISSUES)} scoped issues, grouped by module and tagged **trivial** / **medium** / **high** by implementation effort, not importance.", "",
         "Every issue says what is true today (naming real files and functions in this repository), what to change, and how a reviewer knows it is done.", "",
         f"**All of them are filed as [GitHub issues]({REPO}/issues) with the same numbers.** This file is the readable index; claiming, assignment and discussion happen on GitHub. Read [CONTRIBUTING.md](CONTRIBUTING.md) first.", "",
         "## Where to start", "",
         "New here? These are small and have an obvious finished state: " + ", ".join(f"[#{num(i)}]({REPO}/issues/{num(i)})" for i in sorted(GOOD_FIRST)) + ".", "",
         f"Biggest impact: **#{num(39)}** (coverage for JS/TS integration tests on a local network), **#{num(16)}** (branch coverage) and **#{num(4)}** (`sorocov run`, one command).", "",
         "| Module | Issues | trivial | medium | high |", "|---|---|---|---|---|"]
    for key, name, paths in MODULES:
        idx = [i for i, x in enumerate(ISSUES, 1) if x[0] == key]
        c = lambda e: sum(1 for i in idx if ISSUES[i-1][1] == e)
        o.append(f"| {name} (`{paths}`) | {num(idx[0])}–{num(idx[-1])} | {c('trivial')} | {c('medium')} | {c('high')} |")
    for key, name, paths in MODULES:
        o += ["", f"## {name}", "", f"Paths: `{paths}` · label `module:{key}`"]
        for effort in ("trivial", "medium", "high"):
            items = [(i, x) for i, x in enumerate(ISSUES, 1) if x[0] == key and x[1] == effort]
            if not items:
                continue
            o += ["", f"### {effort}", ""]
            for i, x in items:
                gfi = " · good first issue" if i in GOOD_FIRST else ""
                o.append(f"- **[#{num(i)}]({REPO}/issues/{num(i)}) {x[3]}** ({x[2]}{gfi}). {expand(x[4])}")
    return "\n".join(o) + "\n"


if __name__ == "__main__":
    if sys.argv[1:] == ["md"]:
        sys.stdout.write(md())
    elif sys.argv[1:] == ["json"]:
        json.dump([{"number": num(i), "title": x[3], "body": body(i, x), "labels": labels(i, x)}
                   for i, x in enumerate(ISSUES, 1)], sys.stdout, indent=1)
    else:
        sys.exit(__doc__)
