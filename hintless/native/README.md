# Native HintlessPIR adapters

These adapters compile against the repository's pinned `hintless_pir` submodule. Initialize it from the repository root with:

```bash
git submodule update --init --recursive
```

Build the native targets from the root Bazel workspace:

```bash
bazel build //hintless/native:pir_server_stdio
bazel build //hintless/native:pir_client_cli
```

The stdio server reads the fixed-size bucket file once, appends all padded matrix records, preprocesses once, writes `pir_public_params.pb` in its working directory, then accepts one serialized `HintlessPirRequest` per input line (hex) and writes one serialized `HintlessPirResponse` per output line (hex). It does not receive a plaintext record index.

The CLI client is a local request/recovery utility. The browser uses the WebAssembly C ABI in `hintless/wasm/client_abi.cc` instead.

Caution: `pir_config.h` starts from the upstream end-to-end test parameters. Those are example parameters, not a reviewed production parameter set. Dimensions and record bit size must match the actual padded database. Cryptographic parameters must be reviewed before deployment.
