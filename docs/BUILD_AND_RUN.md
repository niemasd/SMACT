# Build and run TaxaPIR

This guide describes the checked-in Bazel targets and the local browser workflow. The Python database builder can be exercised independently. A full browser run requires the native HintlessPIR worker and the compiled WebAssembly client.

## 1. Clone the repository and initialize dependencies

For a new checkout:

```bash
git clone --recurse-submodules https://github.com/niemasd/TaxaPIR.git
cd TaxaPIR
```

For an existing checkout:

```bash
git submodule update --init --recursive
```

The HintlessPIR submodule is pinned by the repository. Verify the checked-out revision:

```bash
git submodule status hintless_pir
```

The revision currently recorded by the repository is `812babf1a742d08b303bf2c603dafe5916955773`.

## 2. Install the Python environment

From the repository root:

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Python 3.10+ is required.

Run the existing Python unit and gateway tests:

```bash
python -m pytest -q
```

## 3. Build the example database

```bash
python -m builder.build \
  --fasta examples/multibucket/reference.fasta \
  --nodes examples/multibucket/nodes.dmp \
  --output build/multibucket \
  --k 11 --l 9 --spaces 0 \
  --bucket-capacity 8 --load-factor 0.50
```

Check that the output contains:

```text
build/multibucket/
  buckets.bin
  manifest.json
  nodes.dmp
```

The manifest contains the database dimensions (`db_rows`, `db_cols`), addressable `bucket_count`, padded `pir_record_count`, bucket capacity, record size, minimizer parameters, and input hashes. The native worker consumes the padded matrix. Its dimensions and record bit size must agree with this manifest.

For a larger database, provide FASTA files whose headers contain `kraken:taxid|TAXID`, and repeat `--fasta` for each input file. The corresponding TaxIDs must exist in `nodes.dmp`. This builder does not convert a Kraken2 compact database or create accession-to-TaxID mappings.

## 4. Build the native HintlessPIR worker

The root Bazel workspace already includes the pinned HintlessPIR submodule. Build the checked-in target:

```bash
bazel build //hintless/native:pir_server_stdio
```

The executable is expected at:

```text
bazel-bin/hintless/native/pir_server_stdio
```

The worker accepts:

```text
BUCKETS.bin ROWS COLS RECORD_BYTES
```

The supplied worker loads the fixed-record database, preprocesses it once, writes `pir_public_params.pb` in its working directory, then accepts one serialized protobuf request per input line (hex) and writes one serialized response per output line (hex). The gateway starts the worker with a private temporary working directory and reads the public-parameter file from that directory.

## 5. Build the WebAssembly client

The current repository toolchain is configured for Linux with Debian-style Emscripten paths. The checked-in `.bazelrc` defines the `wasm` configuration.

Build the target:

```bash
bazel build --config=wasm //hintless/wasm:pir_client
```

The target uses `-sSINGLE_FILE=1`, so Emscripten embeds the WASM payload in the generated JavaScript. It does not require a separate `.wasm` file for this configuration.

Copy the Bazel output into the frontend:

```bash
cp -L bazel-bin/hintless/wasm/pir_client web/pir_client.js
```

The generated module factory is named `createPirModule`, matching `web/pir_transport.js`. The target enables `-sWASM_BIGINT=1`, which is required because the JavaScript transport passes 64-bit values as JavaScript `BigInt`. It explicitly exports both `HEAPU8` and `HEAPU32`, which the transport uses to exchange buffers and pointers.

See [the WASM build notes](../hintless/wasm/BUILDING.md) for toolchain details and troubleshooting.

## 6. Start the native PIR gateway

From the repository root, with the Python virtual environment active:

```bash
python run_gateway.py --database build/multibucket
```

The launcher uses `bazel-bin/hintless/native/pir_server_stdio` by default. Use `--worker` to specify a different executable. The gateway listens on `127.0.0.1:8080` by default.

