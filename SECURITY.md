# Security policy

## Reporting a vulnerability

Please report security problems privately through [GitHub private vulnerability reporting](https://github.com/sorocov-labs/sorocov/security/advisories/new), not in a public issue.

sorocov reads untrusted WASM files and writes a modified copy. `sorocov instrument` and `sorocov report` never execute contract code. A WASM file or coverage map that makes them crash, hang, allocate without bound, or read or write files other than the ones named on the command line is a vulnerability: please report it.

`sorocov test` runs your `cargo test` against a patched copy of `soroban-env-host` taken from your local cargo registry. It writes only under `target/sorocov/` and restores `Cargo.lock`. If it can be made to write anywhere else, or to patch anything other than that one file in that copy, please report it.

**Wrong coverage** (a line reported as covered that never ran) isn't a security vulnerability, but it can hide untested code in a contract that holds funds. Report it as a bug with the contract and tests, and we'll treat it as top priority.

## Supply-chain safety for contributors

Open-source Stellar repositories have been targeted by malicious pull requests that hide code in editor tasks or build scripts. This repository defends against that from day one:

- **Every PR runs the malware guard** (`.github/workflows/malware-guard.yml`, which reads files and executes nothing). It fails a PR that adds `.vscode/tasks.json` or auto-run editor settings, a `build.rs`, `.cargo/config.toml`, files named like fonts or images that contain text, symlinks pointing out of the repository, binaries, or code hidden behind long runs of whitespace.
- **Keep PRs to the files the issue needs.** A PR that touches unrelated files, especially editor config, build scripts or dependency sources, will be closed.
- **New dependencies come from crates.io** under their usual names. A `git =` or `path =` dependency outside this repository is not accepted.
- **Protect yourself.** Don't open a repository in VS Code or Cursor with automatic tasks allowed until you trust it (`"task.allowAutomaticTasks": "off"`). Read `build.rs` files and proc-macro crates before you run `cargo build` on code you did not write.

`cargo audit` runs weekly and on every dependency change (`.github/workflows/security.yml`).
