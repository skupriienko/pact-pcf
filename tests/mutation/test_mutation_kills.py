"""Mutation-killing boundary tests for critical numeric and temporal thresholds."""

from __future__ import annotations

import copy
from datetime import date
from typing import Any

from wbcsd_pact_v3_pcf_gate import PactV3Validator


def test_exempted_emissions_exact_5_percent_boundary(valid_v3_footprint: dict[str, Any]) -> None:
    fp_ok = copy.deepcopy(valid_v3_footprint)
    fp_ok["pcf"]["exemptedEmissionsPercent"] = 5.0
    fp_ok["pcf"]["exemptedEmissionsDescription"] = "Exactly 5% boundary."

    fp_bad = copy.deepcopy(valid_v3_footprint)
    fp_bad["pcf"]["exemptedEmissionsPercent"] = 5.0001
    fp_bad["pcf"]["exemptedEmissionsDescription"] = "Just over 5% boundary."

    with PactV3Validator(use_rust=False) as validator:
        assert validator.validate_footprint(fp_ok).valid
        assert not validator.validate_footprint(fp_bad).valid


def test_biogenic_withdrawal_zero_boundary(valid_v3_footprint: dict[str, Any]) -> None:
    fp_ok = copy.deepcopy(valid_v3_footprint)
    fp_ok["pcf"]["biogenicCarbonWithdrawal"] = 0.0

    fp_bad = copy.deepcopy(valid_v3_footprint)
    fp_bad["pcf"]["biogenicCarbonWithdrawal"] = 0.0001

    with PactV3Validator(use_rust=False) as validator:
        assert validator.validate_footprint(fp_ok).valid
        assert not validator.validate_footprint(fp_bad).valid


def test_reference_period_equal_timestamps_rejected(valid_v3_footprint: dict[str, Any]) -> None:
    fp = copy.deepcopy(valid_v3_footprint)
    fp["pcf"]["referencePeriodEnd"] = fp["pcf"]["referencePeriodStart"]
    with PactV3Validator(use_rust=False) as validator:
        report = validator.validate_footprint(fp)
    assert not report.valid
    assert any(i.code == "PACT-004" for i in report.issues)


def test_v2_cutoff_exact_date_2026_04_01(valid_v2_footprint: dict[str, Any]) -> None:
    with PactV3Validator(use_rust=False) as validator:
        on_cutoff = validator.validate_footprint(valid_v2_footprint, reference_date=date(2026, 4, 1))
        before_cutoff = validator.validate_footprint(valid_v2_footprint, reference_date=date(2026, 3, 31))
    assert not on_cutoff.valid
    assert any(i.code == "V2_DEPRECATED" and i.severity == "error" for i in on_cutoff.issues)
    assert any(i.code == "V2_DEPRECATED" and i.severity == "warning" for i in before_cutoff.issues)
