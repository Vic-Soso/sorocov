//! The coverage map written next to an instrumented contract.
//!
//! `sorocov instrument` writes it and `sorocov report` reads it. It holds
//! everything needed to turn counter words back into source lines, so a
//! report never needs the original WASM file.

use serde::{Deserialize, Serialize};

/// Bump when the layout changes in a way old readers can't handle.
pub const MAP_VERSION: u32 = 1;

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct CoverageMap {
    /// Always [`MAP_VERSION`] for maps this build writes.
    pub sorocov: u32,
    /// Sent as the second event topic so reports can tell contracts apart.
    pub module_id: u32,
    /// SHA-256 of the WASM file before instrumentation, hex encoded.
    pub wasm_sha256: String,
    /// Number of 32-bit counter words the contract reports.
    pub words: u32,
    /// Where the contract flushes its counters.
    pub flush: FlushMode,
    /// Source files, referenced by index from [`Probe::lines`].
    pub files: Vec<String>,
    /// Function names, referenced by index from [`Probe::function`].
    pub functions: Vec<String>,
    /// One entry per probe. Probe `i` is bit `i % 32` of word `i / 32`.
    pub probes: Vec<Probe>,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct Probe {
    /// Index into [`CoverageMap::functions`].
    pub function: u32,
    /// `(file index, line)` pairs of the instructions this probe covers.
    pub lines: Vec<(u32, u32)>,
}

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq, Default)]
#[serde(rename_all = "lowercase")]
pub enum FlushMode {
    /// Flush when an exported function returns and just before a trap.
    #[default]
    Exit,
    /// Also flush before every host function call, so code that runs
    /// before a host function fails (for example `require_auth`) counts.
    Calls,
}

impl std::str::FromStr for FlushMode {
    type Err = String;
    fn from_str(s: &str) -> Result<Self, Self::Err> {
        match s {
            "exit" => Ok(FlushMode::Exit),
            "calls" => Ok(FlushMode::Calls),
            _ => Err(format!(
                "unknown flush mode `{s}` (expected `exit` or `calls`)"
            )),
        }
    }
}
