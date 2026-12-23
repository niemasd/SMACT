# Multibucket browser integration example

This fixture is a small end-to-end check of the TaxaPIR builder, native HintlessPIR worker, browser WebAssembly client, taxonomy handling, and local bucket cache.

It is deliberately small and deterministic. It is a functional integration example, not a performance benchmark or a test of Kraken2 output compatibility.

## Files

- `reference.fasta` — three reference sequences with Kraken-style TaxID headers.
- `nodes.dmp` — minimal taxonomy with two genera and three species.
- `reads.fastq` — eight reads: two reads per species, one mixed-genus read, and one all-ambiguous read.

## 1. Build the fixture database

Run from the repository root:

```bash
python -m builder.build \
  --fasta examples/multibucket/reference.fasta \
  --nodes examples/multibucket/nodes.dmp \
  --output build/multibucket \
  --k 11 --l 9 --spaces 0 \
  --bucket-capacity 8 --load-factor 0.50
```

The build creates `build/multibucket/manifest.json`, `buckets.bin`, and `nodes.dmp`. The small `k=11`, `l=9`, `spaces=0` settings are specific to this fixture.

## 2. Build the native and browser clients

From the repository root:

```bash
git submodule update --init --recursive
bazel build //hintless/native:pir_server_stdio
bazel build --config=wasm //hintless/wasm:pir_client
cp -L bazel-bin/hintless/wasm/pir_client web/pir_client.js
```

The current WASM target uses `SINGLE_FILE=1`, so only `web/pir_client.js` is needed.

## 3. Start the gateway and frontend

In the first terminal:

```bash
python run_gateway.py --database build/multibucket
```

In a second terminal:

```bash
python web/serve.py
```

Open <http://127.0.0.1:8000>. Set **Server URL** to `http://localhost:8080`, select `examples/multibucket/reads.fastq`, and click **Classify sequentially**.

## 4. Expected classifications

| Read | Expected TaxID | Interpretation |
|---|---:|---|
| `species_A_read1` | 11 | Species A |
| `species_A_read2` | 11 | Species A |
| `species_B_read1` | 12 | Species B |
| `species_B_read2` | 12 | Species B |
| `species_C_read1` | 21 | Species C |
| `species_C_read2` | 21 | Species C |
| `mixed_A_B` | 10 | Lowest shared genus for species A and B |
| `ambiguous_N` | 1 | Root; no informative minimizers |

The browser should report all eight reads as processed. Minimizer counts and cache-hit counts are implementation details and can vary if the index or client changes; the TaxID assignments above are the expected results for the documented parameters.

## 5. What this example checks

- Species-level lookups for each of the three references.
- A mixed read whose informative minimizers map to two species under the same genus; the result should be their shared genus, TaxID 10.
- An all-`N` read, which produces no informative minimizers and resolves to the taxonomy root, TaxID 1.
- Repeated reads and reuse of cached buckets by the browser's LRU cache.
- Sequential browser requests through the gateway and native PIR worker.
- Uppercase normalization of input read sequences.

The browser status line includes the total number of local cache hits. The first reads populate the cache; later reads should reuse cached bucket records.

## Troubleshooting

- If the manifest or taxonomy fails to load, confirm the Server URL and that the gateway is running.
- If public parameters return HTTP 503, wait for native preprocessing to finish and inspect the gateway terminal for worker errors.
- If the browser reports a cross-origin isolation error, start the frontend with `python web/serve.py`.
- If the WASM module fails to initialize, verify that `web/pir_client.js` exists and came from the current `--config=wasm` build.
