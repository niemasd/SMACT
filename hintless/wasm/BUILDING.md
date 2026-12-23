# WebAssembly client build

This C ABI wraps the real upstream `hintless_simplepir::Client` and protobuf wire messages. It is deliberately byte-oriented so JavaScript only transports protobuf bytes; it does not implement cryptography.

The first build attempt should be native, then Emscripten. Google's upstream repository uses Bazel. Emscripten support for this dependency graph is not guaranteed: Eigen, Abseil, protobuf, SHELL Encryption, and architecture-specific Highway code may need platform guards or scalar Highway.

Example after cloning this application under `pir-taxonomic-classifier` and placing HintlessPIR as `third_party/hintless_pir`:

```bash
source /path/to/emsdk/emsdk_env.sh
cd third_party/hintless_pir
# Build upstream library targets and protobuf first. Use the upstream MODULE.bazel
# / WORKSPACE configuration and the application BUILD target.
bazel build //hintless_simplepir:client //hintless_simplepir:serialization_cc_proto
```

The application BUILD target in this repository is a template: add it to the upstream workspace (or use a Bazel module dependency) and map the labels to the upstream exported targets. Then compile with Emscripten's clang toolchain or a registered emsdk Bazel toolchain:

```bash
em++ -std=c++20 -O3 -flto \
  -Ithird_party/hintless_pir \
  hintless/wasm/client_abi.cc \
  <upstream HintlessPIR client + LinPIR + LWE + SHELL Encryption + protobuf objects> \
  -sMODULARIZE=1 -sEXPORT_NAME=createPirModule \
  -sALLOW_MEMORY_GROWTH=1 -sWASM_BIGINT=1 \
  -sEXPORTED_FUNCTIONS='["_malloc","_free","_pir_client_init","_pir_generate_request","_pir_recover_response","_pir_free"]' \
  -sEXPORTED_RUNTIME_METHODS='["HEAPU8"]' \
  -o web/pir_client.js
```

This is a link recipe, not a claim that every upstream native dependency is currently Emscripten-clean. A robust route is a Bazel emsdk toolchain so every dependency is rebuilt for wasm; do not link native `.o` files into wasm.

# WebAssembly client build

SMACT builds the real upstream Hintless SimplePIR client for WebAssembly. The C ABI exposes byte-oriented protobuf messages; JavaScript transports encrypted requests and responses but does not implement cryptography.

## Requirements

- Debian's Emscripten package (tested with 3.1.69).
- LLVM/LLD 19.
- Node.js.
- Bazel 9.4.0.
- The HintlessPIR Git submodule initialized.

The compiler and toolchain are installed through Debian packages. No separate EMSDK download is required.

Verify the installation:

```bash
emcc --version
em++ --version
node --version
em-config EMSCRIPTEN_ROOT
```
