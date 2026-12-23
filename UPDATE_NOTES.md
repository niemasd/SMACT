# SMACT collaborator-readiness update

This archive contains a set of proposed file replacements/additions for the repository revision reviewed on 2026-12-23.

## Included changes

- Updated README, build/run instructions, HintlessPIR integration notes, WASM build guide, and multibucket walkthrough.
- Added `run_gateway.py` so the local gateway can be started without a hand-written launcher or placeholder binary path.
- Updated gateway lifecycle handling to stop the native worker and use a per-run temporary worker directory for public parameters.
- Made gateway CORS origins configurable, with localhost-only defaults.
- Added database file size validation to the native worker before preprocessing.
- Normalized FASTQ read sequences to uppercase and added basic record structure/sequence-quality checks.
- Added HTTP response checks, WebAssembly output-length validation, and allocation cleanup in the browser transport.
- Exported `HEAPU32` from the WASM target, matching the pointer reads in the JavaScript transport.
- Marked the old native BUILD fragment as deprecated.
- Added contributor and security guidance plus a GitHub Actions workflow for the existing Python tests.

## Validation performed

- Python syntax compilation passed for `server/hintless_gateway.py` and `run_gateway.py`.
- Node syntax checks passed for `web/app.js` and `web/pir_transport.js`.
- A mock-worker gateway smoke test passed for `/manifest`, `/taxonomy`, `/pir/public-params`, and `/pir/query`; the test also exercised the app lifespan shutdown.

## Not verified

- Native Bazel compilation.
- Emscripten/Bazel WebAssembly compilation.
- Full browser classification with the real HintlessPIR worker.
- Full Python pytest suite against a fresh checkout.

The archive contains files to apply; it does not modify or commit the GitHub repository automatically.
