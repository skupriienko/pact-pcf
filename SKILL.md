---
name: wbcsd-pact-v3-pcf-gate
description: Validate WBCSD PACT Pathfinder v3.0 ProductFootprints, CloudEvents (/3/events), DQI/assurance, and migrate v2.x payloads to v3.0.0.
---

# WBCSD PACT Pathfinder v3.0 (PCF) Gate (`wbcsd-pact-v3-pcf-gate`)

## Capabilities

- **Validate `/3/footprints` & `ProductFootprint`**: Enforces `specVersion == "3.0.0"`, post-`2026-04-01` v2.x deprecation detection, UUIDv4, `declaredUnit` enum, `unitaryProductAmount > 0`, `referencePeriodStart < referencePeriodEnd`, `geographyCountry` vs `geographyRegionOrSubregion` mutual exclusivity, and `ipccCharacterizationFactorsSources` (`AR6`/`AR5`).
- **Biogenic & Boundary Gate**: Enforces `pCfExcludingBiogenic >= 0`, `fossilGhgEmissions >= 0`, `biogenicCarbonContent >= 0`, `biogenicCarbonWithdrawal <= 0`, `exemptedEmissionsPercent <= 5.0%` + mandatory justification, and `packagingEmissionsIncluded` coherence.
- **DQI & Assurance Audit**: Validates `coveragePercent` (`0..100`), 5 DQR dimensions (`1.0..3.0`), and third-party `assurance` typing.
- **CloudEvents `/3/events`**: Validates `specversion: "1.0"` and `org.wbcsd.pact.ProductFootprint.*` event envelopes.
- **Deterministic `v2.x -> v3.0.0` Migrator**: Converts legacy PACT v2.x payloads to Pathfinder v3.0.0.

## CLI & MCP Usage

```bash
wbcsd-pact-v3-pcf-gate validate footprint.json --json
wbcsd-pact-v3-pcf-gate validate-events event.json --json
wbcsd-pact-v3-pcf-gate migrate-v2-to-v3 v2_footprint.json --json
wbcsd-pact-v3-pcf-gate audit-dqi footprint.json --json
wbcsd-pact-v3-pcf-gate-mcp
```
