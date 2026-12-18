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
    "sphinx.ext.intersphinx",
    "sphinx_copybutton",
    "sphinx_design",
]

intersphinx_mapping = {"python": ("https://docs.python.org/3", None)}

autodoc_mock_imports = ["ferogram._ferogram"]
autodoc_member_order = "bysource"
autodoc_default_options = {"members": True}
autodoc_typehints = "description"
autodoc_typehints_format = "short"
maximum_signature_line_length = 70
python_use_unqualified_type_names = True
napoleon_use_rtype = False
default_role = "py:obj"

exclude_patterns = ["_build"]


def _strip_internal_params(app, what, name, obj, options, signature, return_annotation):
    """Hide the raw and _client fields of dataclasses, which users never pass."""
    import dataclasses
    import inspect

    from sphinx.util.inspect import stringify_signature

    if what != "class" or not dataclasses.is_dataclass(obj):
        return None
    try:
        sig = inspect.signature(obj)
    except (TypeError, ValueError):
        return None
    params = [p for p in sig.parameters.values() if p.name not in ("raw", "_client")]
    cleaned = sig.replace(parameters=params)
    return stringify_signature(cleaned, show_annotation=False), None


def _drop_internal_fields(app, doctree, docname):
    """Remove raw and _client from the parameter lists of dataclasses."""
    from docutils import nodes

    for item in list(doctree.findall(nodes.list_item)):
        if item.astext().startswith(("raw (", "_client (")):
            item.parent.remove(item)


def setup(app):
    app.connect("autodoc-process-signature", _strip_internal_params)
    app.connect("doctree-resolved", _drop_internal_fields)


html_theme = "furo"
html_title = "ferogram"
html_static_path = ["_static"]
html_css_files = ["custom.css"]
pygments_style = "friendly"
pygments_dark_style = "monokai"
copybutton_prompt_text = r">>> |\\.\\.\\. |\\$ "
copybutton_prompt_is_regexp = True

_brand = "#2a7de1"
html_theme_options = {
    "light_css_variables": {
        "color-brand-primary": _brand,
        "color-brand-content": _brand,
        "font-stack": "Inter, system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif",
        "font-stack--monospace": "'JetBrains Mono', 'Fira Code', ui-monospace, Menlo, monospace",
    },
    "dark_css_variables": {
        "color-brand-primary": "#6cb2ff",
        "color-brand-content": "#6cb2ff",
    },
    "source_repository": "https://github.com/ankit-chaubey/ferogram-py/",
    "source_branch": "main",
    "source_directory": "docs/",
    "navigation_with_keys": True,
    "footer_icons": [
        {
            "name": "GitHub",
            "url": "https://github.com/ankit-chaubey/ferogram-py",
            "html": "GitHub",
            "class": "",
        },
    ],
}
