#! /usr/bin/env python3
from builder.taxonomy import lca
def test_lca():
    p={1:1,2:1,10:2,11:10,12:10}
    assert lca([11,12],p)==10
    assert lca([11,11],p)==11
