"""Deterministic WBCSD PACT v2.x -> v3.0.0 ProductFootprint payload migrator."""

from __future__ import annotations

import copy
from typing import Any

from .models import DQR_DIMENSIONS, PACT_V3_SPEC_VERSION, MigrationResult
from .rust_core import is_finite_number


def _migrate_single_footprint(
    fp: dict[str, Any],
    changes: list[str],
    warnings: list[str],
    prefix: str,
) -> dict[str, Any]:
    out = copy.deepcopy(fp)
    old_spec = str(out.get("specVersion", "unknown"))
    if old_spec != PACT_V3_SPEC_VERSION:
        out["specVersion"] = PACT_V3_SPEC_VERSION
        changes.append(f"{prefix}.specVersion: '{old_spec}' -> '{PACT_V3_SPEC_VERSION}'")

    pcf = out.get("pcf")
    if not isinstance(pcf, dict):
        warnings.append(f"{prefix}.pcf missing or not an object; cannot migrate CarbonFootprint fields.")
        return out

    # v2 characterizationFactors (str) -> v3 ipccCharacterizationFactorsSources (list[str])
    if "characterizationFactors" in pcf and "ipccCharacterizationFactorsSources" not in pcf:
        cf_val = pcf.pop("characterizationFactors")
        if isinstance(cf_val, str) and cf_val in {"AR5", "AR6"}:
            pcf["ipccCharacterizationFactorsSources"] = [cf_val]
            changes.append(f"{prefix}.pcf.characterizationFactors -> ipccCharacterizationFactorsSources=['{cf_val}']")
        else:
            pcf["ipccCharacterizationFactorsSources"] = ["AR6"]
            warnings.append(
                f"{prefix}.pcf.characterizationFactors ({cf_val!r}) defaulted to ['AR6'] "
                "in ipccCharacterizationFactorsSources."
            )

    # v2 crossSectoralStandardsUsed -> v3 crossSectoralStandards
    if "crossSectoralStandardsUsed" in pcf and "crossSectoralStandards" not in pcf:
        pcf["crossSectoralStandards"] = pcf.pop("crossSectoralStandardsUsed")
        changes.append(f"{prefix}.pcf.crossSectoralStandardsUsed -> crossSectoralStandards")

    # Ensure pCfExcludingBiogenic & pCfIncludingBiogenic
    fossil = pcf.get("fossilGhgEmissions")
    if "pCfExcludingBiogenic" not in pcf and is_finite_number(fossil):
        pcf["pCfExcludingBiogenic"] = float(fossil)
        changes.append(f"{prefix}.pcf.pCfExcludingBiogenic derived from fossilGhgEmissions")

    # Normalize biogenicCarbonWithdrawal sign (v3 requires <= 0)
    raw_w = pcf.get("biogenicCarbonWithdrawal")
    if is_finite_number(raw_w) and float(raw_w) > 0.0:
        pcf["biogenicCarbonWithdrawal"] = -abs(float(raw_w))
        changes.append(f"{prefix}.pcf.biogenicCarbonWithdrawal negated to <= 0 ({pcf['biogenicCarbonWithdrawal']})")

    raw_excl = pcf.get("pCfExcludingBiogenic")
    if "pCfIncludingBiogenic" not in pcf and is_finite_number(raw_excl):
        excl = float(raw_excl)
        raw_w2 = pcf.get("biogenicCarbonWithdrawal")
        withdrawal = float(raw_w2) if is_finite_number(raw_w2) else 0.0
        pcf["pCfIncludingBiogenic"] = round(excl + withdrawal, 6)
        changes.append(f"{prefix}.pcf.pCfIncludingBiogenic computed as {pcf['pCfIncludingBiogenic']}")

    # Exempted emissions justification check
    exempted = pcf.get("exemptedEmissionsPercent")
    if is_finite_number(exempted) and float(exempted) > 0.0 and not pcf.get("exemptedEmissionsDescription"):
        warnings.append(
            f"{prefix}.pcf.exemptedEmissionsDescription is required in v3.0.0 when exemptedEmissionsPercent > 0."
        )

    # Normalize DQI dimensions if present
    dqi = pcf.get("dqi")
    if isinstance(dqi, dict):
        for dim in DQR_DIMENSIONS:
            raw_dim = dqi.get(dim)
            if is_finite_number(raw_dim):
                clamped = min(3.0, max(1.0, float(raw_dim)))
                if clamped != float(raw_dim):
                    dqi[dim] = clamped
                    changes.append(f"{prefix}.pcf.dqi.{dim} clamped to [1.0, 3.0] ({clamped})")

    return out


def migrate_v2_to_v3(payload: dict[str, Any]) -> MigrationResult:
    """Deterministically migrate a PACT v2.x ProductFootprint or /2/footprints envelope to v3.0.0."""
    changes: list[str] = []
    warnings: list[str] = []
    source_versions: list[str] = []

    if "data" in payload and isinstance(payload["data"], list):
        migrated_list: list[dict[str, Any]] = []
        for idx, item in enumerate(payload["data"]):
            if isinstance(item, dict):
                source_versions.append(str(item.get("specVersion", "unknown")))
                migrated_list.append(_migrate_single_footprint(item, changes, warnings, f"$.data[{idx}]"))
        migrated_payload = copy.deepcopy(payload)
        migrated_payload["data"] = migrated_list
        return MigrationResult(
            migrated_count=len(migrated_list),
            source_versions=source_versions,
            target_version=PACT_V3_SPEC_VERSION,
            changes=changes,
            warnings=warnings,
            payload=migrated_payload,
        )

    source_versions.append(str(payload.get("specVersion", "unknown")))
    migrated_single = _migrate_single_footprint(payload, changes, warnings, "$")
    return MigrationResult(
        migrated_count=1,
        source_versions=source_versions,
        target_version=PACT_V3_SPEC_VERSION,
        changes=changes,
        warnings=warnings,
        payload=migrated_single,
    )
