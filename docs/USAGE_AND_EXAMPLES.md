# Usage and Examples

## Python API

```python
from wbcsd_pact_v3_pcf_gate import PactV3Validator, migrate_v2_to_v3

with PactV3Validator() as validator:
    report = validator.validate_footprint(footprint_dict)
    print(report.valid, report.error_count)
```

## CLI Subcommands

- `wbcsd-pact-v3-pcf-gate validate <file.json> --json`
- `wbcsd-pact-v3-pcf-gate validate-events <event.json> --json`
- `wbcsd-pact-v3-pcf-gate migrate-v2-to-v3 <v2.json> -o <v3.json> --json`
- `wbcsd-pact-v3-pcf-gate audit-dqi <file.json> --json`
- `wbcsd-pact-v3-pcf-gate verify-license --json`
- `wbcsd-pact-v3-pcf-gate benchmark --count 500 --json`
- `wbcsd-pact-v3-pcf-gate mcp`

## Runnable Examples

- `examples/01_quickstart.py`: Single footprint validation and DQI audit.
- `examples/02_real_world_pipeline.py`: Migrating a PACT v2.1.0 payload to v3.0.0 and validating `/3/events` CloudEvents.
- `examples/03_edge_cases_and_benchmark.py`: Boundary gate rejections (`>5%` exempted emissions, packaging incoherence, mutual exclusivity) and batch throughput benchmark.
