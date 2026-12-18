"""Sphinx config for the ferogram-py docs.

The Rust extension is mocked and the TL layer is generated on the fly, so the
docs build on Read the Docs without a Rust toolchain.
"""

import pathlib
import subprocess
import sys
import tomllib

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

generated = ROOT / "python/ferogram/raw/generated"
if not generated.exists():
    subprocess.run(
        [sys.executable, str(ROOT / "tools/codegen.py"), str(ROOT / "schema/api.tl"), str(generated)],
        check=True,
    )

project = "ferogram"
author = "Ankit Chaubey"
copyright = "Ankit Chaubey"
release = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
version = release

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
]

autodoc_mock_imports = ["ferogram._ferogram"]
autodoc_member_order = "bysource"
autodoc_default_options = {"members": True}
default_role = "py:obj"

exclude_patterns = ["_build"]
html_theme = "furo"
html_title = "ferogram"
