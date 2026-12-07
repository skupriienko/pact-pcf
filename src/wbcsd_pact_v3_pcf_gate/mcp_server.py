"""MCP 2026-07-28 stdio JSON-RPC 2.0 server for WBCSD PACT Pathfinder v3.0 (PCF) Gate."""

from __future__ import annotations

import json
import sys
from datetime import date
from typing import Any, BinaryIO

from .license_guard import check_license
from .migrator import migrate_v2_to_v3
from .models import PACT_V3_RULES, PACT_V3_SPEC_VERSION
from .validator import PactV3Validator

MCP_PROTOCOL_VERSION = "2026-07-28"
MAX_MESSAGE_BYTES = 4 * 1024 * 1024  # 4 MiB stdio frame guard
SERVER_NAME = "wbcsd-pact-v3-pcf-gate"
SERVER_VERSION = "1.0.0"

_TOOLS: list[dict[str, Any]] = [
    {
        "name": "pact_validate_footprint",
        "description": "Validate a single WBCSD PACT Pathfinder v3.0 ProductFootprint JSON object.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "footprint": {"type": "object", "description": "ProductFootprint JSON object."},
                "reference_date": {"type": "string", "description": "Optional YYYY-MM-DD date for deprecation check."},
            },
            "required": ["footprint"],
        },
    },
    {
        "name": "pact_validate_footprints_response",
        "description": "Validate a /3/footprints response envelope (`{\"data\": [...]}`).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "payload": {"type": "object", "description": "Response envelope with 'data' array."},
                "reference_date": {"type": "string", "description": "Optional YYYY-MM-DD date for deprecation check."},
            },
            "required": ["payload"],
        },
    },
    {
        "name": "pact_validate_cloud_event",
        "description": "Validate a /3/events CloudEvents v1.0 payload (`org.wbcsd.pact.ProductFootprint.*`).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "event": {"type": "object", "description": "CloudEvents v1.0 JSON object."},
            },
            "required": ["event"],
        },
    },
    {
        "name": "pact_migrate_v2_to_v3",
        "description": "Deterministically migrate a PACT v2.x ProductFootprint or /2/footprints envelope to v3.0.0.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "payload": {"type": "object", "description": "PACT v2.x ProductFootprint or envelope."},
            },
            "required": ["payload"],
        },
    },
    {
        "name": "pact_audit_dqi",
        "description": "Audit DQI coveragePercent, 5 DQR dimensions (1.0..3.0), and third-party assurance typing.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "footprint": {"type": "object", "description": "ProductFootprint JSON object."},
            },
            "required": ["footprint"],
        },
    },
    {
        "name": "pact_verify_license",
        "description": "Check Community Seed ($0/<200 employees) or Commercial ($149/mo) license status.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "token": {"type": "string", "description": "Optional commercial license key."},
            },
        },
    },
    {
        "name": "pact_list_rules",
        "description": "List canonical WBCSD PACT Pathfinder v3.0 validation rules.",
        "inputSchema": {
            "type": "object",
            "properties": {},
        },
    },
]


