# pact-pcf — Competitive Research

## Executive Summary

With **WBCSD PACT Methodology v3.0** (launched **30 April 2025**) superseding Pathfinder v2.x, Scope 3 Category 1 supply-chain carbon exchanges require immutable `ProductFootprint` objects (`specVersion: "3.0.0"`), dual-reported biogenic/fossil GHG metrics, `exemptedEmissionsPercent <= 5.0%`, DQR dimensions (`1.0..3.0`), and `application/cloudevents+json` envelopes for `/3/events`.

The ecosystem divides into **official WBCSD conformance testbeds** (**`wbcsd/pact-api-testbed`**, **`wbcsd/pact-conformance-service`**) and **enterprise sustainability/LCA platforms** (**Watershed**, **Persefoni**, **Sphera**, **EcoVadis**). `pact-pcf` (`v1.0.2`) fills the zero-dependency, offline Python pre-flight niche—validating v3.0 payloads, migrating legacy v2.x records with an audit trail, and auditing DQR locally with zero data egress and an optional `#![forbid(unsafe_code)]` Rust worker.

## Key Research Findings

1. **WBCSD PACT Methodology v3.0 Launched April 2025**: PACT v3.0 bridges **ISO 14067** and the **GHG Protocol Product Standard**, expanding coverage to land-sector emissions/removals, electricity accounting (PPAs/EACs), CCUS, and service-based businesses (https://www.wbcsd.org/actions/pact-methodology-v3/).
2. **Breaking Changes from v2.x to v3.0 Require Deterministic Migration**: PACT v3.0 introduced immutable footprints (updates require new UUIDs with `precedingPfIds`), replaced OData `$filter` with explicit query parameters, and mandated CloudEvents for async notifications (https://github.com/wbcsd/data-exchange-protocol).
3. **Official WBCSD Testbed Requires Node.js & Live Endpoints**: `wbcsd/pact-api-testbed` (`npx @wbcsd/pact-api-testbed`) tests live HTTP routes, auth flows, and callbacks against a YAML config—ideal for final server conformance, but heavier than an offline library validator (https://github.com/wbcsd/pact-api-testbed).
4. **Enterprise Platforms Focus on Modeling & Supplier Networks**: **Watershed** pairs AI research agents with *ecoinvent* databases, **Sphera** provides industrial GaBi LCA rigor, **Persefoni** emphasizes financial-grade regulatory disclosures, and **EcoVadis** leverages its global B2B network for primary PCF exchange (https://watershed.com/, https://sphera.com/, https://www.persefoni.com/, https://ecovadis.com/).
5. **Dual-Reporting for Biogenic Carbon Prevents Premature Claims**: Aligned with **ISO 14067**, PACT v3.0 mandates reporting metrics both excluding and including biogenic CO₂ uptake—making automated pre-flight checks essential before sharing data downstream (https://www.carbon-transparency.org/).
6. **Air-Gapped Supplier Data Needs Offline Validation**: Manufacturing bill-of-materials and emission factors are commercially sensitive; running `pact-pcf` locally guarantees zero cloud upload during CI/CD checks.

## Competitor Profiles

### 1. `wbcsd/pact-api-testbed` (Official OSS)
- **Category**: Automated API conformance test harness from WBCSD (https://github.com/wbcsd/pact-api-testbed).
- **Strengths**: Official community testbed verifying live HTTP REST routes, OAuth/auth flows, filters, pagination, and CloudEvents callbacks.
- **Limitations**: Requires Node.js/npm and a running HTTP server; does not provide a Python SDK, v2.x -> v3.0 payload migrator, or stdio MCP server.

### 2. `wbcsd/pact-conformance-service` (Official OSS)
- **Category**: Codebase behind the official PACT Conformance platform (`services.carbon-transparency.org`, https://github.com/wbcsd/pact-conformance-service).
- **Strengths**: Authoritative verification rules for obtaining official "PACT Conformant" software status.
- **Limitations**: Designed for certification workflows against hosted endpoints rather than lightweight offline Python CI validation.

### 3. Watershed (*Product Footprints*)
- **Category**: Enterprise AI-assisted climate & PCF platform (https://watershed.com/).
- **Strengths**: Uses AI agents plus *ecoinvent* and sector LCA databases to generate PACT-conformant PCFs and simulate procurement changes.
- **Limitations**: Full commercial platform requiring cloud data ingestion; overkill for deterministic schema validation and v2 -> v3 migration.

### 4. Sphera (*LCA for Experts / Supply Chain Sustainability*)
- **Category**: Industrial LCA & supplier sustainability suite (https://sphera.com/).
- **Strengths**: Deep GaBi industrial LCA databases for chemicals, automotive, and heavy manufacturing, plus Pathfinder-aligned supplier collection.
- **Limitations**: Heavyweight enterprise licensing and practitioner workflow; not an embeddable zero-dependency Python validator.

### 5. Persefoni
- **Category**: Enterprise carbon accounting & disclosure platform (https://www.persefoni.com/).
- **Strengths**: Financial-grade audit readiness aligned with CSRD, SEC, ISSB, and PCAF frameworks.
- **Limitations**: Focused on corporate/portfolio accounting rather than local PACT v3.0 JSON/CloudEvents pre-flight checks.

### 6. EcoVadis (*PCF Data Exchange*)
- **Category**: B2B supplier rating & primary PCF exchange network (https://ecovadis.com/).
- **Strengths**: Massive global network of rated suppliers enabling primary product-footprint sharing at scale.
- **Limitations**: Commercial network platform requiring cloud uploads rather than a local offline CI gate.

## Multi-Dimensional Comparison Matrix

| Dimension | `pact-pcf` | `wbcsd/pact-api-testbed` | Watershed | Sphera (GaBi) | Persefoni | EcoVadis |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Primary Job** | Offline v3 validator & migrator | Live API testbed | AI PCF modeling | Industrial LCA | Enterprise carbon | B2B PCF network |
| **v2.x -> v3.0 Migration** | Built-in + audit trail | No | Managed | Managed | No | No |
| **Biogenic / Fossil Rules** | Built-in (`validator.py`) | API checks | Built-in | Built-in | Corporate | Exchange |
| **DQR Scoring (`1.0..3.0`)** | Built-in | Schema check | Built-in | Built-in | Framework | Scorecard |
| **CloudEvents `/3/events`** | Built-in | Built-in | Platform | Platform | No | Platform |
| **Offline / Zero Egress** | Yes (100% local) | Local CLI | No (cloud) | Hybrid / cloud | No (cloud) | No (cloud) |
| **Runtime Dependencies** | `0` (pure stdlib) | Node.js / npm | Cloud platform | Enterprise suite | Cloud platform | B2B network |
| **Safe Rust Worker** | `#![forbid(unsafe_code)]` | No | No | No | No | No |
| **Stdio MCP Server** | Built-in (`pact-pcf-mcp`) | None | None | None | None | None |
| **Official Certification** | No (pre-flight) | Yes (testbed) | Platform | Platform | Platform | Network |
| **License / Cost** | Apache-2.0 / Commercial | Open source | Commercial | Commercial | Commercial | Commercial |

## Architectural Differentiators

- **Pre-Flight Migration + Validation**: Unifies `migrate_v2_to_v3()` (with field-level audit trail) and `PactV3Validator` in a single zero-dependency Python package.
- **100% Local Privacy**: Sensitive supplier emission factors and BoM metadata never leave CI runners or air-gapped environments.
- **Safe Rust Performance**: Optional `wbcsd-pact-worker` (`#![forbid(unsafe_code)]`) runs persistent JSON-line stdio IPC with exact pure-Python fallback.

## When Competitors Are Strictly Superior

- Choose **`wbcsd/pact-api-testbed` / `pact-conformance-service`** when certifying **live HTTP `/3/footprints` API endpoints** for official PACT Conformant status.
- Choose **Watershed** when you want **AI-assisted portfolio PCF modeling** linked to *ecoinvent* databases and procurement simulations.
- Choose **Sphera (`LCA for Experts` / GaBi)** when **technical LCA practitioners** need verified industrial manufacturing databases and EPDs.
- Choose **Persefoni** when prioritizing **financial-grade corporate disclosures** (CSRD, SEC, ISSB, PCAF).
- Choose **EcoVadis** when **engaging thousands of B2B suppliers** to collect primary product footprint data across an existing network.

## Evaluation Methodology

Each tool was evaluated on documented upstream capabilities: PACT v3.0 compliance, v2 -> v3 migration, DQR/biogenic rules, CloudEvents support, data-egress posture, and operational footprint. No synthetic latency benchmarks against external hosted platforms are claimed.

## Deep-Dive Trade-Offs: Local Pre-Flight vs. Hosted Exchange

1. **Catching Schema Drift Before Partner Rejection**: Validating `specVersion: "3.0.0"`, `exemptedEmissionsPercent <= 5.0%`, and DQR bounds locally prevents silent Scope 3 data loss at partner gateways.
2. **Offline Security vs. Network Reach**: `pact-pcf` guarantees zero egress; pair it with `wbcsd/pact-api-testbed` when testing live HTTP server routes.

## Maintenance & Update Cadence

- **Quarterly**: Track `wbcsd/data-exchange-protocol` releases and ISO/GHG Protocol Joint Working Group updates.
- **Per Release**: Re-run `pytest -q --repos pact-pcf` alongside `pytest -v --strict-markers`.

## Frequently Asked Questions (FAQ)

**Q: Does `pact-pcf` replace `wbcsd/pact-api-testbed`?**
No. Use `pact-pcf` for offline payload validation, v2 -> v3 migration, and DQR auditing in Python/CI; use `wbcsd/pact-api-testbed` to test live HTTP endpoints for official conformance.

**Q: Does `pact-pcf` ingest ILCD or EcoSpold XML directly?**
No. Convert non-PACT LCA XML formats to Pathfinder JSON before validating with `pact-pcf`.

**Q: Why zero Python runtime dependencies?**
Pure Python 3.11+ stdlib eliminates supply-chain churn and lets sustainability pipelines run cleanly inside restricted CI runners.

## Summary Recommendation

- **Offline Validation, Migration & DQI**: Adopt `pact-pcf` (`pip install -e .`).
- **Official API Conformance Testing**: Pair with `wbcsd/pact-api-testbed`.
- **Enterprise Modeling / Supplier Engagement**: Choose **Watershed**, **Sphera**, **Persefoni**, or **EcoVadis**.

## Sources & References

1. WBCSD PACT Methodology v3.0: https://www.wbcsd.org/actions/pact-methodology-v3/
2. WBCSD Data Exchange Protocol (`data-exchange-protocol`): https://github.com/wbcsd/data-exchange-protocol
3. WBCSD PACT API Testbed (`pact-api-testbed`): https://github.com/wbcsd/pact-api-testbed
4. WBCSD PACT Conformance Service: https://github.com/wbcsd/pact-conformance-service
5. Carbon Transparency (PACT Portal): https://www.carbon-transparency.org/
6. Watershed Product Footprints: https://watershed.com/
7. Sphera Sustainability & LCA: https://sphera.com/
8. Persefoni Carbon Accounting: https://www.persefoni.com/
9. EcoVadis PCF Data Exchange: https://ecovadis.com/

*Maintained in `skupriienko/pact-pcf` under Apache-2.0.*

## Glossary

- **BOM**: Bill of Materials representing upstream component inputs in a product footprint.
- **CCUS**: Carbon Capture, Utilization, and Storage (explicitly addressed in PACT v3.0).
- **CSRD / CBAM**: EU Corporate Sustainability Reporting Directive & Carbon Border Adjustment Mechanism.
- **EAC / PPA**: Energy Attribute Certificate / Power Purchase Agreement.
- **LUC**: Land-Use Change emissions accounted for in PACT Methodology v3.0.
