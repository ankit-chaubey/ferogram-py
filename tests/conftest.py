import pathlib
import subprocess
import sys

import support

root = pathlib.Path(__file__).resolve().parents[1]
generated = root / "python/ferogram/raw/generated"
if not generated.exists():
    subprocess.run(
        [sys.executable, str(root / "tools/codegen.py"), str(root / "schema/api.tl"), str(generated)],
        check=True,
    )

support.install()
