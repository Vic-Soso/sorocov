//! sorocov: line coverage for Soroban contracts, measured on the compiled
//! WASM that tests actually run.

pub mod dwarf;
pub mod host_patch;
pub mod instrument;
pub mod map;
pub mod report;
