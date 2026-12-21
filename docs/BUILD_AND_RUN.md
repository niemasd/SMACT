
# Build and run guide

## 1. Build the offline database

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m builder.build \
  --fasta reference-with-kraken-taxids.fna \
  --nodes nodes.dmp --output build/kraken-pir \
  --k 35 --l 31 --spaces 7 --bucket-capacity 32
```

Manifest includes `db_rows`, `db_cols`, `record_bytes`, and `pir_record_count`. The builder pads the last PIR matrix row with empty buckets. Every bucket record is fixed size.

The FASTA headers must contain `kraken:taxid|<numeric-taxid>`. For a real Kraken2 Standard build, export/prepare reference FASTA records with these headers and preserve the corresponding taxonomy. This prototype builder is not yet a converter for Kraken2's proprietary compact hash database.

## 2. Build native HintlessPIR adapters

Clone Google's upstream source at a fixed commit and use its Bazel workspace:

```bash
git clone https://github.com/google/hintless_pir third_party/hintless_pir
```

Copy `hintless/native/pir_config.h`, `server_stdio.cc`, and `client_cli.cc` into the upstream checkout under `hintless_simplepir/` (adjust include paths). Merge `hintless/native/BUILD.fragment` into upstream `hintless_simplepir/BUILD`. Add the app source labels in the parent workspace or copy the source files into that package.

Build:
```bash
cd third_party/hintless_pir
bazel build //hintless_simplepir:pir_server_stdio //hintless_simplepir:pir_client_cli
```

The app's `pir_config.h` uses the same example parameters as the upstream `HintlessSimplePir.EndToEndTest`. Those parameters are a starting point only; check database dimensions, record bit size, security, and performance before scaling.

## 3. Start the persistent PIR server

```bash
./bazel-bin/hintless_simplepir/pir_server_stdio \
  ../build/kraken-pir/buckets.bin \
  "$(jq -r .db_rows ../build/kraken-pir/manifest.json)" \
  "$(jq -r .db_cols ../build/kraken-pir/manifest.json)" \
  "$(jq -r .record_bytes ../build/kraken-pir/manifest.json)"
```

It preprocesses once, writes `pir_public_params.pb` in its working directory, then reads one hex-encoded serialized HintlessPirRequest per stdin line and writes one hex-encoded serialized HintlessPirResponse per stdout line. Keep stdout reserved for protocol responses; diagnostics go to stderr.

Start the HTTP gateway in a second terminal. The gateway launches/owns the worker process in production; the standalone command above is useful for local CLI experiments. Example gateway launcher:

```python
from server.hintless_gateway import create_app
import uvicorn
m=json.load(open("build/kraken-pir/manifest.json"))
cmd=["./pir_server_stdio","build/kraken-pir/buckets.bin",
     str(m["db_rows"]),str(m["db_cols"]),str(m["record_bytes"])]
uvicorn.run(create_app("build/kraken-pir",cmd),host="127.0.0.1",port=8080)
```

For that snippet, add `import json`. The gateway keeps one worker alive, so preprocessing is not repeated per request. Run behind HTTPS in deployment. The request index is never included in the URL or HTTP metadata.

## 4. Build WebAssembly client

The C ABI in `hintless/wasm/client_abi.cc` wraps the upstream client and protobuf request/response serialization. Build the complete dependency graph with an Emscripten toolchain; do not compile native objects and link them into wasm. Start with `hintless/wasm/BUILDING.md`. A Bazel emsdk toolchain is preferable because SHELL Encryption, Abseil, protobuf, Eigen, and the HintlessPIR client must all target wasm.

Copy generated `pir_client.js` and `pir_client.wasm` to `web/`. In `web/index.html`, load the generated module factory and import `createPirClient` from `pir_transport.js`. The client must initialize once with `/pir/public-params`, then issue sequential requests.

## 5. Security notes

- Never enable the old `/dev/bucket/{index}` route outside local testing.
- Use HTTPS. The server still sees IP, timing, request count, and message sizes.
- Keep request/response bodies binary protobuf; no index in path, query, headers, or logs.
- The server's public parameters are not secret. Protect the database files and deployment host normally.
- The client cache stores already-retrieved buckets locally. Its contents are not a substitute for PIR.
