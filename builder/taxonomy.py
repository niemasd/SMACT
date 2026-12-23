#! /usr/bin/env python3
from pathlib import Path
def load_nodes(path:Path):
    parents={}
    ranks={}
    with path.open() as f:
        for line in f:
            parts=[x.strip() for x in line.split("|")]
            if len(parts)>=3:
                tid=int(parts[0]); parents[tid]=int(parts[1]); ranks[tid]=parts[2]
    return parents,ranks

def lca(taxa, parents):
    xs=list(set(int(x) for x in taxa))
    if not xs: return 0
    def ancestors(t):
        out=[]
        seen=set()
        while t not in seen:
            seen.add(t); out.append(t)
            p=parents.get(t,t)
            if p==t: break
            t=p
        return out
    common=set(ancestors(xs[0]))
    for t in xs[1:]: common.intersection_update(ancestors(t))
    if not common: return 1
    # first ancestor in first lineage that is common = deepest shared ancestor
    return next(t for t in ancestors(xs[0]) if t in common)
