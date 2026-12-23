# Build the HintlessPIR browser client

The browser client is a WebAssembly build of the native HintlessPIR client adapter. JavaScript transports serialized protobuf request/response bytes; it does not implement the PIR cryptography.

> **Build status:** The dependency graph includes upstream HintlessPIR, SHELL Encryption, protobuf, Abseil, Eigen, and related C++ dependencies. Emscripten compatibility depends on the exact upstream revision and toolchain. Treat the commands below as a build procedure to validate against the checked-out source, not as a guarantee that every upstream dependency is already Emscripten-clean.

## Requirements

Use the toolchain versions documented by the current repository environment/build configuration. The documented setup has used:

- Emscripten (`emcc` and `em++`);
- LLVM/LLD;
- Node.js;
- Bazel;
- the HintlessPIR source dependency initialized at the revision expected by this checkout.

Verify the tools before building:

```bash
emcc --version
em++ --version
node --version
bazel --version
em-config EMSCRIPTEN_ROOT
```

Initialize the HintlessPIR dependency using the repository's configured submodule/dependency mechanism. If it is a Git submodule:

```bash
git submodule update --init --recursive
```

If the checkout does not define HintlessPIR as a submodule, use the source location and revision specified by the repository's native build configuration. Do not silently substitute an arbitrary upstream revision.

## Build approach

Build the native HintlessPIR adapter first and confirm it works with the matching upstream APIs. Then build the client and all transitive dependencies for WebAssembly. Do not link native `.o` files into a WebAssembly binary.

A Bazel Emscripten toolchain is preferable because it ensures that protobuf, SHELL Encryption, Abseil, Eigen, and all other dependencies are compiled for the same target. Architecture-specific dependencies may require supported scalar implementations or platform guards.

The C ABI source is `hintless/wasm/client_abi.cc`. Its exported operations are consumed by `web/pir_transport.js`.

## Required Emscripten settings and exports

The generated module must:
- use a modularized factory named `createPirModule` (or match the factory name imported by the browser code);
- enable `-sWASM_BIGINT=1`, because the JavaScript transport passes 64-bit arguments as `BigInt`;
- allow memory growth if required by the client;
- export the C ABI functions used by `web/pir_transport.js`;
- expose the heap view used by the transport.

The current transport expects these C exports:

```text
_malloc
_free
_pir_client_init
_pir_generate_request
_pir_recover_response
_pir_free
```

It also expects the Emscripten `HEAPU8` view.

## Output files

Place the generated artifacts in `web/`:

```text
web/pir_client.js
web/pir_client.wasm
```

The HTML loads `pir_client.js`; the module loader must be able to find the matching `.wasm` file. Keep the generated JavaScript and WASM files from the same build.

## Verify in the browser

Start the gateway and frontend as described in [docs/BUILD_AND_RUN.md](../../docs/BUILD_AND_RUN.md). The frontend must be served with the COOP/COEP headers provided by:

```bash
python web/serve.py
```

Then run the [multibucket integration fixture](../../examples/multibucket/README.md). It exercises species-level results, a mixed-genus result, an all-ambiguous read, and repeated-read cache reuse.

## Common failures

- **BigInt conversion errors:** rebuild with `-sWASM_BIGINT=1` and use the current `web/pir_transport.js`.
- **Module or WASM file not found:** ensure both generated files are in `web/` and the JS loader points to the matching WASM filename.
- **Cross-origin isolation errors:** serve the frontend using `python web/serve.py`; a generic static server may omit required COOP/COEP headers.
- **Linker failures in dependencies:** confirm every dependency is being compiled for the WebAssembly target. Native object files cannot be linked into the WASM module.
