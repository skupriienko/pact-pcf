"""Safe Rust worker IPC package with pure-Python fallback."""

from __future__ import annotations

from .fallback import batch_prescan_footprints, is_finite_number, is_valid_uuid_v4, parse_iso8601
from .worker import RustWorkerClient, find_worker_binary

__all__ = [
    "RustWorkerClient",
    "batch_prescan_footprints",
    "find_worker_binary",
    "is_finite_number",
    "is_valid_uuid_v4",
    "parse_iso8601",
]
