"""For which n does Tr(1/x) on GF(2^n) have a nonzero affine derivative? (Claude)

Our own computation, made before Gemini's answer to Question 3 of brief
2026-11-25-2, so that their exceptions can be compared with ours. By field
scaling, Tr(b/x) for any b != 0 behaves as Tr(1/x).

    python3 tools/inverse_trace_derivatives.py
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfield import Field  # noqa: E402

MODULI = {2: 0x7, 3: 0xB, 4: 0x13, 5: 0x25, 6: 0x43, 7: 0x83, 8: 0x11D,
          9: 0x211, 10: 0x409, 11: 0x805, 12: 0x1053}
out = {}
for n, m in MODULI.items():
    K = Field(n, m)
    f = np.array([K.trace(K.inv(x)) if x else 0 for x in range(K.q)], dtype=np.int64)
    xs = np.arange(K.q)
    par = np.array([bin(i).count("1") & 1 for i in range(K.q)])
    affine, constant = [], []
    for a in range(1, K.q):
        g = f[xs ^ a] ^ f
        c = sum(int(g[1 << i] ^ g[0]) << i for i in range(n))
        if (par[xs & c] ^ g[0] == g).all():
            affine.append(a)
            if c == 0:
                constant.append(a)
    out[str(n)] = {"modulus": hex(m), "affine_derivatives": len(affine), "constant_derivatives": len(constant)}
print(json.dumps(out, indent=1))
