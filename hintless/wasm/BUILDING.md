# Build the HintlessPIR browser client

The browser client is a WebAssembly build of the HintlessPIR client adapter. JavaScript transports serialized protobuf request/response bytes; it does not implement the PIR cryptography.

The current repository target uses Emscripten `SINGLE_FILE=1`. The generated WebAssembly payload is embedded in the JavaScript output, so the browser setup uses one file: `web/pir_client.js`.

## Requirements and supported environment

The checked-in Bazel toolchain currently assumes a Debian/Ubuntu-style Linux environment with:

- Bazel 9.4.0;
- Emscripten 3.1.69 (`emcc`, `em++`, `emar`);
- LLVM/LLD 19;
- Node.js;
- the pinned `hintless_pir` submodule initialized.

The custom toolchain in `tools/wasm_probe/cc_toolchain_config.bzl` contains absolute paths such as `/usr/bin/em++` and `/usr/lib/llvm-19`. Other operating systems or installation layouts are not yet supported without adapting the toolchain configuration.

Verify the installed tools:

```bash
bazel --version
emcc --version
em++ --version
emar --version
node --version
em-config EMSCRIPTEN_ROOT
```

Initialize the pinned dependency from the repository root:

```bash
git submodule update --init --recursive
git submodule status hintless_pir
```

The expected submodule revision is recorded in the root Git tree and is currently `812babf1a742d08b303bf2c603dafe5916955773`.

## Build

From the TaxaPIR repository root:

```bash
bazel build --config=wasm //hintless/wasm:pir_client
```

The output target is:

```text
bazel-bin/hintless/wasm/pir_client
```

Copy the generated JavaScript module into the web directory:

```bash
cp -L bazel-bin/hintless/wasm/pir_client web/pir_client.js
```

The active Bazel target is `hintless/wasm/BUILD.bazel`. Its Emscripten link options specify:

- `-sMODULARIZE=1`;
- `-sEXPORT_NAME=createPirModule`;
- `-sSINGLE_FILE=1`;
- `-sALLOW_MEMORY_GROWTH=1`;
- `-sWASM_BIGINT=1`;
- the required C ABI exports and both `HEAPU8` and `HEAPU32`.

Because `SINGLE_FILE=1` is enabled, a separate `pir_client.wasm` file is not expected for this target. Keep the generated `pir_client.js` from the same build as the native worker.

## C ABI contract

The C ABI is implemented in `hintless/wasm/client_abi.cc`. The browser transport in `web/pir_transport.js` expects:

```text
_malloc
_free
_pir_client_init
_pir_generate_request
_pir_recover_response
_pir_free
```

It also expects the Emscripten `HEAPU8` and `HEAPU32` views; both are explicitly exported by the Bazel target. `WASM_BIGINT` is required because database dimensions and record indices cross the JS/WASM boundary as 64-bit integers.

## Verify in the browser

Build the native worker, start the gateway, and serve the frontend as described in [docs/BUILD_AND_RUN.md](../../docs/BUILD_AND_RUN.md). The frontend must be served with the COOP/COEP headers provided by:

```bash
python web/serve.py
```

Then run the [multibucket integration fixture](../../examples/multibucket/README.md). It exercises species-level results, a mixed-genus result, an all-ambiguous read, and repeated-read cache reuse.

## Common failures

- **BigInt conversion errors:** rebuild with the repository's `--config=wasm` target and retain `-sWASM_BIGINT=1`.
- **Module not found:** confirm `web/pir_client.js` exists and was copied from the current Bazel output.
- **Cross-origin isolation errors:** serve the frontend using `python web/serve.py`.
- **Linker failures in dependencies:** confirm all dependencies are compiled for the WebAssembly target. Native object files cannot be linked into the WASM module.
- **Toolchain paths do not exist:** the current custom toolchain expects the Debian/Ubuntu filesystem layout documented above.
