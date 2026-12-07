# WBCSD PACT Pathfinder v3.0 (PCF) Gate (`wbcsd-pact-v3-pcf-gate`)

[![OSS License](https://img.shields.io/static/v1?label=OSS%20License&message=Apache-2.0&color=blue)](LICENSE)
[![Commercial License](https://img.shields.io/static/v1?label=Commercial&message=Enterprise%20%24149%2Fmo&color=purple)](LICENSE-COMMERCIAL.md)
[![Python](https://img.shields.io/static/v1?label=Python&message=3.11%2B&color=blue)](pyproject.toml)
[![Rust](https://img.shields.io/static/v1?label=Rust&message=Safe%20Worker&color=orange)](rust/Cargo.toml)
[![MCP](https://img.shields.io/static/v1?label=MCP&message=2026-07-28&color=green)](src/wbcsd_pact_v3_pcf_gate/mcp_server.py)

Zero-dependency pre-flight validator, DQI/assurance auditor, CloudEvents `/3/events` gate, and deterministic `v2.x -> v3.0.0` migrator for **WBCSD PACT Pathfinder v3.0** (`https://docs.carbon-transparency.org/`).

## Features

- **Zero Third-Party Runtime Dependencies**: Pure Python 3.11+ standard library (`dependencies = []`) paired with a **Pure Safe Rust** (`#![forbid(unsafe_code)]`) persistent `--worker` JSON-line stdio subprocess IPC accelerator (`wbcsd-pact-worker`) and automatic Python fallback.
- **Pathfinder v3.0 (`specVersion: "3.0.0"`) & Post-`2026-04-01` v2.x Deprecation Gate**:
  - Detects deprecated `2.x` payloads after `2026-04-01` (`V2_DEPRECATED`).
  - Validates RFC 4122 UUIDv4 `id`, `declaredUnit` enum, `unitaryProductAmount > 0`, `referencePeriodStart < referencePeriodEnd`, `geographyCountry` vs `geographyRegionOrSubregion` mutual exclusivity, and `ipccCharacterizationFactorsSources` (`AR6`/`AR5`).
- **Biogenic vs Fossil GHG & Boundary Gate**:
  - Enforces `pCfExcludingBiogenic >= 0`, `pCfIncludingBiogenic` coherence, `fossilGhgEmissions >= 0`, `biogenicCarbonContent >= 0`, `biogenicCarbonWithdrawal <= 0`.
  - Enforces `exemptedEmissionsPercent <= 5.0%` with mandatory `exemptedEmissionsDescription` justification when `> 0%`, and `packagingEmissionsIncluded` coherence.
- **DQI & Third-Party Assurance Typing**:
  - Validates `dqi.coveragePercent` (`0..100`) and all 5 DQR dimensions (`1.0..3.0`) with composite quality tiering (`High`, `Medium`, `Low`).
  - Validates `assurance` (`coverage`, `level`, `boundary`, `providerName`, `completedAt`).
- **`/3/footprints` & `/3/events` CloudEvents v1.0**:
  - Validates `/3/footprints` `{"data": [...]}` envelopes and `/3/events` CloudEvents (`org.wbcsd.pact.ProductFootprint.*`).
- **Deterministic `v2.x -> v3.0.0` Migrator**:
  - Converts legacy PACT v2.x payloads to Pathfinder v3.0.0 with an explicit change log and warnings.
- **CLI & MCP `2026-07-28` Stdio Server**:
  - CLI `wbcsd-pact-v3-pcf-gate`: `validate`, `validate-events`, `migrate-v2-to-v3`, `audit-dqi`, `verify-license`, `benchmark`, `mcp`.
  - MCP `wbcsd-pact-v3-pcf-gate-mcp`: 7 tools with a strict 4 MiB stdin frame guard.

## Quickstart

```bash
# Build optional Safe Rust worker
cargo build --release --manifest-path rust/Cargo.toml

# Validate a ProductFootprint or /3/footprints JSON file
wbcsd-pact-v3-pcf-gate validate footprint.json --json

# Validate a /3/events CloudEvent
wbcsd-pact-v3-pcf-gate validate-events event.json --json

# Migrate a v2.x payload to v3.0.0
wbcsd-pact-v3-pcf-gate migrate-v2-to-v3 v2_footprint.json --output v3_footprint.json --json

# Audit DQI and third-party assurance
wbcsd-pact-v3-pcf-gate audit-dqi footprint.json --json

# Run throughput benchmark
wbcsd-pact-v3-pcf-gate benchmark --count 500 --json

# Start MCP 2026-07-28 stdio server
wbcsd-pact-v3-pcf-gate-mcp
```

## When NOT to Use

- **Not a Life Cycle Assessment (LCA) Calculation Engine**: This gate validates and migrates declared PCF payloads; it does not compute cradle-to-gate emission factors from bill-of-materials or ecoinvent/GaBi databases.
- **Not an Accredited Third-Party Assurance Provider**: A passing `audit-dqi` or `validate` result checks schema and domain invariants under Pathfinder v3.0, but does not replace ISO 14067 / GHG Protocol verification by an accredited body.
- **Not a Custody/Hosting Exchange**: It is a stateless pre-flight gate and does not store supplier credentials, OAuth tokens, or hosted PCF catalogs.

## Development & Verification

```bash
cargo test --manifest-path rust/Cargo.toml
cargo build --release --manifest-path rust/Cargo.toml
PYTHONPATH=src pytest -q -W error
ruff check .
mypy --strict src
bandit -q -r src
```

## Licensing

- Open-source core: [Apache-2.0](LICENSE) (see also [NOTICE](NOTICE))
- Commercial Enterprise tier (`$149/mo`, `200+` employees): [LICENSE-COMMERCIAL.md](LICENSE-COMMERCIAL.md)
