"""WBCSD PACT Pathfinder v3.0 (PCF) & CloudEvents Pre-Flight Gate."""

from __future__ import annotations

from .license_guard import LicenseStatus, check_license, require_commercial_license
from .migrator import migrate_v2_to_v3
from .models import (
    CLOUDEVENT_TYPES,
    DECLARED_UNITS,
    DQR_DIMENSIONS,
    IPCC_SOURCES,
    PACT_V3_RULES,
    PACT_V3_SPEC_VERSION,
    V2_DEPRECATION_DATE,
    DqiAuditReport,
    MigrationResult,
    ValidationIssue,
    ValidationReport,
)
from .validator import PactV3Validator

__version__ = "1.0.2"

__all__ = [
    "CLOUDEVENT_TYPES",
    "DECLARED_UNITS",
    "DQR_DIMENSIONS",
    "DqiAuditReport",
    "IPCC_SOURCES",
    "LicenseStatus",
    "MigrationResult",
    "PACT_V3_RULES",
    "PACT_V3_SPEC_VERSION",
    "PactV3Validator",
    "V2_DEPRECATION_DATE",
    "ValidationIssue",
    "ValidationReport",
    "__version__",
    "check_license",
    "migrate_v2_to_v3",
    "require_commercial_license",
]
