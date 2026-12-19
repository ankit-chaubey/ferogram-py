"""Every example must compile and only use API that exists."""

import ast
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import support  # noqa: E402

support.install()

import ferogram  # noqa: E402
from ferogram import Client, filters, raw  # noqa: E402

EXAMPLES = pathlib.Path(__file__).resolve().parents[2] / "examples"
FILES = sorted(EXAMPLES.glob("*.py"))
APP = Client("t", api_id=1, api_hash="a")


def _parse(path):
    return ast.parse(path.read_text(encoding="utf8"), str(path))


def _chain(node):
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return list(reversed(parts))
    return None


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_example_uses_existing_api(path):
    tree = _parse(path)
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "ferogram":
            for alias in node.names:
                assert hasattr(ferogram, alias.name), f"ferogram has no {alias.name}"
        if not isinstance(node, ast.Attribute):
            continue
        chain = _chain(node)
        if not chain or len(chain) < 2:
            continue
        if chain[0] == "filters":
            assert hasattr(filters, chain[1]), f"filters.{chain[1]}"
        elif chain[0] == "app":
            assert hasattr(APP, chain[1]), f"app.{chain[1]}"
            if chain[1] == "raw" and len(chain) >= 4:
                ns = getattr(raw.functions, chain[2], None)
                assert ns is not None and hasattr(ns, chain[3]), ".".join(chain)


def test_examples_readme_lists_every_example():
    readme = (EXAMPLES / "README.md").read_text(encoding="utf8")
    for path in FILES:
        assert f"`{path.name}`" in readme, f"{path.name} is missing from examples/README.md"
