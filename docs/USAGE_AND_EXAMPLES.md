# Usage and Examples

## Python API

```python
from pact_pcf import PactV3Validator, migrate_v2_to_v3

with PactV3Validator() as validator:
    report = validator.validate_footprint(footprint_dict)
    print(report.valid, report.error_count)
```

## CLI Subcommands

- `pact-pcf validate <file.json> --json`
- `pact-pcf validate-events <event.json> --json`
- `pact-pcf migrate-v2-to-v3 <v2.json> -o <v3.json> --json`
- `pact-pcf audit-dqi <file.json> --json`
- `pact-pcf verify-license --json`
- `pact-pcf benchmark --count 500 --json`
- `pact-pcf mcp`

## Runnable Examples

- `examples/01_quickstart.py`: Single footprint validation and DQI audit.
- `examples/02_real_world_pipeline.py`: Migrating a PACT v2.1.0 payload to v3.0.0 and validating `/3/events` CloudEvents.
- `examples/03_edge_cases_and_benchmark.py`: Boundary gate rejections (`>5%` exempted emissions, packaging incoherence, mutual exclusivity) and batch throughput benchmark.
