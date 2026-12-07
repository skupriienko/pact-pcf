"""Example 01: Quickstart validation and DQI audit for a WBCSD PACT v3.0 ProductFootprint."""

from __future__ import annotations

import json
import uuid

from wbcsd_pact_v3_pcf_gate import PactV3Validator


def main() -> None:
    footprint = {
        "id": str(uuid.uuid4()),
        "specVersion": "3.0.0",
        "version": 1,
        "created": "2026-05-10T08:30:00Z",
        "status": "Active",
        "companyName": "Nordic Materials AB",
        "companyIds": ["urn:lei:5493001KJTIIGC8Y1R12"],
        "productDescription": "Recycled aluminum billet 6060",
        "productIds": ["urn:gtin:07350000000099"],
        "productNameCompany": "EcoBillet 6060",
        "pcf": {
            "declaredUnit": "kilogram",
            "unitaryProductAmount": 1.0,
            "pCfExcludingBiogenic": 2.15,
            "pCfIncludingBiogenic": 2.10,
            "fossilGhgEmissions": 2.15,
            "biogenicCarbonContent": 0.02,
            "biogenicCarbonWithdrawal": -0.05,
            "exemptedEmissionsPercent": 1.2,
            "exemptedEmissionsDescription": "Minor lubricant trace (<1.2%).",
            "packagingEmissionsIncluded": True,
            "packagingGhgEmissions": 0.04,
            "geographyCountry": "SE",
            "referencePeriodStart": "2025-01-01T00:00:00Z",
            "referencePeriodEnd": "2025-12-31T23:59:59Z",
            "ipccCharacterizationFactorsSources": ["AR6"],
            "dqi": {
                "coveragePercent": 95.0,
                "technologicalDQR": 1.2,
                "temporalDQR": 1.1,
                "geographicalDQR": 1.3,
                "completenessDQR": 1.2,
                "reliabilityDQR": 1.4,
            },
            "assurance": {
                "assurance": True,
                "coverage": "product level",
                "level": "reasonable",
                "boundary": "Cradle-to-Gate",
                "providerName": "DNV Business Assurance",
                "completedAt": "2026-04-20T12:00:00Z",
            },
        },
    }

    with PactV3Validator() as validator:
        report = validator.validate_footprint(footprint)
        dqi = validator.audit_dqi(footprint)

    print("Validation:", json.dumps(report.to_dict(), indent=2))
    print("DQI Audit:", json.dumps(dqi.to_dict(), indent=2))
    if not report.valid or not dqi.valid:
        raise RuntimeError("Quickstart validation failed unexpectedly.")


if __name__ == "__main__":
    main()
