"""Sphinx config for the ferogram-py docs.

The Rust extension is mocked and the TL layer is generated on the fly, so the
docs build on Read the Docs without a Rust toolchain.
"""

import datetime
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
copyright = f"{datetime.date.today().year} Ankit Chaubey"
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
            "html": """
                <svg stroke="currentColor" fill="currentColor" stroke-width="0" viewBox="0 0 16 16">
                    <path fill-rule="evenodd" d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0 0 16 8c0-4.42-3.58-8-8-8z"></path>
                </svg>
            """,
            "class": "",
        },
    ],
}
