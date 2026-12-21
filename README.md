# PIR Taxonomic Classifier — initial prototype

A reproducible proof-of-concept scaffold for Kraken2-inspired minimizer classification with a PIR-ready fixed-record database and a browser client.

## Important status / security boundary

This repository is an **engineering prototype**, not yet an end-to-end secure PIR classifier.

- `builder/` builds an exact, deterministic minimizer → LCA index from FASTA files and NCBI-style `nodes.dmp`.
- `server/` provides a local **plaintext development transport** so the full data path can be tested. It is deliberately named and documented as insecure.
- `hintless/` documents the native HintlessPIR integration boundary and pins the upstream repository URL. Native C++ adapters are supplied in `hintless/native/` and a browser C ABI wrapper is supplied in `hintless/wasm/`. They call the upstream HintlessPIR `Client` and `Server` APIs and use the upstream protobuf wire types. The adapters are source-level integration code and still need compiling/debugging in the upstream Bazel workspace.
- `web/` provides a FASTQ browser UI, sequential lookups, a bounded LRU bucket cache, and classification scaffolding.
- The minimizer routine is a deterministic, transparent baseline. It is **not claimed to be bit-for-bit Kraken2-compatible**. Exact compatibility requires porting Kraken2's `MinimizerScanner` behavior (including spaced-seed mask, hash/toggle masks, ambiguity handling, and minimizer grouping) and validating against upstream fixtures.

The first milestone is reproducible data + exact lookup semantics. The second is replacing the development transport with actual HintlessPIR without changing the index/classifier API.

## Quick start (Python 3.10+)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest
```

Build a tiny test database:

```bash
python -m builder.build \
  --fasta examples/reference.fasta \
  --nodes examples/nodes.dmp \
  --output build/demo \
  --k 5 --l 3 --spaces 0 \
  --bucket-capacity 16 --load-factor 0.70
```

Start the **insecure local development server**:

```bash
python -m server.app --database build/demo --port 8080
```

Open `http://localhost:8080` (or serve `web/` with any static web server). Select `examples/reads.fastq`.

For a full Standard database, supply the FASTA files and taxonomy extracted from a Kraken2 database build. The builder accepts multiple FASTA files by repeating `--fasta`. Do not assume the resulting assignments will exactly match Kraken2: see `docs/COMPATIBILITY.md`.

## Database format

- Every PIR logical record is one fixed-size bucket.
- Each slot is `<QII`: 64-bit minimizer key, 32-bit TaxID, 32-bit flags.
- Empty slots have flags `0`; occupied slots have flags bit 0 set, so minimizer key `0` is representable.
- Bucket selection is a replaceable function: `bucket_index(minimizer, seed, bucket_count)`.
- Collision resolution is exact linear probing within a bucket.
- Builder fails rather than silently overflowing a bucket.
- The manifest records parameters, hash seed, bucket count/capacity, taxonomy file hash, input file hashes, and format version.

A 64-bit key is used for this prototype. This is suitable for the demonstrator, but a production format should define collision-free minimizer encoding or store a wider exact key where required.

## What is and is not Kraken2 behavior

The default nucleotide settings are `k=35`, `l=31`, and `minimizer_spaces=7`. Kraken2's spaced-seed mask is constructed as `1` repeated `(l - 2s)` followed by `01` repeated `s`; its scanner has additional ordering/hash behavior. This prototype exposes `k`, `l`, and `spaces`, but its simple rolling canonical minimizer is an explicitly documented approximation until the upstream scanner is ported.

The LCA is computed across all taxa that contain a minimizer. The browser aggregates LCA votes up the taxonomy tree and chooses a deepest supported node. This is a transparent baseline, not a claim of exact Kraken2 classification equivalence.

## HintlessPIR integration

Upstream: https://github.com/google/hintless_pir  
Paper: https://eprint.iacr.org/2023/1733

Google's implementation uses Bazel and C++ dependencies including SHELL, Eigen, and Abseil. Its documented public flow includes client request generation/recovery and server preprocessing/request handling. The adapter must:
1. agree on `db_rows`, `db_cols`, record bit size, and cryptographic parameters;
2. serialize one encrypted request per lookup;
3. call the native server request handler;
4. serialize the response;
5. call client recovery;
6. verify that recovered bytes are exactly one fixed-size bucket.

See `hintless/INTEGRATION.md`. Do not expose the development server to the internet or use it for sensitive reads.

## Security model

The intended target is HintlessPIR's semi-honest, single-server computational privacy model. Even with real PIR, the server learns IP, timing, request count, and request/response sizes. The server does not learn the selected database index under the protocol assumptions. PIR does not prevent a client from enumerating the public database.


See [`docs/BUILD_AND_RUN.md`](docs/BUILD_AND_RUN.md) for native build, gateway, and browser instructions. The native/WASM code is supplied as source and has not been compiled in this environment.
