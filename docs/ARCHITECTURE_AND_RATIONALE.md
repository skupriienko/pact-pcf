# Architecture and Rationale

## Design Goals

1. **Zero Runtime Dependencies (`dependencies = []`)**: All Python logic uses the Python 3.11+ standard library (`json`, `re`, `datetime`, `hmac`, `hashlib`, `subprocess`, `argparse`), eliminating supply-chain bloat in CI/CD and air-gapped enterprise environments.
2. **Pure Safe Rust Worker (`#![forbid(unsafe_code)]`)**: Batch structural pre-scanning (UUIDv4, `specVersion`, `2.x` deprecation detection, positive `unitaryProductAmount`) is accelerated by `wbcsd-pact-worker` over a persistent `--worker` JSON-line stdio subprocess IPC channel (`src/wbcsd_pact_v3_pcf_gate/rust_core/worker.py`). No `unsafe`, `cdylib`, `ctypes`, `extern "C"`, or `pyo3` is used anywhere.
3. **Graceful Pure-Python Fallback**: If `wbcsd-pact-worker` is not compiled or `--no-rust` is specified, `rust_core/fallback.py` executes identical semantics transparently.
4. **Deterministic Validation & Migration**: Every rule (`PACT-001`..`PACT-010`, `V2_DEPRECATED`, `EXEMPTED_EMISSIONS_EXCEEDED`, `PACKAGING_COHERENCE_ERROR`) produces deterministic, structured `ValidationIssue` findings and `v2.x -> v3.0.0` migration logs.

## Module Layout

- `models.py`: Immutable constants, enums, and dataclasses (`ValidationIssue`, `ValidationReport`, `DqiAuditReport`, `MigrationResult`).
- `validator.py`: `PactV3Validator` implementing Pathfinder v3.0 `ProductFootprint`, `CarbonFootprint`, biogenic/fossil accounting, `dqi`, `assurance`, `/3/footprints`, and `/3/events` CloudEvents v1.0.
- `migrator.py`: Deterministic `migrate_v2_to_v3()` payload transformer.
- `license_guard.py`: Dual-contour Apache-2.0 Community Seed / `$149/mo` Commercial Enterprise license evaluator.
- `rust_core/`: Persistent `--worker` stdio IPC client (`worker.py`) + pure-Python fallback (`fallback.py`).
- `cli.py` & `mcp_server.py`: CLI (`wbcsd-pact-v3-pcf-gate`) and MCP `2026-07-28` stdio server (`wbcsd-pact-v3-pcf-gate-mcp`) with a 4 MiB stdin guard.
