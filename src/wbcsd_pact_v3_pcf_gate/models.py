"""Domain models, constants, and validation schemas for WBCSD PACT Pathfinder v3.0."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

PACT_V3_SPEC_VERSION = "3.0.0"
V2_DEPRECATION_DATE = "2026-04-01"

DECLARED_UNITS: frozenset[str] = frozenset(
    {
        "liter",
        "kilogram",
        "cubic meter",
        "kilowatt hour",
        "megajoule",
        "ton kilometer",
        "square meter",
        "piece",
    }
)

IPCC_SOURCES: frozenset[str] = frozenset({"AR6", "AR5"})

UN_REGIONS: frozenset[str] = frozenset(
    {
        "Africa",
        "Americas",
        "Asia",
        "Europe",
        "Oceania",
        "Australia and New Zealand",
        "Central Asia",
        "Eastern Asia",
        "Eastern Europe",
        "Latin America and the Caribbean",
        "Melanesia",
        "Micronesia",
        "Northern Africa",
        "Northern America",
        "Northern Europe",
        "Polynesia",
        "South-eastern Asia",
        "Southern Asia",
        "Southern Europe",
        "Sub-Saharan Africa",
        "Western Asia",
        "Western Europe",
        "Global",
    }
)

FOOTPRINT_STATUSES: frozenset[str] = frozenset({"Active", "Deprecated"})

ASSURANCE_COVERAGE: frozenset[str] = frozenset(
    {"corporate level", "product line", "PCF system", "product level"}
)

ASSURANCE_LEVELS: frozenset[str] = frozenset({"limited", "reasonable"})

ASSURANCE_BOUNDARIES: frozenset[str] = frozenset(
    {"Gate-to-Gate", "Cradle-to-Gate", "Cradle-to-Grave"}
)

DQR_DIMENSIONS: tuple[str, ...] = (
    "technologicalDQR",
    "temporalDQR",
    "geographicalDQR",
    "completenessDQR",
    "reliabilityDQR",
)

CLOUDEVENT_TYPES: frozenset[str] = frozenset(
    {
        "org.wbcsd.pact.ProductFootprint.PublishedEvent.3",
        "org.wbcsd.pact.ProductFootprint.RequestCreatedEvent.3",
        "org.wbcsd.pact.ProductFootprint.RequestFulfilledEvent.3",
        "org.wbcsd.pact.ProductFootprint.RequestRejectedEvent.3",
    }
)

PACT_V3_RULES: tuple[dict[str, str], ...] = (
    {
        "code": "PACT-001",
        "name": "SpecVersionV3AndV2Deprecation",
        "description": "Requires specVersion == '3.0.0' and flags v2.x payloads as deprecated post-2026-04-01.",
    },
    {
        "code": "PACT-002",
        "name": "UuidV4Identifier",
        "description": "Validates ProductFootprint.id as RFC 4122 UUIDv4.",
    },
    {
        "code": "PACT-003",
        "name": "DeclaredUnitAndAmount",
        "description": "Validates declaredUnit enum and strictly positive unitaryProductAmount (> 0).",
    },
    {
        "code": "PACT-004",
        "name": "ReferencePeriodChronology",
        "description": "Validates ISO-8601 timestamps with referencePeriodStart < referencePeriodEnd.",
    },
    {
        "code": "PACT-005",
        "name": "GeographyMutualExclusivity",
        "description": (
            "Enforces mutual exclusivity between geographyCountry (ISO-3166-1 alpha-2) "
            "and geographyRegionOrSubregion."
        ),
    },
    {
        "code": "PACT-006",
        "name": "IpccCharacterizationFactors",
        "description": "Validates ipccCharacterizationFactorsSources contains only AR6 and/or AR5.",
    },
    {
        "code": "PACT-007",
        "name": "BiogenicAndFossilGhgGate",
        "description": (
            "Validates pCfExcludingBiogenic, pCfIncludingBiogenic, fossilGhgEmissions >= 0, "
            "biogenicCarbonContent >= 0, biogenicCarbonWithdrawal <= 0."
        ),
    },
    {
        "code": "PACT-008",
        "name": "ExemptedEmissionsAndPackagingCoherence",
        "description": (
            "Enforces exemptedEmissionsPercent <= 5.0% with mandatory justification when > 0, "
            "and packagingEmissionsIncluded coherence."
        ),
    },
    {
        "code": "PACT-009",
        "name": "DqiAndAssuranceTyping",
        "description": (
            "Validates dqi (coveragePercent 0..100, 5 DQR dimensions 1.0..3.0) "
            "and third-party assurance typing."
        ),
    },
    {
        "code": "PACT-010",
        "name": "CloudEventsV3Envelope",
        "description": "Validates /3/events CloudEvents v1.0 envelope and org.wbcsd.pact.ProductFootprint.* types.",
    },
)


@dataclass(slots=True)
class ValidationIssue:
    """Single deterministic validation finding."""

    code: str
    severity: str
    path: str
    message: str

    def to_dict(self) -> dict[str, Any]:
        """Convert issue to JSON-serializable dictionary."""
        return asdict(self)


@dataclass(slots=True)
class ValidationReport:
    """Result of validating one or more PACT v3.0 ProductFootprints."""

    valid: bool
    spec_version: str
    footprints_checked: int
    error_count: int
    warning_count: int
    engine: str
    issues: list[ValidationIssue] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Convert report to JSON-serializable dictionary."""
        return {
            "valid": self.valid,
            "spec_version": self.spec_version,
            "footprints_checked": self.footprints_checked,
            "error_count": self.error_count,
            "warning_count": self.warning_count,
            "engine": self.engine,
            "issues": [issue.to_dict() for issue in self.issues],
        }


@dataclass(slots=True)
class DqiAuditReport:
    """Audit result for Data Quality Indicators (DQI) and third-party assurance."""

    valid: bool
    coverage_percent: float | None
    mean_dqr: float | None
    quality_tier: str
    dimensions: dict[str, float]
    assurance_present: bool
    assurance_verified: bool
    issues: list[ValidationIssue] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Convert DQI audit report to JSON-serializable dictionary."""
        return {
            "valid": self.valid,
            "coverage_percent": self.coverage_percent,
            "mean_dqr": self.mean_dqr,
            "quality_tier": self.quality_tier,
            "dimensions": dict(self.dimensions),
            "assurance_present": self.assurance_present,
            "assurance_verified": self.assurance_verified,
            "issues": [issue.to_dict() for issue in self.issues],
        }


@dataclass(slots=True)
class MigrationResult:
    """Deterministic v2.x -> v3.0.0 ProductFootprint migration outcome."""

    migrated_count: int
    source_versions: list[str]
    target_version: str
    changes: list[str]
    warnings: list[str]
    payload: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        """Convert migration result to JSON-serializable dictionary."""
        return asdict(self)
