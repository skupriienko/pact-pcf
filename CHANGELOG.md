# Changelog

All notable changes to `pact-pcf` will be documented in this file.

## [1.0.2] - 2026-12-12

### Changed
- Standardized CI matrix, packaging floors, 5-tier smoke tests, and release hygiene.

## [1.0.1] - 2026-12-08

### Changed
- Renamed package and repository from `wbcsd-pact-v3-pcf-gate` to `pact-pcf` (`pact_pcf`).
- Polished `README.md` and `pyproject.toml` with pain-first positioning and added `docs/spec.md`.

## [1.0.0] - 2026-12-07

### Added
- **Pathfinder v3.0 (`specVersion: "3.0.0"`) Validator**: Full `ProductFootprint` and `CarbonFootprint` validation with post-`2026-04-01` v2.x deprecation detector, UUIDv4 check, `declaredUnit` enum, `unitaryProductAmount > 0`, `referencePeriodStart < referencePeriodEnd`, `geographyCountry` vs `geographyRegionOrSubregion` mutual exclusivity, and `ipccCharacterizationFactorsSources` (`AR6`/`AR5`).
- **Biogenic vs Fossil GHG & Boundary Gate**: Enforces `pCfExcludingBiogenic`, `pCfIncludingBiogenic`, `fossilGhgEmissions >= 0`, `biogenicCarbonContent >= 0`, `biogenicCarbonWithdrawal <= 0`, `exemptedEmissionsPercent <= 5.0%` with mandatory justification, and `packagingEmissionsIncluded` coherence.
- **DQI & Third-Party Assurance Auditor**: Validates `coveragePercent`, 5 DQR dimensions (`1.0..3.0`), composite DQR quality tiering, and `assurance` typing.
- **CloudEvents `/3/events` Validator**: Validates `org.wbcsd.pact.ProductFootprint.*` CloudEvents v1.0 envelopes.
- **Deterministic `v2.x -> v3.0.0` Migrator**: Converts PACT v2.x payloads to `3.0.0` with full change audit trail.
- **Pure Safe Rust Worker (`wbcsd-pact-worker`)**: `#![forbid(unsafe_code)]` persistent `--worker` JSON-line stdio subprocess IPC with pure-Python fallback.
- **CLI & MCP `2026-07-28` Server**: `pact-pcf` CLI (7 subcommands) and `pact-pcf-mcp` (7 tools, 4 MiB stdin guard).
- **Dual-Contour Licensing**: Apache-2.0 Community Seed (`<200` employees) + `$149/mo` Commercial Enterprise guard.
