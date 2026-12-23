# HintlessPIR integration

TaxaPIR uses Google's Hintless SimplePIR implementation as a pinned Git submodule.

- Upstream: <https://github.com/google/hintless_pir>
- Paper: <https://eprint.iacr.org/2023/1733>
- Submodule path: `hintless_pir`
- Revision currently pinned by this repository: `812babf1a742d08b303bf2c603dafe5916955773`

## Initialize the dependency

Clone TaxaPIR with submodules:

```bash
git clone --recurse-submodules https://github.com/niemasd/TaxaPIR.git
cd TaxaPIR
```

Or initialize the dependency in an existing checkout:

```bash
git submodule update --init --recursive
git submodule status hintless_pir
```

Do not clone a second copy of HintlessPIR into `third_party/`; the root `MODULE.bazel` uses a local path override for the checked-out submodule.

## Build the supplied adapters

The root Bazel workspace already contains application targets:

```bash
bazel build //hintless/native:pir_server_stdio
bazel build //hintless/native:pir_client_cli
bazel build --config=wasm //hintless/wasm:pir_client
```

The native targets are defined in `hintless/native/BUILD.bazel`; the browser target is defined in `hintless/wasm/BUILD.bazel`. The WebAssembly toolchain is configured in `.bazelrc` and `tools/wasm_probe/`.

The checked-in server adapter is `hintless/native/server_stdio.cc`. It loads the fixed-record database, preprocesses once, writes `pir_public_params.pb`, and then handles a line-oriented stream of hex-encoded protobuf requests and responses. The browser C ABI is implemented in `hintless/wasm/client_abi.cc`; JavaScript transport lives in `web/pir_transport.js`.

## Database and protocol invariants

- `db_rows * db_cols` equals the padded PIR record count (`pir_record_count`).
- The database file contains exactly `pir_record_count * record_bytes` bytes.
- The upstream record bit size equals `record_bytes * 8`, where `record_bytes` is `bucket_capacity * 16`.
- The builder's addressable `bucket_count` may be smaller than the padded PIR record count. Only indices below `bucket_count` correspond to real addressable buckets; extra matrix records are padding.
- The native database is loaded and preprocessed once at worker startup.
- The client sends a PIR record index only inside the encrypted HintlessPIR request. It is not placed in the HTTP URL or headers.
- HTTP request bodies contain serialized protobuf requests; response bodies contain serialized protobuf responses.
- Client recovery must yield exactly one `record_bytes`-long record.
- The browser verifies bucket contents locally against the requested minimizer.
- The upstream submodule revision and cryptographic parameters are part of the build identity.

## Parameters and security

`hintless/native/pir_config.h` starts from parameters used by an upstream end-to-end test. They are example parameters, not a reviewed production parameter set. Database dimensions and record size must match the generated manifest. Cryptographic parameters, implementation assumptions, operational controls, and deployment configuration require independent review before handling sensitive data.

PIR does not hide client IP addresses, timing, request counts, or message sizes. The plaintext endpoint in `server/app.py` is for local development only and must never be presented as a PIR-protected service.

See [the complete build/run guide](../docs/BUILD_AND_RUN.md) and [the WebAssembly build notes](wasm/BUILDING.md).
