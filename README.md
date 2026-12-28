# `pact-pcf`

![Version](https://img.shields.io/badge/version-1.0.1-blue)
![License](https://img.shields.io/badge/license-Apache--2.0-green)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)

**Stop broken Scope 3 carbon footprint exchanges before they fail WBCSD PACT v3.0 API gates.**

## The Problem

Supply-chain carbon data exchanges fail silently or get rejected at partner APIs due to stale Pathfinder v2.x schemas, mismatched biogenic/fossil GHG totals, invalid `declaredUnit` or geography fields, or missing DQI/assurance metadata. `pact-pcf` validates Pathfinder v3.0 (`specVersion: "3.0.0"`) `ProductFootprint` payloads and CloudEvents `/3/events` envelopes locally, migrates legacy v2.x payloads to v3.0, and scores Data Quality Indicators—with zero Python runtime dependencies and an optional `#![forbid(unsafe_code)]` Rust worker.

## Quickstart

```bash
pip install -e .
pact-pcf --help
python examples/01_quickstart.py
```

```python
from pact_pcf import PactV3Validator, migrate_v2_to_v3

validator = PactV3Validator()
# Validate a v3.0 ProductFootprint dict or migrate a v2.x payload first:
# migrated = migrate_v2_to_v3(v2_payload)
# report = validator.validate_footprint(migrated.migrated_payload)
```

See all verified examples in `examples/`:
- `examples/01_quickstart.py`
- `examples/02_real_world_pipeline.py`
- `examples/03_edge_cases_and_benchmark.py`

## Competitive Comparison Matrix

| Capability | `pact-pcf` | `wbcsd/pact-api-testbed` | Watershed | Sphera (LCA/GaBi) | EcoVadis PCF Exchange |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Runtime dependencies | `0` (pure stdlib) | Node.js / npm | Cloud platform | Commercial suite | B2B network |
| Pathfinder v2.x -> v3.0 migration | Built-in + audit trail | No | Managed | Managed | No |
| DQR & biogenic/fossil rules | Built-in (`validator.py`) | API conformance | AI + ecoinvent | Industrial LCA | Supplier exchange |
| CloudEvents `/3/events` check | Built-in | Built-in | Platform | Platform | Exchange |
| Safe Rust worker | `#![forbid(unsafe_code)]` | N/A | N/A | N/A | N/A |
| Offline privacy | 100% local | Local CLI | Cloud upload | Cloud / on-prem | Cloud upload |

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/COMPETITIVE_RESEARCH.md](docs/COMPETITIVE_RESEARCH.md) for full profiles and verified citations.
## Technical Architecture & Specialist Reference

- **Validator & Models (`src/pact_pcf/validator.py`, `src/pact_pcf/models.py`)**: Enforces Pathfinder v3.0 schema, biogenic/fossil GHG constraints, `exemptedEmissionsPercent <= 5.0%`, DQR dimensions (`1.0..3.0`), and CloudEvents `/3/events` envelopes.
- **v2 -> v3 Migrator (`src/pact_pcf/migrator.py`)**: Deterministic `v2.x -> 3.0.0` upgrade with full change audit trail.
- **Safe Rust Worker (`rust/`, `src/pact_pcf/rust_core/`)**: Persistent `--worker` JSON-line stdio IPC (`wbcsd-pact-worker`) with pure-Python fallback.
- **CLI & MCP (`src/pact_pcf/cli.py`, `src/pact_pcf/mcp_server.py`)**: `pact-pcf` CLI and `pact-pcf-mcp` MCP server.
- **Specification**: See [docs/spec.md](docs/spec.md).

## When NOT to Use

- Do not use `pact-pcf` as an HTTP client or PACT network conformance server to host `/3/footprints` endpoints; it is a pre-flight validation, migration, and DQI audit library/CLI.
- Do not use it for non-PACT LCA formats (such as ILCD/EcoSpold XML) without converting to Pathfinder JSON first.

## Maintainer

Serhii Kupriienko (@skupriienko) — https://github.com/skupriienko · https://skupriienko.github.io/
