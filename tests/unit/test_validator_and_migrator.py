"""Unit tests for PACT v3.0 validator, DQI/assurance, CloudEvents, migrator, and license guard."""

from __future__ import annotations

import copy
import hashlib
import hmac
import uuid
from datetime import date
from typing import Any

import pytest

from wbcsd_pact_v3_pcf_gate import (
    PactV3Validator,
    check_license,
    migrate_v2_to_v3,
    require_commercial_license,
)


def test_valid_v3_footprint_passes(valid_v3_footprint: dict[str, Any]) -> None:
    with PactV3Validator(use_rust=False) as validator:
        report = validator.validate_footprint(valid_v3_footprint, reference_date=date(2026, 5, 1))
    assert report.valid
    assert report.error_count == 0
    assert report.footprints_checked == 1


def test_v2_deprecation_post_cutoff_is_error_and_pre_cutoff_is_warning(
    valid_v2_footprint: dict[str, Any],
) -> None:
    with PactV3Validator(use_rust=False) as validator:
        post_report = validator.validate_footprint(valid_v2_footprint, reference_date=date(2026, 4, 2))
        pre_report = validator.validate_footprint(valid_v2_footprint, reference_date=date(2026, 3, 31))

    assert not post_report.valid
    assert any(i.code == "V2_DEPRECATED" and i.severity == "error" for i in post_report.issues)
    assert any(i.code == "V2_DEPRECATED" and i.severity == "warning" for i in pre_report.issues)


def test_geography_mutual_exclusivity_and_formats(valid_v3_footprint: dict[str, Any]) -> None:
    fp = copy.deepcopy(valid_v3_footprint)
    fp["pcf"]["geographyRegionOrSubregion"] = "Europe"
    with PactV3Validator(use_rust=False) as validator:
        report = validator.validate_footprint(fp)
    assert not report.valid
    assert any(i.code == "PACT-005" for i in report.issues)

    fp2 = copy.deepcopy(valid_v3_footprint)
    fp2["pcf"].pop("geographyCountry")
    fp2["pcf"]["geographyRegionOrSubregion"] = "Europe"
    with PactV3Validator(use_rust=False) as validator:
        report2 = validator.validate_footprint(fp2)
    assert report2.valid


def test_biogenic_exempted_and_packaging_gates(valid_v3_footprint: dict[str, Any]) -> None:
    fp = copy.deepcopy(valid_v3_footprint)
    fp["pcf"]["biogenicCarbonWithdrawal"] = 0.25  # invalid > 0
    fp["pcf"]["exemptedEmissionsPercent"] = 5.5  # invalid > 5.0
    fp["pcf"]["packagingEmissionsIncluded"] = False
    fp["pcf"]["packagingGhgEmissions"] = 0.1  # incoherent

    with PactV3Validator(use_rust=False) as validator:
        report = validator.validate_footprint(fp)
    codes = {i.code for i in report.issues}
    assert "PACT-007" in codes
    assert "EXEMPTED_EMISSIONS_EXCEEDED" in codes
    assert "PACKAGING_COHERENCE_ERROR" in codes


def test_exempted_emissions_requires_description(valid_v3_footprint: dict[str, Any]) -> None:
    fp = copy.deepcopy(valid_v3_footprint)
    fp["pcf"]["exemptedEmissionsPercent"] = 2.0
    fp["pcf"]["exemptedEmissionsDescription"] = "   "
    with PactV3Validator(use_rust=False) as validator:
        report = validator.validate_footprint(fp)
    assert not report.valid
    assert any(i.code == "PACT-008" for i in report.issues)


def test_dqi_audit_and_assurance_validation(valid_v3_footprint: dict[str, Any]) -> None:
    with PactV3Validator(use_rust=False) as validator:
        audit = validator.audit_dqi(valid_v3_footprint)
    assert audit.valid
    assert audit.quality_tier == "High"
    assert audit.assurance_verified
    assert audit.mean_dqr is not None and 1.0 <= audit.mean_dqr <= 1.5


def test_cloudevent_validation() -> None:
    event = {
        "specversion": "1.0",
        "id": str(uuid.uuid4()),
        "source": "https://api.example.com/pact/3",
        "type": "org.wbcsd.pact.ProductFootprint.PublishedEvent.3",
        "time": "2026-05-01T12:00:00Z",
        "datacontenttype": "application/json",
        "data": {"pfIds": [str(uuid.uuid4())]},
    }
    with PactV3Validator(use_rust=False) as validator:
        ok = validator.validate_cloud_event(event)
        assert ok.valid

        bad = copy.deepcopy(event)
        bad["type"] = "com.other.Event"
        bad["datacontenttype"] = "text/plain"
        err = validator.validate_cloud_event(bad)
        assert not err.valid
        assert err.error_count >= 2


def test_v2_to_v3_migration_produces_valid_v3(valid_v2_footprint: dict[str, Any]) -> None:
    res = migrate_v2_to_v3(valid_v2_footprint)
    assert res.migrated_count == 1
    assert res.target_version == "3.0.0"
    with PactV3Validator(use_rust=False) as validator:
        report = validator.validate_footprint(res.payload, reference_date=date(2026, 6, 1))
    assert report.valid, f"Unexpected issues: {report.issues}"


def test_license_guard_community_and_commercial() -> None:
    free = check_license(enforce=False)
    assert free.valid
    assert free.tier == "community_seed_apache2"

    secret = "test-signing-secret"
    payload = "org_acme_2026"
    sig = hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    good_token = f"{payload}.{sig}"
    pro = require_commercial_license(token=good_token, signing_secret=secret, enforce=True)
    assert pro.valid
    assert pro.price_monthly_usd == 149

    with pytest.raises(PermissionError):
        require_commercial_license(token="bad.token", signing_secret=secret, enforce=True)
