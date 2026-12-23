#! /usr/bin/env python3
from pathlib import Path
from builder.index import bucket_index,encode_bucket,decode_bucket,write_database,lookup_local
def test_bucket_roundtrip():
    b=encode_bucket([(123,45),(456,78)],4)
    assert decode_bucket(b)==[(123,45),(456,78)]
def test_hash_deterministic():
    assert bucket_index(123,456,100)==bucket_index(123,456,100)
def test_build_lookup(tmp_path):
    meta=write_database({123:11,456:12},tmp_path,capacity=4)
    assert meta["db_cols"] % 2 == 0
    assert meta["pir_record_count"] == meta["db_rows"] * meta["db_cols"]
    assert (
        (tmp_path/"buckets.bin").stat().st_size
        == meta["pir_record_count"] * meta["record_bytes"]
    )
    assert lookup_local(tmp_path/"buckets.bin",meta,123)==11
    assert lookup_local(tmp_path/"buckets.bin",meta,999)==0
