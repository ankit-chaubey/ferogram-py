from __future__ import annotations

import support

support.install()

from ferogram import filters  # noqa: E402
from ferogram.types import Chat, ChatType, Message, Photo, Sticker, Video, Voice  # noqa: E402
from ferogram.types.media import Audio, Document, parse_media  # noqa: E402


def doc(*attrs, **extra):
    d = {"_": "document", "id": 5, "mime_type": "x/y", "size": 10, "attributes": list(attrs)}
    d.update(extra)
    return {"_": "messageMediaDocument", "document": d}


def test_photo_picks_largest_size():
    m = parse_media({"_": "messageMediaPhoto", "photo": {
        "_": "photo", "id": 1, "sizes": [
            {"_": "photoSize", "w": 90, "h": 90, "size": 100},
            {"_": "photoSize", "w": 800, "h": 600, "size": 5000},
            {"_": "photoStrippedSize"},
        ]}})
    assert isinstance(m, Photo)
    assert (m.width, m.height, m.size) == (800, 600, 5000)


def test_document_kinds():
    name = {"_": "documentAttributeFilename", "file_name": "a.bin"}
    assert type(parse_media(doc(name))) is Document
    assert parse_media(doc(name)).file_name == "a.bin"
    assert isinstance(parse_media(doc({"_": "documentAttributeVideo", "duration": 3.5, "w": 4, "h": 2})), Video)
    assert isinstance(parse_media(doc({"_": "documentAttributeAudio", "voice": True})), Voice)
    a = parse_media(doc({"_": "documentAttributeAudio", "title": "T", "performer": "P"}))
    assert isinstance(a, Audio) and (a.title, a.performer) == ("T", "P")
    assert parse_media(doc({"_": "documentAttributeSticker", "alt": "x"})).emoji == "x"


def test_unmodelled_media_is_none_but_flagged():
    d = {"_": "message", "id": 1, "message": "", "peer_id": {"_": "peerUser", "user_id": 2},
         "media": {"_": "messageMediaGeo"}}
    m = Message.from_tl(d)
    assert m.media is None and m.has_media


def test_message_fields_are_typed():
    m = Message.from_tl({
        "_": "message", "id": 9, "message": "hi *there*", "peer_id": {"_": "peerChat", "chat_id": 7},
        "from_id": {"_": "peerUser", "user_id": 3},
        "entities": [{"_": "messageEntityTextUrl", "offset": 3, "length": 5, "url": "u"}],
        "media": {"_": "messageMediaPhoto", "photo": {"_": "photo", "id": 1, "sizes": []}},
    })
    assert m.chat_id == -7 and m.sender_id == 3
    assert m.entities[0].type == "text_url" and m.entities[0].url == "u"
    assert m.photo is not None and m.document is None
    assert m.caption == "hi *there*"
    assert Message.from_tl({"_": "message", "id": 1, "message": "x"}).caption is None


def test_chat_and_from_user_use_the_client_cache():
    m = Message.from_tl({
        "_": "message", "id": 1, "message": "x", "peer_id": {"_": "peerUser", "user_id": 5},
        "from_id": {"_": "peerUser", "user_id": 5},
    })
    assert m.chat.type is ChatType.PRIVATE and m.chat.title == "" and m.from_user is None

    class C:
        _entities = {("user", 5): {"_": "user", "id": 5, "first_name": "Ada", "username": "ada"}}

    m._client = C()
    assert m.from_user.username == "ada"
    assert m.chat.title == "Ada" and m.chat.id == m.chat_id == 5


def test_chat_ids_match_message_chat_ids():
    ch = Chat.from_tl({"_": "channel", "id": 100, "title": "N", "broadcast": True})
    m = Message.from_tl({"_": "message", "id": 1, "post": True,
                         "peer_id": {"_": "peerChannel", "channel_id": 100}})
    assert ch.id == m.chat_id and ch.type is ChatType.CHANNEL
    assert m.chat.type is ChatType.CHANNEL
    sup = Chat.from_tl({"_": "channel", "id": 100, "title": "S", "megagroup": True})
    assert sup.type is ChatType.SUPERGROUP


def test_typed_filters():
    m = Message.from_tl({
        "_": "message", "id": 1, "message": "", "peer_id": {"_": "peerUser", "user_id": 2},
        "media": doc({"_": "documentAttributeSticker", "alt": "x"}),
    })
    assert filters.sticker(m) and filters.media(m)
    assert not filters.photo(m) and not filters.document(m)
    assert isinstance(m.sticker, Sticker)


def test_user_and_chat_objects_resolve_as_peers():
    import asyncio

    from ferogram.raw.resolve import resolve_peer
    from ferogram.types import User

    class Cache:
        def get_user(self, uid):
            return 77

    class C:
        _peer_cache = Cache()

    u = User.from_tl({"_": "user", "id": 4, "first_name": "A"})
    assert asyncio.run(resolve_peer(C(), u)) == {"_": "inputPeerUser", "user_id": 4, "access_hash": 77}
    g = Chat.from_tl({"_": "chat", "id": 8, "title": "G"})
    assert asyncio.run(resolve_peer(C(), g)) == {"_": "inputPeerChat", "chat_id": 8}


def test_client_cache_feeds_message_chat():
    from ferogram.client import Client
    from ferogram.raw.peer_cache import PeerCache

    c = Client.__new__(Client)
    c._peer_cache = PeerCache()
    c._entities = {}
    c._populate_cache({
        "users": [{"_": "user", "id": 5, "first_name": "Ada", "access_hash": 1}],
        "chats": [{"_": "channel", "id": 100, "title": "News", "access_hash": 2, "megagroup": True}],
    })
    m = Message.from_tl({"_": "message", "id": 1, "message": "x",
                         "peer_id": {"_": "peerChannel", "channel_id": 100},
                         "from_id": {"_": "peerUser", "user_id": 5}})
    m._client = c
    assert m.chat.title == "News" and m.chat.type is ChatType.SUPERGROUP
    assert m.from_user.first_name == "Ada"
    c._populate_cache({"users": [{"_": "user", "id": 5, "min": True}]})
    assert m.from_user.first_name == "Ada"


def test_args_is_the_text_after_the_command():
    def args(text):
        return Message.from_tl({"_": "message", "id": 1, "message": text}).args

    assert args("/translate fr") == "fr"
    assert args("/newtopic   Release notes  ") == "Release notes"
    assert args("/start") == "" and args("") == ""
    assert args("/cmd\nline two") == "line two"