The gateway endpoints used by the browser are:

| Endpoint | Purpose |
|---|---|
| `GET /manifest` | Database and minimizer metadata |
| `GET /taxonomy` | Taxonomy parent/rank data |
| `GET /pir/public-params` | Public HintlessPIR client parameters |
| `POST /pir/query` | Serialized encrypted PIR request/response |

The native worker preprocesses the database at startup. The first startup can take noticeably longer than later HTTP requests. The public-parameters endpoint returns HTTP 503 until the worker has emitted its parameters. The launcher uses a fresh temporary working directory, avoiding accidental reuse of stale public-parameter files from an earlier run.

For a non-local frontend origin, set `TAXAPIR_CORS_ORIGINS` to a comma-separated list of allowed origins, for example:

```bash
TAXAPIR_CORS_ORIGINS="https://example.org" python run_gateway.py
```

Do not use `*` for an internet-facing deployment. Put the gateway behind HTTPS outside local development. CORS is not authentication and does not make an internet-facing prototype deployment safe.

## 7. Start the browser frontend

In a second terminal, from the repository root:

```bash
python web/serve.py
```

Open <http://127.0.0.1:8000>. Leave the Server URL at `http://localhost:8080`, select a FASTQ file, and click **Classify sequentially**.

Use `web/serve.py` rather than an arbitrary static server. It supplies the cross-origin isolation headers:

- `Cross-Origin-Opener-Policy: same-origin`
- `Cross-Origin-Embedder-Policy: require-corp`

The browser currently expects standard four-line FASTQ records. Read sequences are normalized to uppercase. Quality scores are parsed as part of the FASTQ record but are not currently used for filtering.

## 8. Verify the integration

Use the reproducible fixture and expected results in [examples/multibucket/README.md](../examples/multibucket/README.md).

The browser status line reports processed reads and local cache hits. The current client performs sequential lookups. Repeated reads should reuse cached bucket records, reducing the number of PIR requests after the first read has populated the cache.

## Troubleshooting

### Bazel cannot find HintlessPIR targets

Initialize the submodule and verify that `git submodule status hintless_pir` reports the pinned revision. Then retry the Bazel build.

### `PIR public parameters are not ready` / HTTP 503

The worker has not completed preprocessing or has exited. Check the gateway terminal for worker stderr. The gateway uses a fresh temporary worker directory for each launch.

### Browser cannot load the WASM module

Confirm `web/pir_client.js` exists and was copied from the output of the WASM Bazel target. The current target uses `SINGLE_FILE=1`; a separate `.wasm` file is not expected.

### `SharedArrayBuffer` or cross-origin isolation errors

Use `python web/serve.py` and verify the two COOP/COEP response headers on the frontend response.

### BigInt conversion or 64-bit argument errors

Rebuild the WASM target with the repository's `--config=wasm` configuration and use the current `web/pir_transport.js`. The build must retain `-sWASM_BIGINT=1`.

### Port 8080 is already in use

Stop the old gateway process before starting another instance. The gateway shuts down its worker when it exits, but a forcibly terminated gateway may leave a worker process. Check the process list before restarting.

### Browser loads the page but classification fails

Check that the gateway URL is correct and that `/manifest`, `/taxonomy`, and `/pir/public-params` return successfully. Then inspect the gateway and worker stderr. The browser sends sequential requests to `/pir/query`; the worker must remain alive and preserve the line-oriented protocol.

## Security notes

- `server/app.py` is a plaintext development API and leaks the requested bucket index through `/dev/bucket/{index}`. It is not the PIR gateway.
- The HTTP gateway should be deployed behind HTTPS outside local development, and the current prototype should not be exposed as a public service.
- HintlessPIR is intended to hide the selected database record under its protocol assumptions. It does not hide client IP, timing, request count, or message sizes.
- Avoid logging request bodies or client-side record indices.
- The browser's LRU cache contains previously retrieved database buckets on the client.
