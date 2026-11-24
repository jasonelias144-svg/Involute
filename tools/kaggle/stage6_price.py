"""Involute stage 6: price one loader at 8- and 7-bit words (written by Claude).
Read only; nothing is submitted.

CPU only. It takes the portfolio's `dfthcsos` table (the public dataset
"VQCC Own-Circuit Portfolio", Apache 2.0, attached as input) and, for each of
its 15 loaders (five words each), prices our own generic compile
(vqcc/loader_anf.py, embedded below and checked by its SHA-256):

1. at the table's 8-bit words, as published;
2. at 7-bit words, each word rounded to the nearest of 128 (a cost
   measurement only: no such table has been judged by the verifier);
3. on random words of the same shape, as a baseline (seeded).

Every compile is checked by simulating its gates on all 1,220 addresses. It
also records the public manifest's Toffolis per loader, each loader's
distinct words per column, and the median number of algebraic-normal-form
terms per output bit. The public loader plans are not read here.
Results: /kaggle/working/stage6_price.json (metrics only).
"""
import glob, hashlib, json, pathlib, sys, time, types

import numpy as np

OUT = pathlib.Path("/kaggle/working")
T0 = time.time()
LOG = {"loaders": [], "random": [], "notes": []}

MODULE_SHA256 = "@@MODULE_SHA256@@"
MODULE_SRC = r'''@@MODULE_SRC@@'''
assert hashlib.sha256(MODULE_SRC.encode()).hexdigest() == MODULE_SHA256, "embedded module changed"
L = types.ModuleType("loader_anf")
sys.modules["loader_anf"] = L        # dataclasses look their module up by name
exec(compile(MODULE_SRC, "vqcc/loader_anf.py", "exec"), L.__dict__)
LOG["module_sha256"] = MODULE_SHA256


def save():
    LOG["seconds"] = round(time.time() - T0, 1)
    (OUT / "stage6_price.json").write_text(json.dumps(LOG, indent=1))


subs = sorted(glob.glob("/kaggle/input/**/dfthcsos_generator/**/submission.npz", recursive=True))
mans = sorted(glob.glob("/kaggle/input/**/dfthcsos_generator/**/manifest.json", recursive=True))
LOG["found"] = {"submissions": len(subs), "manifests": len(mans)}
with np.load(subs[0], allow_pickle=False) as z:
    words = np.array(z["angle_words"]).astype(np.int64)
    LOG["table_sha256"] = hashlib.sha256(z["angle_words"].astype(np.uint8).tobytes()).hexdigest()
man = json.loads(pathlib.Path(mans[0]).read_text())
public = {int(e["k"]): int(e["toffoli_per_call"]) for e in man["loaders"]}
LOG["table"] = {"shape": list(words.shape), "min": int(words.min()), "max": int(words.max())}
assert words.shape == (1220, 75)
save()

for k in range(15):
    block = words[:, 5 * k:5 * k + 5]
    row = {"k": k, "public_toffoli": public.get(k),
           "distinct_per_column": [int(len(np.unique(block[:, c]))) for c in range(5)]}
    for bits, w in ((8, block), (7, ((block + 1) >> 1) & 127)):
        r = L.price(w, bits)
        row[f"b{bits}"] = r
    LOG["loaders"].append(row)
    save()

rng = np.random.default_rng(20261124)
for trial in range(3):
    for bits in (8, 7):
        w = rng.integers(0, 1 << bits, size=(1220, 5))
        LOG["random"].append({"trial": trial, "bits": bits, **L.price(w, bits)})
        save()

LOG["done"] = True
save()
