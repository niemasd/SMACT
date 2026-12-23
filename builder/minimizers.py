#! /usr/bin/env python3
"""Transparent canonical rolling-minimizer baseline.

This is deliberately NOT represented as a bit-exact port of Kraken2's
MinimizerScanner. See docs/COMPATIBILITY.md before using real reference DBs.
"""
DNA={"A":0,"C":1,"G":2,"T":3}
MASK64=(1<<64)-1
def revcomp_code(code:int, length:int)->int:
    out=0
    for _ in range(length):
        out=(out<<2) | (3-(code&3)); code >>= 2
    return out

def canonical_code(seq:str)->int:
    code=0
    for c in seq:
        if c not in DNA: raise ValueError("ambiguous base")
        code=(code<<2)|DNA[c]
    rc=revcomp_code(code,len(seq))
    return min(code,rc)

def spaced_mask(length:int, spaces:int)->int:
    if spaces < 0 or spaces > length//4: raise ValueError("spaces must be <= floor(l/4)")
    pattern=("1"*(length-2*spaces))+("01"*spaces)
    mask=0
    for c in pattern: mask=(mask<<2)|(3 if c=="1" else 0)
    return mask

def minimizers(sequence:str,k:int=35,l:int=31,spaces:int=7):
    if not (1 <= l <= k): raise ValueError("require 1 <= l <= k")
    if spaces > l//4: raise ValueError("too many minimizer spaces")
    seq=sequence.upper()
    # A window is reset by ambiguity; for each k-mer, choose smallest
    # canonical l-mer code among its l-mer windows after applying mask.
    mask=spaced_mask(l,spaces)
    out=[]
    for start in range(max(0,len(seq)-k+1)):
        kmer=seq[start:start+k]
        if any(c not in DNA for c in kmer): continue
        vals=[]
        for j in range(k-l+1):
            code=canonical_code(kmer[j:j+l])
            vals.append(code & mask)
        out.append(min(vals))
    # Kraken-like consecutive duplicate suppression; preserve order.
    dedup=[]
    for x in out:
        if not dedup or dedup[-1]!=x: dedup.append(x)
    return dedup
