"""Build a self-contained, pinned private CPU notebook from the checked-out source."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILES = ("vqcc/__init__.py", "vqcc/build.py", "vqcc/bitsim.py", "vqcc/kmx.py",
         "vqcc/invsqrt_v1.py", "tools/workshop/circuits.py", "tools/workshop/search.py")
COMPETITION = "google-verifiable-quantum-circuit-compilation"
MODEL = "qwen-lm/qwen2.5-coder/transformers/0.5b-instruct/1"


def package(destination, owner, arm):
    destination.mkdir(parents=True, exist_ok=True)
    field = arm=="field"
    files = (("vqcc/__init__.py","vqcc/build.py","vqcc/bitsim.py","vqcc/kmx.py","vqcc/dqi_model.py",
              "vqcc/gf_bilinear.py","vqcc/gf_circuits.py","tools/flip_tensor.py","tools/workshop/field.py")
             if field else FILES)
    sources = {f:(ROOT/f).read_text() for f in files}
    code = ("from pathlib import Path\nimport sys, hashlib, json\n"
            "root=Path('/kaggle/temp/involute-workshop'); root.mkdir(parents=True,exist_ok=True)\n"
            f"sources={sources!r}\n"
            "for name, source in sources.items():\n"
            "    p=root/name; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(source)\n"
            "sys.path.insert(0,str(root))\n"
            "from tools.workshop.search import run\n"
            f"run({arm!r},Path('/kaggle/working/workshop'),9000,100000,2711,True)\n")
    if field:
        code = code[:code.index("from tools.workshop.search import run")] + "from tools.workshop.field import run\nrun(Path('/kaggle/working/workshop'))\n"
    nb = dict(nbformat=4, nbformat_minor=4, metadata={"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"}},
              cells=[dict(cell_type="code", execution_count=None, metadata={}, outputs=[], source=code.splitlines(True))])
    (destination/"experiment.ipynb").write_text(json.dumps(nb)+"\n")
    metadata = dict(id=f"{owner}/involute-circuit-world-{arm}", title=f"Involute Circuit World {arm.title()}",
                    code_file="experiment.ipynb", language="python", kernel_type="notebook", is_private=True,
                    enable_gpu=False, enable_internet=False, dataset_sources=[], competition_sources=[] if field else [COMPETITION],
                    kernel_sources=[], model_sources=[MODEL] if arm=="council" else [])
    (destination/"kernel-metadata.json").write_text(json.dumps(metadata,indent=2)+"\n")
    return hashlib.sha256((destination/"experiment.ipynb").read_bytes()).hexdigest()


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("destination",type=Path)
    p.add_argument("owner")
    p.add_argument("arm", choices=["control","inheritance","council","field"])
    a=p.parse_args()
    print(package(a.destination,a.owner,a.arm))
