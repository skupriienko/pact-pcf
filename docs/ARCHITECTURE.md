# pact-pcf — Architecture

## 1. Architectural Overview

`pact-pcf` (`v1.0.2`) is a zero-runtime-dependency, offline pre-flight validator, **Pathfinder v2.x -> v3.0** migrator, and Data Quality Indicator (DQI) auditor for **WBCSD PACT (Partnership for Carbon Transparency) v3.0** Product Carbon Footprint (PCF) exchanges. It runs on Python 3.11+ standard library alone (`dependencies = []`) and includes an optional zero-unsafe Pure Safe Rust stdio worker (`wbcsd-pact-worker`, `#![forbid(unsafe_code)]`) with exact pure-Python fallback parity.

The package ships a typed Python API (`PactV3Validator`, `migrate_v2_to_v3`), a deterministic CLI (`pact-pcf`), and a stdio JSON-RPC 2.0 MCP server (`pact-pcf-mcp`).

## 2. Dual-Plane Pipeline Diagram

```text
+-----------------------------------------------------------------------------+
|                         CONTROL PLANE (Python 3.11+)                        |
|                                                                             |
|  Pathfinder v2.x or v3.0 ProductFootprint JSON / CloudEvents /3/events      |
|                                     |                                       |
|                                     v                                       |
|  [license_guard.py]  Local Apache-2.0 / Commercial license check            |
|                                     |                                       |
|                                     v                                       |
|  [migrator.py]       Optional deterministic v2.x -> 3.0.0 upgrade           |
|                      with field-level change audit trail                    |
|                                     |                                       |
|                                     v                                       |
|  [validator.py]      PactV3Validator (models.py typed dataclasses)          |
|                      - specVersion: "3.0.0" schema checks                   |
|                      - Biogenic / fossil GHG consistency rules              |
|                      - exemptedEmissionsPercent <= 5.0%                     |
|                      - DQR dimensions (1.0..3.0) & assurance metadata       |
|                      - CloudEvents /3/events envelope validation            |
|                                     |                                       |
|                                     v                                       |
|  [rust_core/]        Persistent --worker JSON-line stdio IPC                |
|                      (wbcsd-pact-worker, #![forbid(unsafe_code)])           |
|                      with exact pure-Python fallback parity                 |
|                                     |                                       |
|                                     v                                       |
|  Deterministic Report + Audit Trail -> [cli.py] / [mcp_server.py]           |
+-----------------------------------------------------------------------------+
```

## 3. Source Module Map (`src/pact_pcf/`)

| Module | Primary Responsibility | Key Contracts / Guarantees |
| :--- | :--- | :--- |
| `__init__.py` | Public SDK exports (`PactV3Validator`, `migrate_v2_to_v3`) | Typed (`py.typed`), clean public API |
| `models.py` | Dataclasses for PCF payloads, findings, and migration logs | JSON-serializable structured schemas |
| `validator.py` | `PactV3Validator` enforcing PACT v3.0 rules | Biogenic/fossil, `exemptedEmissionsPercent <= 5.0%`, DQR `1.0..3.0` |
| `migrator.py` | Deterministic `migrate_v2_to_v3()` transformer | Emits full field-level change audit trail |
| `rust_core/` | Persistent stdio IPC bridge to `wbcsd-pact-worker` | `#![forbid(unsafe_code)]` with exact Python fallback |
| `license_guard.py` | Local license/entitlement verification | Zero outbound network calls |
| `cli.py` | CLI entrypoint (`pact-pcf`) | Deterministic CI exit codes & JSON output |
| `mcp_server.py` | Stdio JSON-RPC 2.0 MCP server (`pact-pcf-mcp`) | Bounded stdio framing; no stdout log leakage |

## 4. Key PACT v3.0 Compliance Rules

1. **Immutability & Versioning**: Enforces `specVersion: "3.0.0"` and tracks `precedingPfIds` / `Active` vs `Deprecated` semantics during migration.
2. **Biogenic & Fossil GHG Dual-Reporting**: Validates biogenic/fossil GHG totals so carbon-neutral claims cannot hide fossil emissions.
3. **Cut-Off Threshold (`exemptedEmissionsPercent <= 5.0%`)**: Flags footprints exceeding PACT's allowed exemption threshold.
4. **DQR Scoring (`1.0..3.0`)**: Audits Data Quality Indicators across temporal, geographical, and technological representativeness.
5. **CloudEvents `/3/events` Envelopes**: Validates asynchronous notification payloads (`application/cloudevents+json`).

