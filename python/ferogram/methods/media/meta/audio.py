# Copyright (c) Ankit Chaubey <ankitchaubey.dev@gmail.com>
# SPDX-License-Identifier: MIT OR Apache-2.0
#
# ferogram is a high-performance Telegram MTProto framework written in Rust.
# ferogram-py is a Python MTProto library powered by ferogram, delivering
# native Rust performance through a clean and Pythonic API for building
# Telegram clients, bots, and applications.
#
# Rust: https://github.com/ankit-chaubey/ferogram
# Python: https://github.com/ankit-chaubey/ferogram-py
#
# If you use or modify this code, keep this notice at the top of the file
# and include the LICENSE-MIT or LICENSE-APACHE file from this repository.

try:
    import mutagen
except ImportError:
    mutagen = None


def read_tags(path):
    """Read duration, title and artist from an audio file.

    Returns a dict with any of `duration` (seconds), `title` and `performer`.
    Returns an empty dict if the optional `mutagen` package isn't installed or
    the file can't be read.
    """
    if mutagen is None:
        return {}
    try:
        f = mutagen.File(path, easy=True)
    except Exception:
        return {}
    if f is None:
        return {}
    out = {}
    length = getattr(f.info, "length", 0)
    if length:
        out["duration"] = int(round(length))
    tags = f.tags or {}
    for src, dst in (("title", "title"), ("artist", "performer")):
        vals = tags.get(src)
        if vals:
            out[dst] = str(vals[0])
    return out


def audio_attr(path, title=None, performer=None, duration=None):
    """Build the audio attribute used by `send_audio()`.

    `title`, `performer` and `duration` that you pass win, and missing ones are
    filled from the file's tags via `read_tags()`. Returns None when none of the
    three is known.
    """
    found = read_tags(path)
    vals = {
        "title": title if title is not None else found.get("title"),
        "performer": performer if performer is not None else found.get("performer"),
        "duration": duration if duration is not None else found.get("duration"),
    }
    if all(v is None for v in vals.values()):
        return None
    attr = {"_": "documentAttributeAudio", "duration": int(vals["duration"] or 0)}
    for key in ("title", "performer"):
        if vals[key] is not None:
            attr[key] = vals[key]
    return attr
