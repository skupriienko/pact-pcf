"""Example 02: Deterministic v2.x -> v3.0.0 migration and /3/events CloudEvents validation."""

from __future__ import annotations

import json
import uuid

from wbcsd_pact_v3_pcf_gate import PactV3Validator, migrate_v2_to_v3


def main() -> None:
    pf_id = str(uuid.uuid4())
    v2_payload = {
        "id": pf_id,
        "specVersion": "2.1.0",
        "version": 0,
        "created": "2025-11-01T10:00:00Z",
        "status": "Active",
        "companyName": "EuroChem GmbH",
        "companyIds": ["urn:lei:529900T8BM49AURSDO55"],
        "productDescription": "Industrial citric acid monohydrate",
        "productIds": ["urn:gtin:04000000000012"],
        "productNameCompany": "CitricPure 99",
        "pcf": {
            "declaredUnit": "kilogram",
            "unitaryProductAmount": 1.0,
            "fossilGhgEmissions": 1.85,
            "biogenicCarbonWithdrawal": 0.12,
            "packagingEmissionsIncluded": False,
            "geographyCountry": "DE",
            "referencePeriodStart": "2024-01-01T00:00:00Z",
            "referencePeriodEnd": "2024-12-31T23:59:59Z",
            "characterizationFactors": "AR6",
            "crossSectoralStandardsUsed": ["GHG Protocol Product standard"],
        },
    }

    migrated = migrate_v2_to_v3(v2_payload)
    event = {
        "specversion": "1.0",
        "id": str(uuid.uuid4()),
        "source": "https://api.eurochem.example/pact/3",
        "type": "org.wbcsd.pact.ProductFootprint.PublishedEvent.3",
        "time": "2026-05-01T12:00:00Z",
        "datacontenttype": "application/json",
        "data": {"pfIds": [pf_id]},
    }

    with PactV3Validator() as validator:
        fp_report = validator.validate_footprint(migrated.payload)
        ev_report = validator.validate_cloud_event(event)

    print("Migration changes:", json.dumps(migrated.changes, indent=2))
    print("Migrated footprint valid:", fp_report.valid)
    print("CloudEvent valid:", ev_report.valid)
    if not fp_report.valid or not ev_report.valid:
        raise RuntimeError("Pipeline validation failed unexpectedly.")


if __name__ == "__main__":
    main()
