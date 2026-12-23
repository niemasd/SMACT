#! /usr/bin/env python3

import json

import pytest

from builder.build import main, parse_taxid


def test_parse_taxid():
    assert parse_taxid("ref|kraken:taxid|123|description") == 123
    with pytest.raises(ValueError, match="kraken:taxid"):
        parse_taxid("reference_without_taxid")


def test_builder_cli_writes_reproducible_outputs(tmp_path, monkeypatch):
    fasta = tmp_path / "reference.fasta"
    fasta.write_text(">ref|kraken:taxid|3\nACGTACGTACGT\n", encoding="utf-8")
    nodes = tmp_path / "nodes.dmp"
    nodes.write_text(
        "1\t| 1\t| no rank\t|\n"
        "2\t| 1\t| genus\t|\n"
        "3\t| 2\t| species\t|\n",
        encoding="utf-8",
    )
    output = tmp_path / "database"
    monkeypatch.setattr(
        "sys.argv",
        [
            "builder.build",
            "--fasta", str(fasta),
            "--nodes", str(nodes),
            "--output", str(output),
            "--k", "3",
            "--l", "3",
            "--spaces", "0",
            "--bucket-capacity", "2",
            "--load-factor", "0.5",
        ],
    )

    main()

    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["sequence_count"] == 1
    assert manifest["record_count"] > 0
    assert (output / "buckets.bin").is_file()
    assert (output / "nodes.dmp").read_text(encoding="utf-8") == nodes.read_text(encoding="utf-8")


def test_builder_rejects_taxid_missing_from_nodes(tmp_path, monkeypatch):
    fasta = tmp_path / "reference.fasta"
    fasta.write_text(">ref|kraken:taxid|999\nACGTACGT\n", encoding="utf-8")
    nodes = tmp_path / "nodes.dmp"
    nodes.write_text("1\t| 1\t| no rank\t|\n", encoding="utf-8")
    monkeypatch.setattr(
        "sys.argv",
        ["builder.build", "--fasta", str(fasta), "--nodes", str(nodes), "--output", str(tmp_path / "out")],
    )
    with pytest.raises(SystemExit, match="TaxID 999 absent"):
        main()
