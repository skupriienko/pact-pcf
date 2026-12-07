# Commercial License & Community Seed Grant (`LICENSE-COMMERCIAL.md`)

**Copyright (c) 2026 Serhii Kupriienko (`wbcsd-pact-v3-pcf-gate`). All rights reserved.**

This repository operates under an **Open-Core Dual-Contour Model** combining an open-source core (**`Apache-2.0`**, [`LICENSE`](LICENSE)) with a commercial **Common Paper Software License Agreement (Version 1.0)** Cover Page (`$149/mo` Enterprise tier).

---

## 1. Permanently Open-Source Core (`Apache-2.0`)

The following core components remain permanently free and open-source under the **Apache License, Version 2.0** ([`LICENSE`](LICENSE)):

- Local CLI commands (`wbcsd-pact-v3-pcf-gate validate`, `validate-events`, `migrate-v2-to-v3`, `audit-dqi`, `benchmark`)
- Stateless WBCSD PACT Pathfinder v3.0 `PactV3Validator` and `migrate_v2_to_v3` migrator
- Pure Safe Rust worker (`rust/src/lib.rs`, `wbcsd-pact-worker`)

---

## 2. Common Paper Software License Agreement (v1.0) — Commercial Tiers

### 2.1 Community Seed Grant (`$0/mo`, `< 200` Employees — Free)
Licensor grants a **no-cost Community Seed License** for internal use (`WBCSD_PACT_ENFORCE_LICENSE=0`) to individual developers, academic researchers, and commercial organizations with strictly **fewer than 200 employees** and **less than $10M USD** annual gross revenue.

### 2.2 Commercial Enterprise Subscription (`$149.00/mo` per Workspace / Gateway)
A paid commercial subscription (**`$149.00/month` per workspace/gateway**, `pact_live_...` token supplied via `WBCSD_PACT_LICENSE_KEY` when `WBCSD_PACT_ENFORCE_LICENSE=1`) is required for organizations with **200+ employees** or **`>= $10M USD`** annual gross revenue, or for multi-tenant SaaS/hosted PCF exchange gateways.

### 2.3 General Cap Amount
Licensor's total cumulative liability shall not exceed 100% of subscription fees paid in the preceding twelve (12) months (or `$100.00 USD` for `$0` Community Seed use).

---

## 3. Additional Conditions (`"AS IS"` Disclaimer)

`wbcsd-pact-v3-pcf-gate` is a technical pre-flight validator and deterministic migrator. Passing validation (`valid: true`) does not constitute third-party assurance under ISO 14067 / GHG Protocol or replace accredited verification. THE SOFTWARE IS PROVIDED `"AS IS"` WITHOUT WARRANTIES OF ANY KIND.
