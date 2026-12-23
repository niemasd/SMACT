#! /usr/bin/env python3
import argparse, json, re
from collections import defaultdict
from pathlib import Path
from .index import write_database,sha256_file
from .minimizers import minimizers
from .taxonomy import load_nodes,lca

def fasta_records(paths):
    for path in paths:
        name=None; chunks=[]
        with Path(path).open() as f:
            for line in f:
                line=line.strip()
                if not line: continue
                if line.startswith(">"):
                    if name is not None: yield name,"".join(chunks)
                    name=line[1:].split()[0]; chunks=[]
                else: chunks.append(line)
            if name is not None: yield name,"".join(chunks)

def parse_taxid(header):
    m=re.search(r"(?:^|\|)kraken:taxid\|(\d+)(?:\||$)",header)
    if not m: raise ValueError(f"FASTA header lacks kraken:taxid|TAXID: {header}")
    return int(m.group(1))

def main():
    p=argparse.ArgumentParser(description="Build deterministic PIR minimizer buckets from FASTA with kraken:taxid headers")
    p.add_argument("--fasta",action="append",required=True,help="FASTA path; repeatable")
    p.add_argument("--nodes",required=True); p.add_argument("--output",required=True)
    p.add_argument("--k",type=int,default=35); p.add_argument("--l",type=int,default=31)
    p.add_argument("--spaces",type=int,default=7); p.add_argument("--bucket-capacity",type=int,default=16)
    p.add_argument("--load-factor",type=float,default=.7); p.add_argument("--seed",type=lambda x:int(x,0),default=0x5049525441584F4E)
    args=p.parse_args()
    if args.l>31: raise SystemExit("prototype encodes l-mers in uint64; require l <= 31")
    parents,ranks=load_nodes(Path(args.nodes))
    taxa=defaultdict(set); seq_count=0
    for header,seq in fasta_records(args.fasta):
        taxid=parse_taxid(header)
        if taxid not in parents: raise SystemExit(f"TaxID {taxid} absent from nodes.dmp")
        for m in set(minimizers(seq,args.k,args.l,args.spaces)): taxa[m].add(taxid)
        seq_count+=1
    assignments={m:lca(ts,parents) for m,ts in taxa.items()}
    out=Path(args.output)
    meta=write_database(assignments,out,args.bucket_capacity,args.load_factor,args.seed)
    meta.update({"k":args.k,"l":args.l,"minimizer_spaces":args.spaces,"algorithm":"canonical-rolling-minimizer-baseline-v1",
                 "sequence_count":seq_count,"nodes_sha256":sha256_file(Path(args.nodes)),
                 "fasta_sha256":[sha256_file(Path(x)) for x in args.fasta],
                 "taxonomy_file":"nodes.dmp","taxonomy_ranks":{str(k):v for k,v in ranks.items()}})
    Path(args.nodes).replace(out/"nodes.dmp") if False else None
    (out/"manifest.json").write_text(json.dumps(meta,indent=2)+"\n")
    import shutil
    shutil.copyfile(args.nodes,out/"nodes.dmp")
    print(json.dumps(meta,indent=2))
if __name__=="__main__": main()