## 5. Core Design Invariants

1. **Zero Runtime Dependencies**: `pyproject.toml` declares `dependencies = []` — runs on Python 3.11+ stdlib.
2. **Offline Privacy**: Supplier emission factors and bill-of-materials data never leave the local machine or CI runner.
3. **1:1 Rust/Python Parity**: `wbcsd-pact-worker` and the pure-Python fallback produce identical validation reports.
4. **Strict Typing & Mutation Testing**: Configured with `mypy --strict`, `ruff` (incl. `S` rules), and `mutmut` on `src/pact_pcf/`.

## 6. AIAG-VDA FMEA (Failure Mode and Effects Analysis)

| ID | Failure Mode | Potential Effect | S | O | D | RPN | Mitigation & Control |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| F1 | Stale Pathfinder v2.x payload sent to v3 API | Partner API rejects Scope 3 exchange | 8 | 4 | 1 | 32 | `migrate_v2_to_v3()` upgrades deterministically with audit trail |
| F2 | Biogenic/fossil GHG totals mismatch | Invalid carbon accounting / audit finding | 9 | 3 | 1 | 27 | `PactV3Validator` checks dual-reporting totals before export |
| F3 | `exemptedEmissionsPercent > 5.0%` | Non-conformant PCF footprint | 7 | 3 | 1 | 21 | Hard rule check in `validator.py` |
| F4 | Missing or out-of-range DQR (`1.0..3.0`) | Low-confidence Scope 3 inventory | 6 | 3 | 2 | 36 | Explicit DQR range validation in `validator.py` |
| F5 | Malformed CloudEvents `/3/events` envelope | Broken async partner notification | 7 | 3 | 1 | 21 | Envelope validation before dispatch |
| F6 | `wbcsd-pact-worker` binary unavailable | Native acceleration skipped | 3 | 4 | 1 | 12 | Automatic fallback to exact-parity pure Python |

## 7. CLI & MCP Integration Surface

- **Pre-Flight CI Gate**: Invoke `pact-pcf` inside sustainability ETL pipelines before posting footprints to partner `/3/footprints` or `/3/events` APIs.
- **Migration Audits**: Capture `migrated.migrated_payload` and the accompanying change audit trail when upgrading supplier datasets from Pathfinder v2.x.
- **Agent / MCP Integration**: Configure `pact-pcf-mcp` in stdio MCP clients for local validation without exposing sensitive supplier data.

## 8. Verification & Quality Gates

- **Test Suite**: `pytest -v --strict-markers`
- **Lint & Security**: `ruff check` (`E`, `F`, `W`, `I`, `UP`, `B`, `SIM`, `S`) and `bandit`
- **Strict Typing**: `mypy --strict`
- **Mutation Testing**: `mutmut` targeting `src/pact_pcf/`
- **Runnable Examples**: `examples/01_quickstart.py`, `examples/02_real_world_pipeline.py`, `examples/03_edge_cases_and_benchmark.py`
- **Related Docs**: `docs/spec.md`, `docs/COMPETITIVE_RESEARCH.md`

## 9. Scope Boundaries

`pact-pcf` is strictly a **pre-flight validator, migrator, and DQI auditor**. It does not host HTTP `/3/footprints` endpoints, perform live API conformance testing against remote servers, or directly ingest ILCD/EcoSpold XML without prior conversion to Pathfinder JSON.

## 10. Glossary

- **DQI / DQR**: Data Quality Indicator / Rating (`1.0..3.0` scale in PACT v3.0).
- **PACT**: WBCSD Partnership for Carbon Transparency (formerly Pathfinder Framework).
- **PCF**: Product Carbon Footprint (`cradle-to-gate` GHG intensity per declared unit).
- **CloudEvents**: CNCF specification for asynchronous event envelopes (`/3/events`).

*Verified for `pact-pcf` `v1.0.2` (`Apache-2.0`).*

## 11. Operational Notes

- Run `pact-pcf --help` for subcommand options and JSON output modes.
- Keep `wbcsd-pact-worker` built in release mode for high-volume supplier batch validation.
- Store the migration change audit trail alongside upgraded v3.0 footprints.
