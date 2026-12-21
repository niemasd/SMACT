# Kraken2 compatibility and exactness

This project targets Kraken2-inspired nucleotide classification, not yet exact Kraken2 output parity.

## Upstream facts

Kraken2 stores minimizers of k-mers; it uses spaced seeds and a compact probabilistic hash table. Its manual documents default nucleotide `k=35`, `l=31`, and `minimizer-spaces=7`. The spaced-seed pattern is `1` repeated `(l - 2s)` followed by `01` repeated `s`. Kraken2 also uses a minimizer scanner and hash/toggle behavior that must be ported exactly.

Sources:
- https://github.com/DerrickWood/kraken2/wiki/Manual
- https://github.com/DerrickWood/kraken2/blob/master/src/mmscanner.cc
- https://github.com/DerrickWood/kraken2/blob/master/src/classify.cc

## Current prototype deviations

1. `builder/minimizers.py` selects the lexicographically/numerically smallest canonical l-mer inside each k-mer. This is a clear baseline, not the upstream scanner.
2. It does not implement Kraken2's exact hash ordering, spaced-seed orientation/toggle mask, minimizer grouping semantics, or low-complexity filtering.
3. The builder expects FASTA headers containing `kraken:taxid|<taxid>`. Raw NCBI FASTA headers need an accession-to-taxid mapping stage.
4. The browser scoring function is a simple ancestor-vote baseline, not a bit-exact reproduction of Kraken2's classification algorithm.
5. Kraken2's default database is built with a probabilistic compact hash table. This project intentionally uses exact full minimizer keys and LCA values, so differences are expected even after the scanner/scoring are made compatible.

## Parameters

Database-construction parameters (k, l, minimizer spaces, seed/scanner semantics, low-complexity filtering, protein/nucleotide mode) are part of the database identity and require rebuilding the index.

Read-time parameters (confidence threshold, minimum hit groups, quality filtering, quick mode, paired-end behavior, report formatting) belong in the classifier and should not require rebuilding the index where the upstream semantics allow it.

The first prototype only implements nucleotide mode and exposes k/l/spaces. Additional Kraken2 flags should be added one at a time with tests against the upstream executable.
