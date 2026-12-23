#! /usr/bin/env python3
"""Deterministic fixed-bucket index format and builder."""
from __future__ import annotations
import hashlib, json, math, struct
from collections import defaultdict
from pathlib import Path
from typing import Iterable

SLOT = struct.Struct("<QII")
FORMAT_VERSION = 1

def bucket_index(minimizer: int, seed: int, bucket_count: int) -> int:
    """Replaceable, deterministic bucket-address function (SplitMix64 finalizer)."""
    if bucket_count <= 0: raise ValueError("bucket_count must be positive")
    x = (minimizer ^ seed) & 0xffffffffffffffff
    x ^= x >> 30; x = (x * 0xbf58476d1ce4e5b9) & 0xffffffffffffffff
    x ^= x >> 27; x = (x * 0x94d049bb133111eb) & 0xffffffffffffffff
    x ^= x >> 31
    return x % bucket_count

def encode_bucket(entries: list[tuple[int,int]], capacity: int) -> bytes:
    if len(entries) > capacity: raise ValueError("bucket overflow")
    out = bytearray()
    for key, taxid in entries:
        if not (0 <= key < 2**64 and 0 <= taxid < 2**32): raise ValueError("record out of range")
        out += SLOT.pack(key, taxid, 1)
    out += SLOT.pack(0,0,0) * (capacity-len(entries))
    return bytes(out)

def decode_bucket(data: bytes) -> list[tuple[int,int]]:
    if len(data) % SLOT.size: raise ValueError("invalid bucket length")
    result=[]
    for off in range(0,len(data),SLOT.size):
        key,taxid,flags=SLOT.unpack_from(data,off)
        if flags & 1: result.append((key,taxid))
    return result

def sha256_file(path: Path) -> str:
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def write_database(entries: dict[int,int], output: Path, capacity=16, load_factor=.7, seed=0x5049525441584F4E):
    if not 0 < load_factor < 1: raise ValueError("load-factor must be in (0,1)")
    if capacity < 1: raise ValueError("bucket capacity must be positive")
    # Keep expected occupancy below requested load factor; increase bucket count
    # until every bucket fits. The seed is fixed and manifest-recorded.
    n=max(1, math.ceil(len(entries)/(capacity*load_factor)))
    while True:
        buckets=[[] for _ in range(n)]
        for key,taxid in sorted(entries.items()):
            buckets[bucket_index(key,seed,n)].append((key,taxid))
        if max((len(b) for b in buckets),default=0) <= capacity: break
        n=max(n+1, math.ceil(n*1.25))
    # HintlessPIR stores records in a rows x cols matrix. Pad the final
    # row with empty fixed-size buckets; bucket_count remains the addressable
    # number of real buckets and db_rows*db_cols is the PIR record count.
    rows=max(1, math.ceil(math.sqrt(n)))
    cols=math.ceil(n/rows)
    # HintlessPIR requires an even number of database columns.
    if cols % 2:
        cols += 1
    output.mkdir(parents=True,exist_ok=True)
    db=output/"buckets.bin"
    with db.open("wb") as f:
        for b in buckets: f.write(encode_bucket(b,capacity))
        for _ in range(rows*cols-n): f.write(encode_bucket([],capacity))
    return {"format_version":FORMAT_VERSION,"record_count":len(entries),"bucket_count":n,
            "bucket_capacity":capacity,"db_rows":rows,"db_cols":cols,"pir_record_count":rows*cols,"slot_bytes":SLOT.size,"record_bytes":capacity*SLOT.size,
            "seed":hex(seed),"database_file":"buckets.bin","database_sha256":sha256_file(db)}

def lookup_local(database: Path, manifest: dict, minimizer: int):
    i=bucket_index(minimizer,int(manifest["seed"],0) if isinstance(manifest["seed"],str) else manifest["seed"],manifest["bucket_count"])
    size=manifest["record_bytes"]
    with database.open("rb") as f:
        f.seek(i*size); raw=f.read(size)
    for key,taxid in decode_bucket(raw):
        if key==minimizer: return taxid
    return 0
