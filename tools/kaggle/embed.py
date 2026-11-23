"""Fill a Kaggle script's @@MODULE_SRC@@ and @@MODULE_SHA256@@ markers with a
module's source and its SHA-256, so the run uses exactly the module in the
repository (written by Claude).

    python3 tools/kaggle/embed.py tools/kaggle/dfthcsos_onebody.py vqcc/dfthcsos_words.py > run.py
"""
import hashlib
import sys

script, module = (open(p, encoding="utf-8").read() for p in sys.argv[1:3])
if "'''" in module or module.endswith("\\"):
    sys.exit("the module cannot be embedded in a raw triple-quoted string")
sha = hashlib.sha256(module.encode()).hexdigest()
sys.stdout.write(script.replace("@@MODULE_SHA256@@", sha).replace("@@MODULE_SRC@@", module))
