# Limitations

What sorocov can't see, and what to do about it.

## Build the coverage profile without optimization

At `opt-level = "z"`, the optimizer merges code that looks alike. In the example contract, `return Err(Error::ZeroStep)` and `return Err(Error::LimitReached)` become one block, so a test that only hits the second marks both lines covered. Build the coverage WASM with `opt-level = 0` and `lto = false` (see the profile in the [README](../README.md)). The coverage build is only for tests. Its WASM is bigger and slower than the release build, so don't deploy it or use it for budget assertions.

## Code removed by the compiler isn't counted

A function the compiler never emits (unused, or inlined everywhere at opt-level 0) has no instructions, so its lines don't appear in the report at all. They aren't counted as covered or as missed.

## Host failures in `exit` mode

The flush runs on return, before `unreachable` and before `fail_with_error`. If a host function call fails, for example `require_auth` without authorization or storage `get().unwrap()` on a missing key turning into a host error, the contract stops inside the host and the flush doesn't run. That call then reports nothing for the code it ran.

`sorocov instrument --flush calls` also flushes before every host function call, which catches these cases at the cost of more events. The default is `exit`.

## Instrumentation changes the cost

Probes and flushes add instructions, and each flush emits an event. Tests that assert exact CPU or memory budgets, or event counts, can fail on the instrumented build. Run those tests outside the coverage job.

## Only tests that run under `cargo test`

`sorocov test` patches the Soroban test host. Integration tests that deploy to a network (a quickstart node, testnet) don't go through it. Collecting events from RPC is planned (see ISSUES.md).

## soroban-env-host versions

The host patch looks for code that is the same in soroban-env-host 22 through 30. If a future version changes it, `sorocov test` stops with a clear error rather than producing an empty report.
