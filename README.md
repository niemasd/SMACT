# TaxaPIR

**PIR-Based Taxonomic Classification Using Minimizer Indexes**

TaxaPIR is a research prototype for taxonomic classification using minimizer lookups over a fixed-record database and a browser client backed by HintlessPIR.

> **Project status:** TaxaPIR is an engineering prototype. It is not a production-ready secure classifier or a drop-in Kraken2 replacement. Its minimizer and classification algorithms are documented baselines, not bit-for-bit Kraken2 implementations. See [Kraken2 compatibility](docs/COMPATIBILITY.md) and [Security](SECURITY.md).

## Repository layout

- `builder/` — builds a deterministic minimizer-to-taxonomy database from FASTA and NCBI-style `nodes.dmp`.
- `server/` — HTTP gateway for a persistent native HintlessPIR worker. `server/app.py` is a plaintext development server only.
- `hintless/` — native and WebAssembly adapters around the pinned Google HintlessPIR dependency.
- `web/` — browser FASTQ interface, sequential PIR requests, and a bounded local LRU bucket cache.
- `examples/multibucket/` — small integration fixture with expected classifications.
- `tests/` — unit and gateway smoke tests.

## Requirements

The Python builder requires Python 3.10+ and the packages in `requirements.txt`.

The full browser/PIR workflow additionally requires Bazel 9.4.0, Emscripten 3.1.69, LLVM/LLD 19, Node.js, and the Linux toolchain layout configured in `tools/wasm_probe/cc_toolchain_config.bzl`. The current WASM toolchain uses fixed Debian paths; it is not yet a portable macOS or Windows build.

Clone with the HintlessPIR submodule:

```bash
git clone --recurse-submodules https://github.com/niemasd/TaxaPIR.git
cd TaxaPIR
```

For an existing checkout, initialize or update the pinned submodule:

```bash
git submodule update --init --recursive
```

## Quick start: Python builder

The Python-only builder can be used without building the native PIR server or WASM client:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt

python -m builder.build \
  --fasta examples/multibucket/reference.fasta \
  --nodes examples/multibucket/nodes.dmp \
  --output build/multibucket \
  --k 11 --l 9 --spaces 0 \
  --bucket-capacity 8 --load-factor 0.50
```

This creates `build/multibucket/manifest.json`, `buckets.bin`, and `nodes.dmp`. The small minimizer parameters are chosen for the fixture and are not recommended production settings.

## Run the browser integration example

Follow [Build and run](docs/BUILD_AND_RUN.md) for the native and WASM builds. The configured WASM Bazel target uses Emscripten `SINGLE_FILE=1`, so the output is copied into the frontend as one JavaScript file:

```bash
cp -L bazel-bin/hintless/wasm/pir_client web/pir_client.js
```

Start the native PIR gateway and the frontend in separate terminals:

```bash
python run_gateway.py --database build/multibucket
```

```bash
python web/serve.py
```

Open <http://127.0.0.1:8000>, leave the Server URL at `http://localhost:8080`, select `examples/multibucket/reads.fastq`, and run classification. See [the multibucket walkthrough](examples/multibucket/README.md) for expected TaxIDs.

## Database builder input

- Each FASTA header must contain `kraken:taxid|<numeric-taxid>`.
- The TaxID must exist in the supplied NCBI-style `nodes.dmp`.
- Supply multiple FASTA files by repeating `--fasta`.
- The builder records input hashes and database parameters in `manifest.json`.

This prototype expects FASTA input with TaxIDs already attached. It does not convert Kraken2's compact database format or create accession-to-TaxID mappings automatically.

## Database format

- The database is a fixed-record array of buckets.
- Each slot is encoded as `<QII`: 64-bit minimizer key, 32-bit TaxID, and 32-bit flags.
- The occupied flag distinguishes a stored key of zero from an empty slot.
- `bucket_count` is the number of addressable buckets.
- The PIR matrix is padded to `db_rows * db_cols`; this padded size is `pir_record_count`.
- Bucket selection and collision handling are deterministic for a given manifest.
- The builder fails rather than silently overflowing a bucket.
- The manifest records database dimensions, parameters, hashes, and format version.

## Compatibility and security boundaries

The minimizer implementation is a transparent canonical rolling-minimizer baseline, not a bit-for-bit port of Kraken2's scanner. Browser scoring is also a baseline and should not be described as Kraken2-equivalent. See [COMPATIBILITY.md](docs/COMPATIBILITY.md).

The intended privacy layer is HintlessPIR. PIR does not hide client IP address, timing, request count, or message sizes. Do not expose the plaintext development endpoint or an unreviewed prototype deployment to the public internet. See [SECURITY.md](SECURITY.md) and [HintlessPIR integration](hintless/INTEGRATION.md).

## How to cite

Citation metadata is provided in [`CITATION.cff`](CITATION.cff). GitHub can use this file to display a citation for the repository. See [CHANGELOG.md](CHANGELOG.md) for project changes.

## License

The top-level `LICENSE` contains the GNU General Public License, version 3. The HintlessPIR submodule and other dependencies retain their own license and notice requirements; consult their upstream license files before redistribution.

## Documentation

- [Build and run the full application](docs/BUILD_AND_RUN.md)
- [Multibucket browser integration walkthrough](examples/multibucket/README.md)
- [WebAssembly client build](hintless/wasm/BUILDING.md)
- [HintlessPIR integration](hintless/INTEGRATION.md)
- [Kraken2 compatibility notes](docs/COMPATIBILITY.md)
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [Citation metadata](CITATION.cff)
