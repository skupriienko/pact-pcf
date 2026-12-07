"""Persistent JSON-line stdio subprocess IPC client for the Safe Rust worker."""

from __future__ import annotations

import atexit
import contextlib
import json
import os
import shutil
import subprocess  # nosec B404
import threading
from pathlib import Path
from typing import Any

from . import fallback

WORKER_BIN_NAME = "wbcsd-pact-worker"
ENV_WORKER_BIN = "WBCSD_PACT_WORKER_BIN"


def find_worker_binary() -> Path | None:
    """Locate the compiled Safe Rust wbcsd-pact-worker binary if present."""
    override = os.environ.get(ENV_WORKER_BIN, "").strip()
    if override:
        candidate = Path(override)
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return candidate

    on_path = shutil.which(WORKER_BIN_NAME)
    if on_path:
        return Path(on_path)

    pkg_dir = Path(__file__).resolve().parent
    repo_root = pkg_dir.parent.parent.parent
    for rel in (
        Path("rust") / "target" / "release" / WORKER_BIN_NAME,
        Path("rust") / "target" / "debug" / WORKER_BIN_NAME,
    ):
        candidate = repo_root / rel
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return candidate
    return None


class RustWorkerClient:
    """Thread-safe persistent `--worker` JSON-line stdio IPC client with pure-Python fallback."""

    def __init__(self, binary_path: Path | None = None, *, enable_rust: bool = True) -> None:
        self._enable_rust = enable_rust
        self._binary_path = binary_path if binary_path is not None else (find_worker_binary() if enable_rust else None)
        self._proc: subprocess.Popen[str] | None = None
        self._lock = threading.Lock()
        self._req_id = 0
        atexit.register(self.close)

    @property
    def rust_available(self) -> bool:
        """Return True when a Safe Rust worker binary is configured and executable."""
        return self._enable_rust and self._binary_path is not None

    def _ensure_started(self) -> subprocess.Popen[str] | None:
        if not self._enable_rust or self._binary_path is None:
            return None
        if self._proc is not None and self._proc.poll() is None:
            return self._proc
        try:
            self._proc = subprocess.Popen(  # noqa: S603  # nosec B603
                [str(self._binary_path), "--worker"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                encoding="utf-8",
                bufsize=1,
            )
            return self._proc
        except OSError:
            self._proc = None
            return None

    def _call(self, method: str, params: dict[str, Any]) -> dict[str, Any] | None:
        with self._lock:
            proc = self._ensure_started()
            if proc is None or proc.stdin is None or proc.stdout is None:
                return None
            self._req_id += 1
            payload = {"id": self._req_id, "method": method, "params": params}
            try:
                proc.stdin.write(json.dumps(payload, separators=(",", ":")) + "\n")
                proc.stdin.flush()
                line = proc.stdout.readline()
                if not line:
                    self._terminate_unlocked()
                    return None
                resp = json.loads(line)
                if isinstance(resp, dict) and resp.get("ok") is True and isinstance(resp.get("result"), dict):
                    result: dict[str, Any] = resp["result"]
                    return result
                return None
            except (OSError, ValueError, json.JSONDecodeError):
                self._terminate_unlocked()
                return None

    def _terminate_unlocked(self) -> None:
        if self._proc is not None:
            for stream in (self._proc.stdin, self._proc.stdout):
                if stream is not None:
                    with contextlib.suppress(OSError):
                        stream.close()
            try:
                self._proc.terminate()
                self._proc.wait(timeout=1.0)
            except (OSError, subprocess.TimeoutExpired):
                with contextlib.suppress(OSError):
                    self._proc.kill()
            self._proc = None

    def close(self) -> None:
        """Close the persistent worker subprocess if running."""
        with self._lock:
            self._terminate_unlocked()

    def __enter__(self) -> RustWorkerClient:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()

    def ping(self) -> dict[str, Any]:
        """Ping the Rust worker or report fallback status."""
        res = self._call("ping", {})
        if res is not None:
            return res
        return {"engine": "python-fallback", "status": "ok"}

    def prescan_footprints(self, footprints: list[dict[str, Any]]) -> dict[str, Any]:
        """Run fast structural pre-scan via Safe Rust worker or Python fallback."""
        compact: list[dict[str, Any]] = []
        for fp in footprints:
            if not isinstance(fp, dict):
                compact.append({})
                continue
            raw_pcf = fp.get("pcf")
            pcf: dict[str, Any] = raw_pcf if isinstance(raw_pcf, dict) else {}
            amount = pcf.get("unitaryProductAmount")
            compact.append(
                {
                    "id": fp.get("id") if isinstance(fp.get("id"), str) else "",
                    "specVersion": fp.get("specVersion") if isinstance(fp.get("specVersion"), str) else "",
                    "unitaryProductAmount": float(amount) if fallback.is_finite_number(amount) else None,
                }
            )
        res = self._call("prescan_footprints", {"footprints": compact})
        if res is not None:
            return res
        return fallback.batch_prescan_footprints(footprints)
