"""Integration tests for CLI, MCP 2026-07-28 stdio server, and Safe Rust worker IPC."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from wbcsd_pact_v3_pcf_gate.cli import main as cli_main
from wbcsd_pact_v3_pcf_gate.mcp_server import MAX_MESSAGE_BYTES, handle_jsonrpc, handle_raw_line
from wbcsd_pact_v3_pcf_gate.rust_core import RustWorkerClient


def test_cli_validate_migrate_audit_benchmark(
    tmp_path: Path,
    valid_v3_footprint: dict[str, Any],
    valid_v2_footprint: dict[str, Any],
    capsys: Any,
) -> None:
    v3_file = tmp_path / "v3.json"
    v3_file.write_text(json.dumps(valid_v3_footprint), encoding="utf-8")
    v2_file = tmp_path / "v2.json"
    v2_file.write_text(json.dumps(valid_v2_footprint), encoding="utf-8")
    out_file = tmp_path / "migrated.json"

    assert cli_main(["validate", str(v3_file), "--json"]) == 0
    val_out = json.loads(capsys.readouterr().out)
    assert val_out["valid"] is True

    assert cli_main(["audit-dqi", str(v3_file), "--json"]) == 0
    dqi_out = json.loads(capsys.readouterr().out)
    assert dqi_out["quality_tier"] == "High"

    assert cli_main(["migrate-v2-to-v3", str(v2_file), "-o", str(out_file), "--json"]) == 0
    _ = capsys.readouterr().out
    assert out_file.exists()
    assert cli_main(["validate", str(out_file), "--json"]) == 0
    _ = capsys.readouterr().out

    assert cli_main(["benchmark", "--count", "20", "--json"]) == 0
    bench_out = json.loads(capsys.readouterr().out)
    assert bench_out["count"] == 20
    assert bench_out["valid"] is True


def test_mcp_protocol_and_4mib_guard(valid_v3_footprint: dict[str, Any]) -> None:
    init_resp = handle_jsonrpc({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert init_resp is not None
    assert init_resp["result"]["protocolVersion"] == "2026-07-28"

    list_resp = handle_jsonrpc({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
    assert list_resp is not None
    tools = list_resp["result"]["tools"]
    assert len(tools) >= 6

    call_resp = handle_jsonrpc(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "pact_validate_footprint", "arguments": {"footprint": valid_v3_footprint}},
        }
    )
    assert call_resp is not None
    assert call_resp["result"]["isError"] is False

    oversized = b"{" + b" " * (MAX_MESSAGE_BYTES + 16) + b"}\n"
    guard_resp = handle_raw_line(oversized)
    assert guard_resp is not None
    assert b"maximum allowed size" in guard_resp


def test_safe_rust_worker_ipc(valid_v3_footprint: dict[str, Any]) -> None:
    with RustWorkerClient(enable_rust=True) as client:
        ping = client.ping()
        assert ping["status"] == "ok"
        if client.rust_available:
            assert ping["engine"] == "rust-safe-worker"
        scan = client.prescan_footprints([valid_v3_footprint])
        assert scan["count"] == 1
        assert scan["items"][0]["uuid_v4_valid"] is True
        assert scan["items"][0]["is_v3"] is True
