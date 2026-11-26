"""Involute loader 4 (Codex). Private CPU experiment; writes aggregate metrics.

Run on Kaggle with the retained portfolio rebuild 2 output and competition input:
python -m tools.kaggle.loader4 SUBMISSION_ZIP COMPETITION_ROOT REPORT_JSON
"""
import argparse
import hashlib
import json
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np

from vqcc import loader_transition
from vqcc.bitsim import State, pack
from vqcc.kmx import parse_lines, registers_of_lines

REBUILD = "582d0acb193fe48fc21021769acd894c2cf37c5f6f3b0fb6af70171041dd5667"
TABLE = "7b1ab43175c6ebe3342a539a0d5bedd8affbbde324afa0854cbf5c1bdcca03dc"
SALTS = ("", "involute-gate-2026-11-23-second-salt")


def check_transition(text, num_qubits, before, after):
    """Check the serialized interface and gates at every row, both directions."""
    lines = text.splitlines()
    regs = registers_of_lines(lines)
    selection = regs["selection"]
    words = [regs[f"word_{i}"] for i in range(before.shape[1])]
    io = selection + [wire for word in words for wire in word]
    if (set(regs) != {"selection", *(f"word_{i}" for i in range(len(words)))}
            or len(set(io)) != len(io) or not all(len(word) == 8 for word in words)
            or len(before) > 1 << len(selection) or min(io) < 0 or max(io) >= num_qubits):
        raise ValueError("invalid loader interface")
    scratch = sorted(set(range(num_qubits)).difference(io))
    addresses = np.arange(len(before), dtype=np.uint64)
    addr_planes = pack(addresses, len(selection))[0]
    ops = parse_lines(lines)
    for start, end in ((before, after), (after, before)):
        for outcomes in ("zero", "one", "random"):
            st = State(ops, num_qubits, addresses, width=0, outcomes=outcomes, seed=14)
            st.q[selection] = addr_planes
            for i, wires in enumerate(words):
                st.q[wires] = pack(start[:, i], 8)[0]
            st.run()
            if not np.array_equal(st.q[selection], addr_planes):
                raise ValueError("address changed")
            for i, wires in enumerate(words):
                if not np.array_equal(st.q[wires], pack(end[:, i], 8)[0]):
                    raise ValueError(f"wrong output in word {i} ({outcomes})")
            if st.q[scratch].any() or st.bad_reset.any() or st.phase_units().any():
                raise ValueError(f"workspace or phase changed ({outcomes})")


def measure(before, after):
    control, candidate, witnesses = loader_transition.select_plans(before, after)
    metrics = {}
    for label, plan, sources in (("control", control, {}), ("candidate", candidate, witnesses)):
        circuit = loader_transition.emit(plan, before.shape[1], sources)
        count = sum(line.startswith("CCX ") for line in circuit.lines)
        if count != plan.toffoli - len(sources) or circuit.num_qubits > 128:
            raise ValueError("emitted resources disagree with the plan")
        check_transition(circuit.to_kmx(), circuit.num_qubits, before, after)
        metrics[label] = {"toffolis": count, "qubits": circuit.num_qubits,
                          "kmx_sha256": circuit.kmx_sha256(), "rows_each_direction": len(before),
                          "measurement_outcomes": ["zero", "one", "random"],
                          "reused_address_masks": sorted(sources)}
    return circuit, metrics


def run(archive, root, report_file, measure_loader=measure):
    with archive.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if digest != REBUILD:
        raise ValueError("expected the retained portfolio rebuild 2 archive")

    sys.path[:0] = [str(root / "kickmix"), str(root / "verifiers")]
    import kickmix as km
    from dfthcsos import verify as vf
    from dfthcsos.scoreinfra.reference import FACTORIZATION_KEYS

    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(archive) as z:
        paths = []
        for name in [f"angle_k_{i}.kmb" for i in range(15)] + ["submission.npz"]:
            [member] = [m for m in z.namelist() if m.split("/")[-2:] == ["dfthcsos", name]]
            path = Path(tmp) / name
            path.write_bytes(z.read(member))
            paths.append(path)
        with np.load(paths[-1], allow_pickle=False) as data:
            raw = data["angle_words"]
            if raw.shape != (1220, 75) or raw.dtype.kind not in "iu" or raw.min() < 0 or raw.max() > 255:
                raise ValueError("expected 1,220 rows of 75 unsigned 8-bit words")
            words = raw.astype(np.uint8)
            if hashlib.sha256(words.tobytes()).hexdigest() != TABLE:
                raise ValueError("wrong angle table")
            factors = {key: data[key] for key in FACTORIZATION_KEYS}
            tree = data["tree_edges"]
        circuit, metrics = measure_loader(words[:, 15:20], words[:, 20:25])
        report = {"archive_sha256": digest, "table_sha256": TABLE, "loader": 4,
                  "reference_manifest_toffolis": 263, **metrics, "official_chain": []}
        report_file.write_text(json.dumps(report, indent=2) + "\n")
        alternate = Path(tmp) / "angle_k_4.kmx"
        circuit.write_kmx(alternate)
        family = [km.Circuit.from_file(str(p), format="kmb") for p in paths[:-1]]
        ref_text = Path(tmp) / "reference.kmx"
        family[4].to_file(str(ref_text), format="kmx")
        check_transition(ref_text.read_text(), family[4].num_qubits, words[:, 15:20], words[:, 20:25])
        report["portfolio_rows_each_direction"] = len(words)
        report_file.write_text(json.dumps(report, indent=2) + "\n")
        for label in ("portfolio", "candidate"):
            if label == "candidate":
                family[4] = km.Circuit.from_file(str(alternate), format="kmx")
            for salt in SALTS:
                result = vf.verify(family, factors, tree, salt=salt, shots_per_address=vf.SHOTS_PER_ADDRESS)
                row = {key: result.get(key) for key in ("status", "score", "num_qubits", "toffoli_count")}
                report["official_chain"].append({"family": label, "salt": salt, **row})
                report_file.write_text(json.dumps(report, indent=2) + "\n")
                if row["status"] != "PASS" or not float(row["score"]) > 0:
                    raise ValueError(f"{label} family failed the official verifier")


def main(measure_loader=measure):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("root", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    run(args.archive, args.root, args.report, measure_loader)


if __name__ == "__main__":
    main()
