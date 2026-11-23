"""Fill a Kaggle script's markers with modules from this repository and their
SHA-256, so the run uses exactly the modules in the repository (written by
Claude).

    python3 tools/kaggle/embed.py SCRIPT MODULE [MODULE ...] > run.py

Run it from the repository's root, with the modules' paths relative to it,
as the markers name them.

With one module, the markers are @@MODULE_SRC@@ and @@MODULE_SHA256@@.
With any number, @@SRC:<path>@@ and @@SHA256:<path>@@, where <path> is the
module's path as given on the command line (e.g. vqcc/dfthcsos_words.py).
"""
import hashlib
import sys


def main(argv: list[str]) -> str:
    script = open(argv[0], encoding="utf-8").read()
    for i, path in enumerate(argv[1:]):
        module = open(path, encoding="utf-8").read()
        if "'''" in module or module.endswith("\\"):
            sys.exit(f"{path} cannot be embedded in a raw triple-quoted string")
        sha = hashlib.sha256(module.encode()).hexdigest()
        if i == 0:
            script = script.replace("@@MODULE_SHA256@@", sha).replace("@@MODULE_SRC@@", module)
        script = script.replace(f"@@SHA256:{path}@@", sha).replace(f"@@SRC:{path}@@", module)
    left = [m for m in ("@@MODULE_SRC@@", "@@MODULE_SHA256@@", "@@SRC:", "@@SHA256:") if m in script]
    if left:
        sys.exit(f"markers left unfilled: {left}")
    return script


if __name__ == "__main__":
    sys.stdout.write(main(sys.argv[1:]))
