"""Pure Python fallback implementations for Safe Rust worker operations."""

from __future__ import annotations

import math
import re
from datetime import datetime
from typing import Any, TypeGuard

_UUID_V4_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
    re.IGNORECASE,
)


def is_valid_uuid_v4(value: Any) -> bool:
    """Return True if value is a valid RFC 4122 UUIDv4 string."""
    return isinstance(value, str) and bool(_UUID_V4_RE.match(value.strip()))


def parse_iso8601(value: Any) -> datetime | None:
    """Parse an ISO-8601 timestamp string into a timezone-aware or naive datetime."""
    if not isinstance(value, str):
        return None
    raw = value.strip()
    if not raw or ("T" not in raw and " " not in raw):
        return None
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(raw)
    except ValueError:
        return None


def is_finite_number(value: Any) -> TypeGuard[int | float]:
    """Return True if value is an int or float (not bool) and finite."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return math.isfinite(float(value))


def batch_prescan_footprints(footprints: list[dict[str, Any]]) -> dict[str, Any]:
    """Perform fast structural pre-scan on a batch of ProductFootprint dicts."""
    results: list[dict[str, Any]] = []
    for idx, fp in enumerate(footprints):
        if not isinstance(fp, dict):
            results.append(
                {
                    "index": idx,
                    "uuid_v4_valid": False,
                    "is_v3": False,
                    "is_v2_deprecated": False,
                    "unitary_amount_positive": False,
                }
            )
            continue
        spec = fp.get("specVersion")
        raw_pcf = fp.get("pcf")
        pcf: dict[str, Any] = raw_pcf if isinstance(raw_pcf, dict) else {}
        amount = pcf.get("unitaryProductAmount")
        amount_ok = is_finite_number(amount) and float(amount) > 0.0
        results.append(
            {
                "index": idx,
                "uuid_v4_valid": is_valid_uuid_v4(fp.get("id")),
                "is_v3": spec == "3.0.0",
                "is_v2_deprecated": isinstance(spec, str) and spec.startswith("2."),
                "unitary_amount_positive": amount_ok,
            }
        )
    return {"engine": "python-fallback", "count": len(results), "items": results}
