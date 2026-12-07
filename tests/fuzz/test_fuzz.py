"""Fuzz tests ensuring malformed inputs never crash validator, migrator, or MCP parser."""

from __future__ import annotations

import random
from typing import Any

from wbcsd_pact_v3_pcf_gate import PactV3Validator, migrate_v2_to_v3
from wbcsd_pact_v3_pcf_gate.mcp_server import handle_raw_line


def test_validator_handles_arbitrary_shapes() -> None:
    rng = random.Random(42)
    weird_inputs: list[Any] = [
        None,
        [],
        "string",
        123,
        {},
        {"data": None},
        {"data": [None, 123, "bad", {}]},
        {"id": 999, "specVersion": None, "pcf": "not-a-dict"},
    ]
    for _ in range(25):
        weird_inputs.append(
            {
                "id": "".join(rng.choices("abcdef012345-", k=rng.randint(0, 40))),
                "specVersion": rng.choice(["1.0.0", "2.0.0", "3.0.0", None, 3]),
                "pcf": {"unitaryProductAmount": rng.choice([-5, 0, 1, None, "abc"])},
            }
        )

    with PactV3Validator(use_rust=False) as validator:
        for item in weird_inputs:
            report = validator.validate_footprint(item)
            assert isinstance(report.valid, bool)
            if isinstance(item, dict):
                mig = migrate_v2_to_v3(item)
                assert mig.target_version == "3.0.0"


def test_mcp_raw_line_fuzz() -> None:
    samples = [
        b"",
        b"   \n",
        b"not json\n",
        b"[]\n",
        b"\xff\xfe\xfd\n",
        b'{"jsonrpc":"1.0","method":123}\n',
    ]
    for raw in samples:
        resp = handle_raw_line(raw)
        if raw.strip():
            assert resp is not None
