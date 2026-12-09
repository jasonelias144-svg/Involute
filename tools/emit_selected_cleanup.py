"""Emit the actual selected-inverse cleanup boundary for independent checks.

This extracts the production method's prefix before ordinary intermediate
cleanup. The retained F and W are treated as arbitrary independent data.
Written by ChatGPT for Involute.
"""
from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vqcc.build import Builder
from vqcc.gf_tower import TowerInverse


def emit(out):
    out.mkdir(parents=True, exist_ok=True)
    b = Builder()
    f, w, c = b.alloc(12), b.alloc(6), b.alloc(1)[0]
    a, other = b.alloc(12), b.alloc(12)
    inv = TowerInverse.__new__(TowerInverse)
    inv.b, inv.a, inv.out, inv.ac, inv.Wr = b, a, other, f, w
    calls = []
    inv.close = lambda keep_out=False: calls.append(keep_out)
    inv.close_selected(c)
    if calls != [True]:
        raise ValueError('expected one ordinary close(keep_out=True) call')
    text = '\n'.join(b.lines) + '\n'
    (out / 'selected_cleanup.kmx').write_text(text)
    metadata = {
        'backend': 'tower', 'modulus': 4179,
        'wires': {'c': c, 'A': a, 'B': other, 'Fcopy': f, 'W': w},
        'gate_counts': dict(Counter(line.split()[0] for line in b.lines)),
        'sha256': hashlib.sha256(text.encode()).hexdigest(),
        'num_qubits': b.num_qubits, 'num_bits': b.num_bits,
    }
    (out / 'interface.json').write_text(json.dumps(metadata, indent=2) + '\n')
    print(json.dumps(metadata))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    emit(parser.parse_args().out)
