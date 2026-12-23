#! /usr/bin/env python3
import pytest
from builder.minimizers import minimizers,spaced_mask,canonical_code
def test_reverse_complement_canonical():
    assert canonical_code("ACG")==canonical_code("CGT")
def test_mask_default_pattern():
    p="1"*(31-14)+"01"*7
    expected=0
    for c in p: expected=(expected<<2)|(3 if c=="1" else 0)
    assert spaced_mask(31,7)==expected
def test_short_sequence():
    assert minimizers("ACGT",k=5,l=3,spaces=0)==[]
def test_invalid_spaces():
    with pytest.raises(ValueError): spaced_mask(8,3)
