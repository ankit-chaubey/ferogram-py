"""Flat raw names must never point at the wrong class."""

import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import support  # noqa: E402

support.install()

from ferogram import raw  # noqa: E402


def test_unique_flat_name_is_the_namespaced_class():
    assert raw.functions.GetHistory is raw.functions.messages.GetHistory
    assert raw.types.InputPeerSelf is raw.types._base.InputPeerSelf


def test_ambiguous_function_name_is_refused():
    with pytest.raises(AttributeError, match=r"account, bots, channels.*raw\.functions\.<namespace>\.CheckUsername"):
        raw.functions.CheckUsername
    assert raw.functions.account.CheckUsername is not raw.functions.channels.CheckUsername
    assert "CheckUsername" not in raw.functions.__all__


def test_type_with_a_base_version_means_the_base_type():
    assert raw.types.Photo is raw.types._base.Photo
    assert raw.types.photos.Photo is not raw.types.Photo
