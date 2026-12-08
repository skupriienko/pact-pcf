"""WBCSD PACT Pathfinder v3.0 (PCF) deterministic validator."""

from __future__ import annotations

import re
from datetime import UTC, date, datetime
from typing import Any

from .models import (
    ASSURANCE_BOUNDARIES,
    ASSURANCE_COVERAGE,
    ASSURANCE_LEVELS,
    CLOUDEVENT_TYPES,
    DECLARED_UNITS,
    DQR_DIMENSIONS,
    FOOTPRINT_STATUSES,
    IPCC_SOURCES,
    PACT_V3_SPEC_VERSION,
    UN_REGIONS,
    V2_DEPRECATION_DATE,
    DqiAuditReport,
    ValidationIssue,
    ValidationReport,
)
from .rust_core import RustWorkerClient, is_finite_number, is_valid_uuid_v4, parse_iso8601

_COUNTRY_RE = re.compile(r"^[A-Z]{2}$")
_V2_CUTOFF_DATE = date(2026, 4, 1)


def _as_naive_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt
    return dt.astimezone(UTC).replace(tzinfo=None)


def _non_empty_str(val: Any) -> bool:
    return isinstance(val, str) and bool(val.strip())


def _non_empty_str_list(val: Any) -> bool:
    return isinstance(val, list) and len(val) > 0 and all(_non_empty_str(x) for x in val)


