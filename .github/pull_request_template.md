## Summary

<!-- What does this PR do, and why? -->

Closes #<!-- issue number; one "Closes" line per issue -->

## Module

<!-- core / instrument / lines / collect / report / dx. See CONTRIBUTING.md. -->

## How I tested it

<!-- Commands you ran. For coverage changes, paste the example report before and after. -->

## Checklist

- [ ] I was assigned the issue above before starting
- [ ] `cargo test` passes, and `cargo fmt --all` and `cargo clippy --all-targets -- -D warnings` are clean
- [ ] The example still reports `not covered: 33, 51-55, 57-58`, or the PR explains why that changed
- [ ] Instrumentation changes keep the rules in CONTRIBUTING.md (no linear memory, same results)
- [ ] `docs/` is updated if behaviour, flags or output changed
- [ ] `CHANGELOG.md` has an entry under `[Unreleased]` for user-facing changes
- [ ] Touches only the files the issue needs (no editor config, build scripts or unrelated files)
