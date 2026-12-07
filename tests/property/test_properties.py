"""Property-based deterministic tests for wbcsd-pact-v3-pcf-gate."""

from __future__ import annotations

import copy
import uuid
from typing import Any

import pytest

from wbcsd_pact_v3_pcf_gate import PactV3Validator, migrate_v2_to_v3
from wbcsd_pact_v3_pcf_gate.models import DECLARED_UNITS


@pytest.mark.parametrize("unit", sorted(DECLARED_UNITS))
def test_all_declared_units_accepted(valid_v3_footprint: dict[str, Any], unit: str) -> None:
    fp = copy.deepcopy(valid_v3_footprint)
    fp["pcf"]["declaredUnit"] = unit
    with PactV3Validator(use_rust=False) as validator:
        report = validator.validate_footprint(fp)
    assert report.valid


@pytest.mark.parametrize("bad_amount", [0, 0.0, -1.0, float("nan"), float("inf"), "1.0", True])
def test_invalid_unitary_amounts_rejected(valid_v3_footprint: dict[str, Any], bad_amount: Any) -> None:
    fp = copy.deepcopy(valid_v3_footprint)
    fp["pcf"]["unitaryProductAmount"] = bad_amount
    with PactV3Validator(use_rust=False) as validator:
        report = validator.validate_footprint(fp)
    assert not report.valid
    assert any(i.code == "PACT-003" for i in report.issues)


def test_migration_is_idempotent(valid_v2_footprint: dict[str, Any]) -> None:
    first = migrate_v2_to_v3(valid_v2_footprint)
    second = migrate_v2_to_v3(first.payload)
    assert first.payload == second.payload
    assert second.changes == []


def test_uuid_v4_rejects_v1_and_v5(valid_v3_footprint: dict[str, Any]) -> None:
    for non_v4 in (str(uuid.uuid1()), str(uuid.uuid5(uuid.NAMESPACE_DNS, "example.com"))):
        fp = copy.deepcopy(valid_v3_footprint)
        fp["id"] = non_v4
        with PactV3Validator(use_rust=False) as validator:
            report = validator.validate_footprint(fp)
        assert not report.valid
        assert any(i.code == "PACT-002" for i in report.issues)
