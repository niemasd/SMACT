# Contributing to TaxaPIR

TaxaPIR is an actively developing research prototype. Contributions should preserve the distinction between prototype behavior and production-ready privacy or Kraken2 compatibility.

## Set up a checkout

Clone the repository with its pinned HintlessPIR submodule:

```bash
git clone --recurse-submodules https://github.com/niemasd/TaxaPIR.git
cd TaxaPIR
```

For an existing checkout:

```bash
git submodule update --init --recursive
```

Set up Python:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run checks

Run the complete current test suite:

```bash
python -m pytest -q
```

Check the browser JavaScript syntax (Node.js 22 is used in CI):

```bash
node --check --input-type=module < web/app.js
node --check --input-type=module < web/pir_transport.js
```

The GitHub Actions workflow runs Python tests on Python 3.10, 3.11, and 3.12, and checks the browser JavaScript syntax. Native and WASM builds still require the Linux toolchain described in [the build guide](docs/BUILD_AND_RUN.md).

For a full browser integration check, follow [the multibucket walkthrough](examples/multibucket/README.md). The automated gateway test uses a mock worker; it does not test the cryptographic implementation or replace the real native/WASM end-to-end check.

## Making changes

- Keep the FASTA builder and browser minimizer implementations behaviorally aligned.
- Preserve the manifest/database format contract or document a format-version change.
- Keep the HintlessPIR submodule pinned; update it intentionally and review upstream API and license changes.
- Do not commit generated database artifacts, Bazel outputs, or generated WebAssembly files unless a specific release process calls for them.
- Do not describe the current prototype as bit-for-bit Kraken2-compatible or production-secure.
- Keep plaintext development endpoints clearly labeled and local-only.
- Add or update tests for behavior changes, and report which commands you ran in the pull request.

Use focused pull requests with a description of behavior changes, commands run, and any limitations that remain.
