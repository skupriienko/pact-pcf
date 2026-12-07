# Security Policy

## Supported Versions

| Version | Supported |
| :--- | :--- |
| `1.0.x` | Yes |

## Security Design

- **Zero Third-Party Runtime Dependencies**: Pure Python 3.11+ standard library.
- **Pure Safe Rust Worker (`#![forbid(unsafe_code)]`)**: No `unsafe`, no `cdylib`, no `ctypes`, no `extern "C"`, no `pyo3`. Communicates via persistent `--worker` JSON-line stdio subprocess IPC with `list[str]` arguments (never `shell=True`).
- **MCP 4 MiB Frame Guard**: `wbcsd-pact-v3-pcf-gate-mcp` enforces a strict `4 * 1024 * 1024` byte limit per stdio JSON-RPC line.
- **No Secret Storage**: Stateless validation; license tokens are read from `WBCSD_PACT_LICENSE_KEY` in memory and never logged or persisted.

## Reporting a Vulnerability

Please open a private security advisory or issue at `https://github.com/skupriienko/wbcsd-pact-v3-pcf-gate/issues` with reproduction steps. Do not include live commercial tokens or proprietary PCF data in public reports.
