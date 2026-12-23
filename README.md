# SMACT

SMACT is a prototype for taxonomic classification using minimizer lookups over a fixed-record database and a browser client backed by HintlessPIR.

> **Project status:** This is an engineering prototype, not a production-ready secure classifier or a drop-in Kraken2 replacement. The minimizer and classification algorithms are documented baselines. See [Kraken2 compatibility](docs/COMPATIBILITY.md) and the security notes below.

## What is in the repository?

- `builder/` — builds a deterministic minimizer-to-taxonomy database from FASTA and NCBI-style `nodes.dmp`.
- `server/` — HTTP gateway for a persistent native HintlessPIR worker. The older local plaintext server is for development only.
- `hintless/` — native and WebAssembly adapters around Google's HintlessPIR implementation.
- `web/` — browser FASTQ interface, sequential PIR requests, and a bounded local LRU bucket cache.
- `examples/multibucket/` — small reproducible integration fixture with known expected classifications.

## Requirements

The Python database builder requires Python 3.10+ and the packages in `requirements.txt`.

The complete browser/PIR workflow additionally requires the toolchain versions and dependencies described in [the WebAssembly build guide](hintless/wasm/BUILDING.md), plus a working native HintlessPIR server build. Native and WebAssembly builds depend on the upstream HintlessPIR source and its C++ dependency graph.

## Quick start: build a database

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python -m builder.build \
  --fasta examples/multibucket/reference.fasta \
  --nodes examples/multibucket/nodes.dmp \
  --output build/multibucket \
  --k 11 --l 9 --spaces 0 \
  --bucket-capacity 8 --load-factor 0.50
```

This creates `build/multibucket/manifest.json`, `buckets.bin`, and `nodes.dmp`. The fixture deliberately uses small minimizer parameters; they are not recommended production settings.

## Run the browser integration example

After building the native HintlessPIR worker and WebAssembly client, follow [Build and run](docs/BUILD_AND_RUN.md) to start the worker/gateway and frontend. In particular, serve the frontend with the repository's header-enabled server:

```bash
python web/serve.py
```

Open <http://127.0.0.1:8000>, set the server URL to `http://localhost:8080` if that is where the gateway is listening, select `examples/multibucket/reads.fastq`, and run classification.

See [the multibucket walkthrough](examples/multibucket/README.md) for expected TaxIDs and cache behavior.

## Database builder input

- Each FASTA header must contain `kraken:taxid|<numeric-taxid>`.
- The TaxID must exist in the supplied NCBI-style `nodes.dmp`.
- Supply multiple FASTA files by repeating `--fasta`.
- The builder records input hashes and database parameters in `manifest.json`.

This prototype expects FASTA input with TaxIDs already attached. It is not a converter for Kraken2's compact database format and does not automatically create accession-to-TaxID mappings.

## Database format

- The database is a fixed-record array of buckets.
- Each slot is encoded as `<QII`: 64-bit minimizer key, 32-bit TaxID, and 32-bit flags.
- The occupied flag distinguishes a stored key of zero from an empty slot.
- Bucket selection and collision handling are deterministic for a given manifest.
- The builder fails rather than silently overflowing a bucket.
- The manifest records database dimensions, parameters, hashes, and format version.

## Compatibility and security boundaries

The minimizer implementation is a transparent canonical rolling-minimizer baseline, not a bit-for-bit port of Kraken2's scanner. Browser scoring is also a baseline and should not be described as Kraken2-equivalent. See [COMPATIBILITY.md](docs/COMPATIBILITY.md).

The intended privacy layer is HintlessPIR. PIR does not hide client IP address, timing, request count, or message sizes. Do not expose the plaintext development endpoint or an unreviewed prototype deployment to the public internet. See [HintlessPIR integration](hintless/INTEGRATION.md).

## Documentation

- [Build and run the full application](docs/BUILD_AND_RUN.md)
- [Multibucket browser integration walkthrough](examples/multibucket/README.md)
- [WebAssembly client build](hintless/wasm/BUILDING.md)
- [HintlessPIR integration boundary](hintless/INTEGRATION.md)
- [Kraken2 compatibility notes](docs/COMPATIBILITY.md)
