"""Shared pytest fixtures for wbcsd-pact-v3-pcf-gate 5-tier test suite."""

from __future__ import annotations

import copy
import uuid
from typing import Any

import pytest


@pytest.fixture()
def valid_v3_footprint() -> dict[str, Any]:
    """Return a canonical valid WBCSD PACT Pathfinder v3.0 ProductFootprint."""
    return {
        "id": str(uuid.uuid4()),
        "specVersion": "3.0.0",
        "version": 0,
        "created": "2026-05-01T12:00:00Z",
        "status": "Active",
        "companyName": "Nordic Steel AB",
        "companyIds": ["urn:lei:5493001KJTIIGC8Y1R12"],
        "productDescription": "Hot-rolled low-carbon steel coil",
        "productIds": ["urn:gtin:07350000000018"],
        "productNameCompany": "NordicGreen Coil S355",
        "pcf": {
            "declaredUnit": "kilogram",
            "unitaryProductAmount": 1.0,
            "pCfExcludingBiogenic": 1.42,
            "pCfIncludingBiogenic": 1.38,
            "fossilGhgEmissions": 1.42,
            "biogenicCarbonContent": 0.01,
            "biogenicCarbonWithdrawal": -0.04,
            "exemptedEmissionsPercent": 1.5,
            "exemptedEmissionsDescription": "Minor ancillary fasteners (<1.5%).",
            "packagingEmissionsIncluded": True,
            "packagingGhgEmissions": 0.03,
            "geographyCountry": "SE",
            "referencePeriodStart": "2025-01-01T00:00:00Z",
            "referencePeriodEnd": "2025-12-31T23:59:59Z",
            "ipccCharacterizationFactorsSources": ["AR6"],
            "dqi": {
                "coveragePercent": 92.5,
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
                "completedAt": "2026-04-15T10:00:00Z",
            },
        },
    }


@pytest.fixture()
def valid_v2_footprint(valid_v3_footprint: dict[str, Any]) -> dict[str, Any]:
    """Return a legacy PACT v2.1.0 ProductFootprint suitable for v2->v3 migration."""
    fp = copy.deepcopy(valid_v3_footprint)
    fp["specVersion"] = "2.1.0"
    pcf = fp["pcf"]
    pcf.pop("ipccCharacterizationFactorsSources", None)
    pcf.pop("pCfExcludingBiogenic", None)
    pcf.pop("pCfIncludingBiogenic", None)
    pcf["characterizationFactors"] = "AR6"
    pcf["crossSectoralStandardsUsed"] = ["GHG Protocol Product standard"]
    pcf["biogenicCarbonWithdrawal"] = 0.04  # legacy positive sign
    return fp