def _jsonrpc_result(req_id: Any, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _jsonrpc_error(req_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def _tool_text_result(payload: Any, *, is_error: bool = False) -> dict[str, Any]:
    return {
        "content": [{"type": "text", "text": json.dumps(payload, indent=2)}],
        "isError": is_error,
    }


def _parse_ref_date(raw: Any) -> date | None:
    if isinstance(raw, str) and raw.strip():
        return date.fromisoformat(raw.strip())
    return None


def _dispatch_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if name == "pact_validate_footprint":
        fp = arguments.get("footprint")
        if not isinstance(fp, dict):
            return _tool_text_result({"error": "'footprint' must be an object."}, is_error=True)
        try:
            ref_date = _parse_ref_date(arguments.get("reference_date"))
        except ValueError as exc:
            return _tool_text_result({"error": f"Invalid reference_date: {exc}"}, is_error=True)
        with PactV3Validator() as validator:
            report = validator.validate_footprint(fp, reference_date=ref_date)
        return _tool_text_result(report.to_dict(), is_error=not report.valid)

    if name == "pact_validate_footprints_response":
        payload = arguments.get("payload")
        if not isinstance(payload, dict):
            return _tool_text_result({"error": "'payload' must be an object."}, is_error=True)
        try:
            ref_date = _parse_ref_date(arguments.get("reference_date"))
        except ValueError as exc:
            return _tool_text_result({"error": f"Invalid reference_date: {exc}"}, is_error=True)
        with PactV3Validator() as validator:
            report = validator.validate_footprints_response(payload, reference_date=ref_date)
        return _tool_text_result(report.to_dict(), is_error=not report.valid)

    if name == "pact_validate_cloud_event":
        event = arguments.get("event")
        if not isinstance(event, dict):
            return _tool_text_result({"error": "'event' must be an object."}, is_error=True)
        with PactV3Validator() as validator:
            report = validator.validate_cloud_event(event)
        return _tool_text_result(report.to_dict(), is_error=not report.valid)

    if name == "pact_migrate_v2_to_v3":
        payload = arguments.get("payload")
        if not isinstance(payload, dict):
            return _tool_text_result({"error": "'payload' must be an object."}, is_error=True)
        result = migrate_v2_to_v3(payload)
        return _tool_text_result(result.to_dict())

    if name == "pact_audit_dqi":
        fp = arguments.get("footprint")
        if not isinstance(fp, dict):
            return _tool_text_result({"error": "'footprint' must be an object."}, is_error=True)
        with PactV3Validator() as validator:
            audit = validator.audit_dqi(fp)
        return _tool_text_result(audit.to_dict(), is_error=not audit.valid)

    if name == "pact_verify_license":
        token = arguments.get("token")
        status = check_license(token=token if isinstance(token, str) else None)
        return _tool_text_result(status.to_dict(), is_error=not status.valid)

    if name == "pact_list_rules":
        return _tool_text_result(
            {
                "spec_version": PACT_V3_SPEC_VERSION,
                "rule_count": len(PACT_V3_RULES),
                "rules": list(PACT_V3_RULES),
            }
        )

    return _tool_text_result({"error": f"Unknown tool: {name}"}, is_error=True)


def handle_jsonrpc(request: dict[str, Any]) -> dict[str, Any] | None:
    """Process a single MCP JSON-RPC 2.0 request dict and return response dict (or None for notifications)."""
    req_id = request.get("id")
    method = request.get("method")
    if request.get("jsonrpc") != "2.0" or not isinstance(method, str):
        return _jsonrpc_error(req_id, -32600, "Invalid Request: expected jsonrpc='2.0' and string method.")

    params = request.get("params")
    if params is None:
        params_dict: dict[str, Any] = {}
    elif isinstance(params, dict):
        params_dict = params
    else:
        return _jsonrpc_error(req_id, -32602, "Invalid params: expected JSON object.")

    if method == "notifications/initialized" or method.startswith("notifications/"):
        return None

    if method == "initialize":
        return _jsonrpc_result(
            req_id,
            {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        )

    if method == "ping":
        return _jsonrpc_result(req_id, {})

    if method == "tools/list":
        return _jsonrpc_result(req_id, {"tools": _TOOLS})

    if method == "tools/call":
        tool_name = params_dict.get("name")
        arguments = params_dict.get("arguments", {})
        if not isinstance(tool_name, str) or not isinstance(arguments, dict):
            return _jsonrpc_error(req_id, -32602, "Invalid tools/call params: expected 'name' and 'arguments' object.")
        if tool_name not in {t["name"] for t in _TOOLS}:
            return _jsonrpc_error(req_id, -32601, f"Tool not found: {tool_name}")
        return _jsonrpc_result(req_id, _dispatch_tool(tool_name, arguments))

    return _jsonrpc_error(req_id, -32601, f"Method not found: {method}")


def handle_raw_line(raw_line: bytes) -> bytes | None:
    """Process a single raw UTF-8 JSON-RPC line with strict 4 MiB guard."""
    if len(raw_line) > MAX_MESSAGE_BYTES:
        err = _jsonrpc_error(None, -32600, f"Message exceeds maximum allowed size of {MAX_MESSAGE_BYTES} bytes.")
        return (json.dumps(err) + "\n").encode("utf-8")

    stripped = raw_line.strip()
    if not stripped:
        return None

    try:
        parsed = json.loads(stripped.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        err = _jsonrpc_error(None, -32700, f"Parse error: {exc}")
        return (json.dumps(err) + "\n").encode("utf-8")

    if not isinstance(parsed, dict):
        err = _jsonrpc_error(None, -32600, "Invalid Request: expected JSON object.")
        return (json.dumps(err) + "\n").encode("utf-8")

    resp = handle_jsonrpc(parsed)
    if resp is None:
        return None
    return (json.dumps(resp) + "\n").encode("utf-8")


def serve_stdio(stdin: BinaryIO | None = None, stdout: BinaryIO | None = None) -> int:
    """Run the MCP stdio JSON-RPC 2.0 loop until EOF."""
    in_stream = stdin or sys.stdin.buffer
    out_stream = stdout or sys.stdout.buffer

    while True:
        raw_line = in_stream.readline(MAX_MESSAGE_BYTES + 1)
        if not raw_line:
            break
        if len(raw_line) > MAX_MESSAGE_BYTES and not raw_line.endswith(b"\n"):
            while True:
                chunk = in_stream.read(65536)
                if not chunk or b"\n" in chunk:
                    break
        response_bytes = handle_raw_line(raw_line)
        if response_bytes is not None:
            out_stream.write(response_bytes)
            out_stream.flush()
    return 0


def main(argv: list[str] | None = None) -> int:
    """Entrypoint for wbcsd-pact-v3-pcf-gate-mcp."""
    _ = argv
    return serve_stdio()


if __name__ == "__main__":
    sys.exit(main())
