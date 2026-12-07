"""Example 03: Edge cases (boundary gate rejections) and batch throughput benchmark."""

from __future__ import annotations

import time
import uuid

from wbcsd_pact_v3_pcf_gate import PactV3Validator


def main() -> None:
    invalid_fp = {
        "id": str(uuid.uuid4()),
        "specVersion": "2.2.0",
        "version": 0,
        "created": "2026-06-01T00:00:00Z",
        "status": "Active",
        "companyName": "BadData Corp",
        "companyIds": ["urn:custom:1"],
        "productDescription": "Test widget",
        "productIds": ["urn:custom:widget-1"],
        "productNameCompany": "Widget",
        "pcf": {
            "declaredUnit": "piece",
            "unitaryProductAmount": 1.0,
            "pCfExcludingBiogenic": 3.0,
            "fossilGhgEmissions": 3.0,
            "biogenicCarbonWithdrawal": 0.5,  # Invalid: must be <= 0
            "exemptedEmissionsPercent": 6.5,  # Invalid: > 5.0%
            "packagingEmissionsIncluded": False,
            "packagingGhgEmissions": 0.4,  # Invalid: incoherent with False
            "geographyCountry": "DE",
            "geographyRegionOrSubregion": "Europe",  # Invalid: mutually exclusive
            "referencePeriodStart": "2026-01-01T00:00:00Z",
            "referencePeriodEnd": "2025-01-01T00:00:00Z",  # Invalid: start >= end
            "ipccCharacterizationFactorsSources": ["AR6"],
        },
    }

    with PactV3Validator() as validator:
        report = validator.validate_footprint(invalid_fp)
        print(f"Detected {report.error_count} errors as expected:")
        for issue in report.issues:
            print(f"  - [{issue.code}] {issue.path}: {issue.message}")
        if report.valid or report.error_count < 5:
            raise RuntimeError("Expected boundary rejections did not trigger.")

        valid_template = {
            "id": str(uuid.uuid4()),
            "specVersion": "3.0.0",
            "version": 0,
            "created": "2026-05-01T00:00:00Z",
            "status": "Active",
            "companyName": "Bench Corp",
            "companyIds": ["urn:custom:bench"],
            "productDescription": "Bench item",
            "productIds": ["urn:custom:item"],
            "productNameCompany": "BenchItem",
            "pcf": {
                "declaredUnit": "kilogram",
                "unitaryProductAmount": 1.0,
                "pCfExcludingBiogenic": 1.0,
                "fossilGhgEmissions": 1.0,
                "packagingEmissionsIncluded": False,
                "geographyCountry": "US",
                "referencePeriodStart": "2025-01-01T00:00:00Z",
                "referencePeriodEnd": "2025-12-31T23:59:59Z",
                "ipccCharacterizationFactorsSources": ["AR6"],
            },
        }
        batch = {"data": [dict(valid_template) for _ in range(200)]}
        t0 = time.perf_counter()
        batch_report = validator.validate_footprints_response(batch)
        ms = (time.perf_counter() - t0) * 1000.0
        print(f"Batch 200 footprints: valid={batch_report.valid}, engine={batch_report.engine}, elapsed={ms:.2f}ms")
        if not batch_report.valid:
            raise RuntimeError("Batch benchmark validation failed unexpectedly.")


if __name__ == "__main__":
    main()
