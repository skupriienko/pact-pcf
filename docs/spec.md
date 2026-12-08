# `pact-pcf` Technical Specification

## 1. Purpose
`pact-pcf` is a pre-flight validation, migration, and data-quality gate for WBCSD PACT Pathfinder v3.0 (`specVersion: "3.0.0"`) Product Carbon Footprint (PCF) payloads and CloudEvents `/3/events` envelopes. It catches schema, boundary, biogenic/fossil accounting, and DQI/assurance defects before payloads are exchanged with Scope 3 supply-chain partners.

## 2. Core Components
- **`PactV3Validator` (`src/pact_pcf/validator.py`)**: Validates `ProductFootprint`, `CarbonFootprint`, UUIDv4 identifiers, `declaredUnit` enums, `referencePeriodStart < referencePeriodEnd`, geography mutual exclusivity, `ipccCharacterizationFactorsSources`, biogenic/fossil GHG rules, and `exemptedEmissionsPercent <= 5.0%`.
- **DQI & Assurance Auditor**: Checks `coveragePercent`, 5 DQR dimensions (`1.0..3.0`), composite DQR tiering, and third-party `assurance` fields.
- **CloudEvents Validator**: Enforces `org.wbcsd.pact.ProductFootprint.*` CloudEvents v1.0 envelope compliance.
- **v2.x -> v3.0.0 Migrator (`src/pact_pcf/migrator.py`)**: Deterministically upgrades Pathfinder v2.x payloads to `3.0.0` with a structured change log.
- **Safe Rust Worker (`rust/`)**: `#![forbid(unsafe_code)]` persistent `--worker` JSON-line stdio IPC binary (`wbcsd-pact-worker`) with pure-Python fallback.
- **CLI & MCP (`src/pact_pcf/cli.py`, `src/pact_pcf/mcp_server.py`)**: `pact-pcf` CLI and `pact-pcf-mcp` server.

## 3. Verification Invariants
1. Pure-stdlib Python fallback ensures identical validation results even if the Rust worker binary is absent.
2. Post-`2026-04-01` v2.x payloads are flagged with explicit deprecation diagnostics.
3. Zero external network calls; all validation and migration run locally.
