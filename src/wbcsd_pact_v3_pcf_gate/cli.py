"""Command-line interface for wbcsd-pact-v3-pcf-gate."""

from __future__ import annotations

import argparse
import json
import sys
import time
import uuid
from datetime import date
from pathlib import Path
from typing import Any

from .license_guard import check_license
from .mcp_server import serve_stdio
from .migrator import migrate_v2_to_v3
from .validator import PactV3Validator


def _load_json_file(path_str: str) -> dict[str, Any]:
    path = Path(path_str)
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object in {path_str}")
    return data


def _sample_v3_footprint() -> dict[str, Any]:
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
            "exemptedEmissionsDescription": "Minor ancillary packaging fasteners (<1.5%).",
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


def _emit(payload: dict[str, Any], *, as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, indent=2))
    else:
        print(json.dumps(payload))


def build_parser() -> argparse.ArgumentParser:
    """Construct the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="wbcsd-pact-v3-pcf-gate",
        description="WBCSD PACT Pathfinder v3.0 (PCF) & CloudEvents Pre-Flight Gate",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate", help="Validate a ProductFootprint or /3/footprints JSON file.")
    p_val.add_argument("file", help="Path to JSON file.")
    p_val.add_argument("--json", action="store_true", help="Pretty-print JSON output.")
    p_val.add_argument("--no-rust", action="store_true", help="Disable Safe Rust worker IPC.")
    p_val.add_argument("--reference-date", default=None, help="Optional YYYY-MM-DD reference date.")

    p_ev = sub.add_parser("validate-events", help="Validate a /3/events CloudEvents v1.0 JSON file.")
    p_ev.add_argument("file", help="Path to CloudEvent JSON file.")
    p_ev.add_argument("--json", action="store_true", help="Pretty-print JSON output.")

    p_mig = sub.add_parser("migrate-v2-to-v3", help="Migrate a PACT v2.x payload to v3.0.0.")
    p_mig.add_argument("file", help="Path to v2.x JSON file.")
    p_mig.add_argument("--output", "-o", default=None, help="Optional path to write migrated JSON.")
    p_mig.add_argument("--json", action="store_true", help="Pretty-print JSON output.")

    p_dqi = sub.add_parser("audit-dqi", help="Audit DQI coverage, 5 DQR dimensions, and assurance typing.")
    p_dqi.add_argument("file", help="Path to ProductFootprint JSON file.")
    p_dqi.add_argument("--json", action="store_true", help="Pretty-print JSON output.")

    p_lic = sub.add_parser("verify-license", help="Verify Community Seed or Commercial ($149/mo) license.")
    p_lic.add_argument("--token", default=None, help="Optional commercial license token.")
    p_lic.add_argument("--json", action="store_true", help="Pretty-print JSON output.")

    p_bench = sub.add_parser("benchmark", help="Benchmark batch ProductFootprint validation throughput.")
    p_bench.add_argument("--count", type=int, default=500, help="Number of footprints to validate.")
    p_bench.add_argument("--no-rust", action="store_true", help="Disable Safe Rust worker IPC.")
    p_bench.add_argument("--json", action="store_true", help="Pretty-print JSON output.")

    sub.add_parser("mcp", help="Start the MCP 2026-07-28 stdio server.")
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for wbcsd-pact-v3-pcf-gate."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "mcp":
        return serve_stdio()

    if args.command == "verify-license":
        status = check_license(token=args.token)
        _emit(status.to_dict(), as_json=args.json)
        return 0 if status.valid else 1

    if args.command == "benchmark":
        count = max(1, int(args.count))
        sample = _sample_v3_footprint()
        envelope = {"data": [dict(sample) for _ in range(count)]}
        t0 = time.perf_counter()
        with PactV3Validator(use_rust=not args.no_rust) as validator:
            report = validator.validate_footprints_response(envelope)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        _emit(
            {
                "count": count,
                "valid": report.valid,
                "engine": report.engine,
                "elapsed_ms": round(elapsed_ms, 2),
                "footprints_per_sec": round((count / (elapsed_ms / 1000.0)) if elapsed_ms > 0 else 0.0, 1),
            },
            as_json=args.json,
        )
        return 0 if report.valid else 1

    try:
        data = _load_json_file(args.file)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        _emit({"error": str(exc)}, as_json=True)
        return 2

    if args.command == "validate":
        ref_date = date.fromisoformat(args.reference_date) if args.reference_date else None
        with PactV3Validator(use_rust=not args.no_rust) as validator:
            if "data" in data and isinstance(data["data"], list):
                report = validator.validate_footprints_response(data, reference_date=ref_date)
            else:
                report = validator.validate_footprint(data, reference_date=ref_date)
        _emit(report.to_dict(), as_json=args.json)
        return 0 if report.valid else 1

    if args.command == "validate-events":
        with PactV3Validator() as validator:
            report = validator.validate_cloud_event(data)
        _emit(report.to_dict(), as_json=args.json)
        return 0 if report.valid else 1

    if args.command == "migrate-v2-to-v3":
        result = migrate_v2_to_v3(data)
        if args.output:
            Path(args.output).write_text(json.dumps(result.payload, indent=2) + "\n", encoding="utf-8")
        _emit(result.to_dict(), as_json=args.json)
        return 0

    if args.command == "audit-dqi":
        fp = data["data"][0] if ("data" in data and isinstance(data["data"], list) and data["data"]) else data
        with PactV3Validator() as validator:
            audit = validator.audit_dqi(fp)
        _emit(audit.to_dict(), as_json=args.json)
        return 0 if audit.valid else 1

    return 2


if __name__ == "__main__":
    sys.exit(main())