class PactV3Validator:
    """Stateless validator for WBCSD PACT Pathfinder v3.0 footprints and CloudEvents."""

    def __init__(self, *, use_rust: bool = True) -> None:
        self._worker = RustWorkerClient(enable_rust=use_rust)

    def close(self) -> None:
        """Close underlying Rust worker subprocess if active."""
        self._worker.close()

    def __enter__(self) -> PactV3Validator:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()

    def validate_footprint(
        self,
        footprint: dict[str, Any],
        *,
        reference_date: date | None = None,
    ) -> ValidationReport:
        """Validate a single PACT v3.0 ProductFootprint payload."""
        return self.validate_footprints_response({"data": [footprint]}, reference_date=reference_date)

    def validate_footprints_response(
        self,
        payload: dict[str, Any],
        *,
        reference_date: date | None = None,
    ) -> ValidationReport:
        """Validate a /3/footprints response envelope (`{"data": [...]}`)."""
        issues: list[ValidationIssue] = []
        ref_date = reference_date or datetime.now(UTC).date()

        if not isinstance(payload, dict):
            issues.append(
                ValidationIssue("PACT-000", "error", "$", "Payload must be a JSON object.")
            )
            return ValidationReport(
                valid=False,
                spec_version=PACT_V3_SPEC_VERSION,
                footprints_checked=0,
                error_count=1,
                warning_count=0,
                engine="python",
                issues=issues,
            )

        data = payload.get("data")
        if not isinstance(data, list):
            issues.append(
                ValidationIssue("PACT-000", "error", "$.data", "Field 'data' must be a list of ProductFootprints.")
            )
            return ValidationReport(
                valid=False,
                spec_version=PACT_V3_SPEC_VERSION,
                footprints_checked=0,
                error_count=1,
                warning_count=0,
                engine="python",
                issues=issues,
            )

        prescan = self._worker.prescan_footprints(data)
        engine = str(prescan.get("engine", "python-fallback"))

        for idx, fp in enumerate(data):
            prefix = f"$.data[{idx}]"
            if not isinstance(fp, dict):
                issues.append(
                    ValidationIssue("PACT-000", "error", prefix, "ProductFootprint entry must be an object.")
                )
                continue
            self._validate_single_footprint(fp, prefix, ref_date, issues)

        errors = sum(1 for item in issues if item.severity == "error")
        warnings = sum(1 for item in issues if item.severity == "warning")
        return ValidationReport(
            valid=errors == 0,
            spec_version=PACT_V3_SPEC_VERSION,
            footprints_checked=len(data),
            error_count=errors,
            warning_count=warnings,
            engine=engine,
            issues=issues,
        )

    def _validate_single_footprint(
        self,
        fp: dict[str, Any],
        prefix: str,
        ref_date: date,
        issues: list[ValidationIssue],
    ) -> None:
        # PACT-001: specVersion & v2.x deprecation detector
        spec_version = fp.get("specVersion")
        if isinstance(spec_version, str) and spec_version.startswith("2."):
            severity = "error" if ref_date >= _V2_CUTOFF_DATE else "warning"
            issues.append(
                ValidationIssue(
                    "V2_DEPRECATED",
                    severity,
                    f"{prefix}.specVersion",
                    f"PACT v2.x ('{spec_version}') is deprecated after {V2_DEPRECATION_DATE}; "
                    f"migrate to '{PACT_V3_SPEC_VERSION}'.",
                )
            )
        elif spec_version != PACT_V3_SPEC_VERSION:
            issues.append(
                ValidationIssue(
                    "PACT-001",
                    "error",
                    f"{prefix}.specVersion",
                    f"specVersion must be '{PACT_V3_SPEC_VERSION}', got {spec_version!r}.",
                )
            )

        # PACT-002: UUIDv4 id
        if not is_valid_uuid_v4(fp.get("id")):
            issues.append(
                ValidationIssue(
                    "PACT-002",
                    "error",
                    f"{prefix}.id",
                    "ProductFootprint.id must be a valid RFC 4122 UUIDv4.",
                )
            )

        # version & created & status
        version = fp.get("version")
        if isinstance(version, bool) or not isinstance(version, int) or version < 0:
            issues.append(
                ValidationIssue(
                    "PACT-001",
                    "error",
                    f"{prefix}.version",
                    "ProductFootprint.version must be a non-negative integer.",
                )
            )

        if parse_iso8601(fp.get("created")) is None:
            issues.append(
                ValidationIssue(
                    "PACT-004",
                    "error",
                    f"{prefix}.created",
                    "ProductFootprint.created must be a valid ISO-8601 timestamp.",
                )
            )

        status = fp.get("status")
        if status not in FOOTPRINT_STATUSES:
            issues.append(
                ValidationIssue(
                    "PACT-001",
                    "error",
                    f"{prefix}.status",
                    f"status must be one of {sorted(FOOTPRINT_STATUSES)}.",
                )
            )
        elif status == "Deprecated" and not _non_empty_str(fp.get("statusComment")):
            issues.append(
                ValidationIssue(
                    "PACT-001",
                    "warning",
                    f"{prefix}.statusComment",
                    "Deprecated ProductFootprint should include a non-empty statusComment.",
                )
            )

        for str_field in ("companyName", "productDescription", "productNameCompany"):
            if not _non_empty_str(fp.get(str_field)):
                issues.append(
                    ValidationIssue(
                        "PACT-001",
                        "error",
                        f"{prefix}.{str_field}",
                        f"{str_field} must be a non-empty string.",
                    )
                )

        for list_field in ("companyIds", "productIds"):
            if not _non_empty_str_list(fp.get(list_field)):
                issues.append(
                    ValidationIssue(
                        "PACT-001",
                        "error",
                        f"{prefix}.{list_field}",
                        f"{list_field} must be a non-empty list of URN/ID strings.",
                    )
                )

        pcf = fp.get("pcf")
        if not isinstance(pcf, dict):
            issues.append(
                ValidationIssue("PACT-003", "error", f"{prefix}.pcf", "pcf CarbonFootprint object is required.")
            )
            return

        self._validate_carbon_footprint(pcf, f"{prefix}.pcf", issues)

    def _validate_carbon_footprint(
        self,
        pcf: dict[str, Any],
        prefix: str,
        issues: list[ValidationIssue],
    ) -> None:
        # PACT-003: declaredUnit & unitaryProductAmount
        declared_unit = pcf.get("declaredUnit")
        if declared_unit not in DECLARED_UNITS:
            issues.append(
                ValidationIssue(
                    "PACT-003",
                    "error",
                    f"{prefix}.declaredUnit",
                    f"declaredUnit must be one of {sorted(DECLARED_UNITS)}, got {declared_unit!r}.",
                )
            )

        amount = pcf.get("unitaryProductAmount")
        if not is_finite_number(amount) or float(amount) <= 0.0:
            issues.append(
                ValidationIssue(
                    "PACT-003",
                    "error",
                    f"{prefix}.unitaryProductAmount",
                    "unitaryProductAmount must be a finite number strictly greater than 0.",
                )
            )

        # PACT-004: referencePeriodStart < referencePeriodEnd
        start_dt = parse_iso8601(pcf.get("referencePeriodStart"))
        end_dt = parse_iso8601(pcf.get("referencePeriodEnd"))
        if start_dt is None:
            issues.append(
                ValidationIssue(
                    "PACT-004",
                    "error",
                    f"{prefix}.referencePeriodStart",
                    "referencePeriodStart must be a valid ISO-8601 timestamp.",
                )
            )
        if end_dt is None:
            issues.append(
                ValidationIssue(
                    "PACT-004",
                    "error",
                    f"{prefix}.referencePeriodEnd",
                    "referencePeriodEnd must be a valid ISO-8601 timestamp.",
                )
            )
        if start_dt is not None and end_dt is not None and _as_naive_utc(start_dt) >= _as_naive_utc(end_dt):
            issues.append(
                ValidationIssue(
                    "PACT-004",
                    "error",
                    f"{prefix}.referencePeriodEnd",
                    "referencePeriodStart must be strictly earlier than referencePeriodEnd.",
                )
            )

        # PACT-005: geographyCountry vs geographyRegionOrSubregion mutual exclusivity
        country = pcf.get("geographyCountry")
        region = pcf.get("geographyRegionOrSubregion")
        if country is not None and region is not None:
            issues.append(
                ValidationIssue(
                    "PACT-005",
                    "error",
                    f"{prefix}.geographyCountry",
                    "geographyCountry and geographyRegionOrSubregion are mutually exclusive.",
                )
            )
        if country is not None and (not isinstance(country, str) or not _COUNTRY_RE.match(country)):
            issues.append(
                ValidationIssue(
                    "PACT-005",
                    "error",
                    f"{prefix}.geographyCountry",
                    "geographyCountry must be an uppercase ISO 3166-1 alpha-2 code (e.g. 'DE', 'US').",
                )
            )
        if region is not None and region not in UN_REGIONS:
            issues.append(
                ValidationIssue(
                    "PACT-005",
                    "error",
                    f"{prefix}.geographyRegionOrSubregion",
                    f"geographyRegionOrSubregion {region!r} is not a recognized UN M49 / PACT region.",
                )
            )

        # PACT-006: ipccCharacterizationFactorsSources
        ipcc = pcf.get("ipccCharacterizationFactorsSources")
        if not isinstance(ipcc, list) or len(ipcc) == 0 or not all(src in IPCC_SOURCES for src in ipcc):
            issues.append(
                ValidationIssue(
                    "PACT-006",
                    "error",
                    f"{prefix}.ipccCharacterizationFactorsSources",
                    "ipccCharacterizationFactorsSources must be a non-empty list containing 'AR6' and/or 'AR5'.",
                )
            )

        # PACT-007: Biogenic vs Fossil GHG accounting
        pcf_excl = pcf.get("pCfExcludingBiogenic")
        if not is_finite_number(pcf_excl) or float(pcf_excl) < 0.0:
            issues.append(
                ValidationIssue(
                    "PACT-007",
                    "error",
                    f"{prefix}.pCfExcludingBiogenic",
                    "pCfExcludingBiogenic must be a finite number >= 0.",
                )
            )

        pcf_incl = pcf.get("pCfIncludingBiogenic")
        if pcf_incl is not None and not is_finite_number(pcf_incl):
            issues.append(
                ValidationIssue(
                    "PACT-007",
                    "error",
                    f"{prefix}.pCfIncludingBiogenic",
                    "pCfIncludingBiogenic must be a finite number.",
                )
            )

        fossil = pcf.get("fossilGhgEmissions")
        if not is_finite_number(fossil) or float(fossil) < 0.0:
            issues.append(
                ValidationIssue(
                    "PACT-007",
                    "error",
                    f"{prefix}.fossilGhgEmissions",
                    "fossilGhgEmissions must be a finite number >= 0.",
                )
            )

        bio_content = pcf.get("biogenicCarbonContent")
        if bio_content is not None and (not is_finite_number(bio_content) or float(bio_content) < 0.0):
            issues.append(
                ValidationIssue(
                    "PACT-007",
                    "error",
                    f"{prefix}.biogenicCarbonContent",
                    "biogenicCarbonContent must be a finite number >= 0.",
                )
            )

        bio_withdrawal = pcf.get("biogenicCarbonWithdrawal")
        if bio_withdrawal is not None and (not is_finite_number(bio_withdrawal) or float(bio_withdrawal) > 0.0):
            issues.append(
                ValidationIssue(
                    "PACT-007",
                    "error",
                    f"{prefix}.biogenicCarbonWithdrawal",
                    "biogenicCarbonWithdrawal must be a finite number <= 0.",
                )
            )

        if (
            is_finite_number(pcf_excl)
            and is_finite_number(pcf_incl)
            and is_finite_number(bio_withdrawal)
            and float(bio_withdrawal) < 0.0
            and float(pcf_incl) > float(pcf_excl)
            and not (is_finite_number(bio_content) and float(bio_content) > 0.0)
        ):
            issues.append(
                ValidationIssue(
                    "PACT-007",
                    "error",
                    f"{prefix}.pCfIncludingBiogenic",
                    "pCfIncludingBiogenic cannot exceed pCfExcludingBiogenic when "
                    "biogenicCarbonWithdrawal < 0 without positive biogenic emissions.",
                )
            )

        # PACT-008: exemptedEmissionsPercent & packagingEmissionsIncluded coherence
        exempted = pcf.get("exemptedEmissionsPercent")
        if exempted is not None:
            if not is_finite_number(exempted) or float(exempted) < 0.0:
                issues.append(
                    ValidationIssue(
                        "PACT-008",
                        "error",
                        f"{prefix}.exemptedEmissionsPercent",
                        "exemptedEmissionsPercent must be a finite number >= 0.0.",
                    )
                )
            elif float(exempted) > 5.0:
                issues.append(
                    ValidationIssue(
                        "EXEMPTED_EMISSIONS_EXCEEDED",
                        "error",
                        f"{prefix}.exemptedEmissionsPercent",
                        f"exemptedEmissionsPercent ({float(exempted):.2f}%) exceeds maximum allowed 5.0%.",
                    )
                )
            elif float(exempted) > 0.0 and not _non_empty_str(pcf.get("exemptedEmissionsDescription")):
                issues.append(
                    ValidationIssue(
                        "PACT-008",
                        "error",
                        f"{prefix}.exemptedEmissionsDescription",
                        "exemptedEmissionsDescription justification is mandatory when exemptedEmissionsPercent > 0.",
                    )
                )

        pkg_included = pcf.get("packagingEmissionsIncluded")
        pkg_ghg = pcf.get("packagingGhgEmissions")
        if not isinstance(pkg_included, bool):
            issues.append(
                ValidationIssue(
                    "PACT-008",
                    "error",
                    f"{prefix}.packagingEmissionsIncluded",
                    "packagingEmissionsIncluded must be a boolean.",
                )
            )
        elif pkg_ghg is not None:
            if not is_finite_number(pkg_ghg) or float(pkg_ghg) < 0.0:
                issues.append(
                    ValidationIssue(
                        "PACKAGING_COHERENCE_ERROR",
                        "error",
                        f"{prefix}.packagingGhgEmissions",
                        "packagingGhgEmissions must be a finite number >= 0.",
                    )
                )
            elif not pkg_included and float(pkg_ghg) > 0.0:
                issues.append(
                    ValidationIssue(
                        "PACKAGING_COHERENCE_ERROR",
                        "error",
                        f"{prefix}.packagingGhgEmissions",
                        "packagingGhgEmissions > 0 is incoherent with packagingEmissionsIncluded=false.",
                    )
                )

        # PACT-009: dqi & assurance
        if "dqi" in pcf and pcf["dqi"] is not None:
            self._validate_dqi(pcf["dqi"], f"{prefix}.dqi", issues)

        if "assurance" in pcf and pcf["assurance"] is not None:
            self._validate_assurance(pcf["assurance"], f"{prefix}.assurance", issues)

    def _validate_dqi(
        self,
        dqi: Any,
        prefix: str,
        issues: list[ValidationIssue],
    ) -> None:
        if not isinstance(dqi, dict):
            issues.append(ValidationIssue("PACT-009", "error", prefix, "dqi must be an object."))
            return

        cov = dqi.get("coveragePercent")
        if not is_finite_number(cov) or not (0.0 <= float(cov) <= 100.0):
            issues.append(
                ValidationIssue(
                    "PACT-009",
                    "error",
                    f"{prefix}.coveragePercent",
                    "dqi.coveragePercent must be a finite number between 0.0 and 100.0.",
                )
            )

        for dim in DQR_DIMENSIONS:
            val = dqi.get(dim)
            if not is_finite_number(val) or not (1.0 <= float(val) <= 3.0):
                issues.append(
                    ValidationIssue(
                        "PACT-009",
                        "error",
                        f"{prefix}.{dim}",
                        f"dqi.{dim} must be a finite number between 1.0 and 3.0.",
                    )
                )

    def _validate_assurance(
        self,
        assurance: Any,
        prefix: str,
        issues: list[ValidationIssue],
    ) -> None:
        if not isinstance(assurance, dict):
            issues.append(ValidationIssue("PACT-009", "error", prefix, "assurance must be an object."))
            return

        flag = assurance.get("assurance")
        if not isinstance(flag, bool):
            issues.append(
                ValidationIssue("PACT-009", "error", f"{prefix}.assurance", "assurance.assurance must be a boolean.")
            )
            return

        if not flag:
            return

        if assurance.get("coverage") not in ASSURANCE_COVERAGE:
            issues.append(
                ValidationIssue(
                    "PACT-009",
                    "error",
                    f"{prefix}.coverage",
                    f"assurance.coverage must be one of {sorted(ASSURANCE_COVERAGE)}.",
                )
            )
        if assurance.get("level") not in ASSURANCE_LEVELS:
            issues.append(
                ValidationIssue(
                    "PACT-009",
                    "error",
                    f"{prefix}.level",
                    f"assurance.level must be one of {sorted(ASSURANCE_LEVELS)}.",
                )
            )
        if assurance.get("boundary") not in ASSURANCE_BOUNDARIES:
            issues.append(
                ValidationIssue(
                    "PACT-009",
                    "error",
                    f"{prefix}.boundary",
                    f"assurance.boundary must be one of {sorted(ASSURANCE_BOUNDARIES)}.",
                )
            )
        if not _non_empty_str(assurance.get("providerName")):
            issues.append(
                ValidationIssue(
                    "PACT-009",
                    "error",
                    f"{prefix}.providerName",
                    "assurance.providerName must be a non-empty string when assurance is true.",
                )
            )
        if assurance.get("completedAt") is not None and parse_iso8601(assurance.get("completedAt")) is None:
            issues.append(
                ValidationIssue(
                    "PACT-009",
                    "error",
                    f"{prefix}.completedAt",
                    "assurance.completedAt must be a valid ISO-8601 timestamp.",
                )
            )

    def validate_cloud_event(self, event: dict[str, Any]) -> ValidationReport:
        """Validate a /3/events CloudEvents v1.0 payload (`org.wbcsd.pact.ProductFootprint.*`)."""
        issues: list[ValidationIssue] = []
        if not isinstance(event, dict):
            issues.append(ValidationIssue("PACT-010", "error", "$", "CloudEvent must be a JSON object."))
            return ValidationReport(
                valid=False,
                spec_version=PACT_V3_SPEC_VERSION,
                footprints_checked=0,
                error_count=1,
                warning_count=0,
                engine="python",
                issues=issues,
            )

        if event.get("specversion") != "1.0":
            issues.append(
                ValidationIssue("PACT-010", "error", "$.specversion", "CloudEvent specversion must be '1.0'.")
            )
        if not _non_empty_str(event.get("id")):
            issues.append(ValidationIssue("PACT-010", "error", "$.id", "CloudEvent id must be a non-empty string."))
        if not _non_empty_str(event.get("source")):
            issues.append(
                ValidationIssue("PACT-010", "error", "$.source", "CloudEvent source must be a non-empty URI-reference.")
            )

        ev_type = event.get("type")
        if not isinstance(ev_type, str) or not ev_type.startswith("org.wbcsd.pact.ProductFootprint."):
            issues.append(
                ValidationIssue(
                    "PACT-010",
                    "error",
                    "$.type",
                    "CloudEvent type must start with 'org.wbcsd.pact.ProductFootprint.'.",
                )
            )
        elif ev_type not in CLOUDEVENT_TYPES:
            issues.append(
                ValidationIssue(
                    "PACT-010",
                    "warning",
                    "$.type",
                    f"CloudEvent type {ev_type!r} is not in canonical PACT v3.0 set {sorted(CLOUDEVENT_TYPES)}.",
                )
            )

        if parse_iso8601(event.get("time")) is None:
            issues.append(
                ValidationIssue("PACT-010", "error", "$.time", "CloudEvent time must be a valid ISO-8601 timestamp.")
            )

        content_type = event.get("datacontenttype")
        if content_type is not None and content_type != "application/json":
            issues.append(
                ValidationIssue(
                    "PACT-010",
                    "error",
                    "$.datacontenttype",
                    "CloudEvent datacontenttype must be 'application/json' when provided.",
                )
            )

        ev_data = event.get("data")
        if not isinstance(ev_data, dict):
            issues.append(ValidationIssue("PACT-010", "error", "$.data", "CloudEvent data must be a JSON object."))
        elif ev_type == "org.wbcsd.pact.ProductFootprint.PublishedEvent.3":
            pf_ids = ev_data.get("pfIds")
            if not isinstance(pf_ids, list) or len(pf_ids) == 0 or not all(is_valid_uuid_v4(x) for x in pf_ids):
                issues.append(
                    ValidationIssue(
                        "PACT-010",
                        "error",
                        "$.data.pfIds",
                        "PublishedEvent.3 data.pfIds must be a non-empty list of UUIDv4 strings.",
                    )
                )

        errors = sum(1 for item in issues if item.severity == "error")
        warnings = sum(1 for item in issues if item.severity == "warning")
        return ValidationReport(
            valid=errors == 0,
            spec_version=PACT_V3_SPEC_VERSION,
            footprints_checked=1,
            error_count=errors,
            warning_count=warnings,
            engine="python",
            issues=issues,
        )

    def audit_dqi(self, footprint: dict[str, Any]) -> DqiAuditReport:
        """Audit DQI coverage, 5 DQR dimensions, and third-party assurance typing."""
        issues: list[ValidationIssue] = []
        raw_pcf = footprint.get("pcf") if isinstance(footprint, dict) else None
        pcf: dict[str, Any] = raw_pcf if isinstance(raw_pcf, dict) else {}
        dqi = pcf.get("dqi")
        assurance = pcf.get("assurance")

        dimensions: dict[str, float] = {}
        cov_val: float | None = None
        mean_dqr: float | None = None

        if not isinstance(dqi, dict):
            issues.append(ValidationIssue("PACT-009", "error", "$.pcf.dqi", "dqi object is missing."))
        else:
            self._validate_dqi(dqi, "$.pcf.dqi", issues)
            cov = dqi.get("coveragePercent")
            if is_finite_number(cov):
                cov_val = float(cov)
            for dim in DQR_DIMENSIONS:
                val = dqi.get(dim)
                if is_finite_number(val):
                    dimensions[dim] = float(val)
            if len(dimensions) == len(DQR_DIMENSIONS):
                mean_dqr = round(sum(dimensions.values()) / len(DQR_DIMENSIONS), 4)

        assurance_present = isinstance(assurance, dict)
        assurance_verified = False
        if isinstance(assurance, dict):
            before_err = sum(1 for i in issues if i.severity == "error")
            self._validate_assurance(assurance, "$.pcf.assurance", issues)
            after_err = sum(1 for i in issues if i.severity == "error")
            assurance_verified = bool(assurance.get("assurance") is True and after_err == before_err)

        if mean_dqr is None:
            tier = "Incomplete"
        elif mean_dqr <= 1.5:
            tier = "High"
        elif mean_dqr <= 2.2:
            tier = "Medium"
        else:
            tier = "Low"

        errors = sum(1 for item in issues if item.severity == "error")
        return DqiAuditReport(
            valid=errors == 0,
            coverage_percent=cov_val,
            mean_dqr=mean_dqr,
            quality_tier=tier,
            dimensions=dimensions,
            assurance_present=assurance_present,
            assurance_verified=assurance_verified,
            issues=issues,
        )
