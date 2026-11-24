"""Involute stage 6: copy the portfolio's dfthcsos table out for analysis (written by Claude).
Read only; nothing is submitted.

The public dataset "VQCC Own-Circuit Portfolio" (Apache 2.0) holds several
`submission.npz` files under its dfthcsos generator. This writes, for each,
its `angle_words` array as .npy, named by the SHA-256 of the words' bytes,
and a summary (shapes and hashes only, no paths). The table is analysed
outside Kaggle with our own code; it is not kept in the repository.
"""
import glob, hashlib, json, pathlib

import numpy as np

OUT = pathlib.Path("/kaggle/working")
rows = []
for p in sorted(glob.glob("/kaggle/input/**/dfthcsos_generator/**/submission.npz", recursive=True)):
    with np.load(p, allow_pickle=False) as z:
        keys = sorted(z.files)
        w = np.array(z["angle_words"]) if "angle_words" in z.files else None
    if w is None:
        rows.append({"keys": keys})
        continue
    sha = hashlib.sha256(w.astype(np.uint8).tobytes()).hexdigest()
    np.save(OUT / f"angle_words_{sha[:16]}.npy", w.astype(np.uint8))
    rows.append({"keys": keys, "shape": list(w.shape), "sha256": sha, "max": int(w.max()),
                 "depth": p.count("/")})
(OUT / "stage6_table.json").write_text(json.dumps(rows, indent=1))
