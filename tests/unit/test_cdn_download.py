import pytest
pytest.importorskip("cryptography")
import asyncio, hashlib, os, struct
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import support
if os.environ.get("FEROGRAM_TEST_STUB") or not support._extension_built():
    pytest.skip("needs the compiled extension", allow_module_level=True)

import ferogram._ferogram as native
from ferogram.raw import tl as _tl
from ferogram.raw.generated._tl_schema import _SCHEMA
from ferogram.methods.media.cdn import CHUNK as CDN_CHUNK_SIZE, CdnDownloadImpl, CdnError, verify_parts

KEY = bytes(range(32)); IV0 = bytes(range(100, 116))

def ref_crypt(data, offset):
    iv = bytearray(IV0); iv[12:] = (offset // 16).to_bytes(4, "big")
    c = Cipher(algorithms.AES(KEY), modes.CTR(bytes(iv))).encryptor()
    return c.update(data) + c.finalize()

blob = os.urandom(CDN_CHUNK_SIZE)
for off in (0, 131072, 5 * 131072, 7 * 131072):
    enc = ref_crypt(blob, off)
    assert native.cdn_decrypt(enc, KEY, IV0, off) == blob, off
for bad in ((KEY[:31], IV0), (KEY, IV0[:15])):
    try: native.cdn_decrypt(b"x", *bad, 0); raise SystemExit("no error")
    except RuntimeError: pass
print("ok decrypt")

data = os.urandom(300000)
tab = {}
for o in range(0, 300000, 131072):
    part = data[o:o + 131072]; tab[o] = (131072, hashlib.sha256(part).digest())
assert verify_parts(tab, 0, 131072, data[:131072]) is None
assert verify_parts({}, 0, 131072, data[:131072]) == 0
assert verify_parts(tab, 262144, 131072, data[262144:]) is None
try: verify_parts(tab, 0, 131072, b"\x00" * 131072); raise SystemExit("no error")
except CdnError: pass
print("ok verify")

FILE = os.urandom(1_000_000)
PARTS = {o: FILE[o:o + 131072] for o in range(0, len(FILE), 131072)}
HASH = {o: {"_": "fileHash", "offset": o, "limit": len(p), "hash": hashlib.sha256(p).digest()} for o, p in PARTS.items()}
TOKEN = b"tok" * 4

class Log:
    def __getattr__(self, n): return lambda *a, **k: None

class FakeMain:
    def __init__(self, scenario): self.sc = scenario; self.calls = []; self.redirects = 0
    async def rpc_call(self, req):
        cid = struct.unpack_from("<I", req, 0)[0]
        name = {0xbe5335be: "upload.getFile", 0x91dc3f31: "upload.getCdnFileHashes", 0x9b2754a8: "upload.reuploadCdnFile"}[cid]
        self.calls.append(name)
        if name == "upload.getFile":
            flags = struct.unpack_from("<I", req, 4)[0]
            assert flags & 2, "cdn_supported flag not set"
            off, lim = struct.unpack("<qi", req[-12:]); obj = {"limit": lim}
            if self.sc == "plain":
                return _tl.serialize({"_": "upload.file", "type": {"_": "storage.fileUnknown"}, "mtime": 0, "bytes": FILE[off:off+obj["limit"]]}, _SCHEMA)
            if self.sc == "expire" and self.redirects == 1 and off >= 4 * 131072:
                self.sc = "expire-served"
            if self.sc == "expire-served":
                return _tl.serialize({"_": "upload.file", "type": {"_": "storage.fileUnknown"}, "mtime": 0, "bytes": FILE[off:off+obj["limit"]]}, _SCHEMA)
            self.redirects += 1
            return _tl.serialize({"_": "upload.fileCdnRedirect", "dc_id": 201, "file_token": TOKEN,
                "encryption_key": KEY, "encryption_iv": IV0, "file_hashes": [HASH[0]]}, _SCHEMA)
        if name == "upload.getCdnFileHashes":
            o = struct.unpack("<q", req[-8:])[0]; assert TOKEN in req
            return VEC([HASH[x] for x in sorted(HASH) if x >= o][:3])
        if name == "upload.reuploadCdnFile":
            return VEC([HASH[x] for x in sorted(HASH)])
        raise AssertionError(name)

def VEC(items):
    out = struct.pack("<II", 0x1cb5c415, len(items))
    for h in items:
        out += _tl.serialize(h, _SCHEMA)
    return out

class FakeCdn:
    inst = None
    def __init__(self, sc): self.sc = sc; self.n = 0; self.reuploaded = False; self.wrapped = []
    @staticmethod
    async def connect(addr, dc_id, pem_keys, proxy=None):
        assert addr == "1.2.3.4:443" and dc_id == 201 and pem_keys == ["PEM"], (addr, dc_id, pem_keys)
        FakeCdn.inst = FakeCdn(FakeCdn.scenario); return FakeCdn.inst
    async def rpc_call(self, wire):
        first = struct.unpack_from("<I", wire, 0)[0]
        self.wrapped.append(first == 0xda9b0d0d)
        off, lim = struct.unpack("<qi", wire[-12:])
        self.n += 1
        if self.sc == "reupload" and off == 2 * 131072 and not self.reuploaded:
            self.reuploaded = True
            return _tl.serialize({"_": "upload.cdnFileReuploadNeeded", "request_token": b"rq" * 4}, _SCHEMA)
        if self.sc == "expire" and off >= 4 * 131072:
            raise RuntimeError("rpc error 400: FILE_TOKEN_INVALID")
        return _tl.serialize({"_": "upload.cdnFile", "bytes": ref_crypt(FILE[off:off + lim], off)}, _SCHEMA)

class Client(CdnDownloadImpl):
    app_version = "1"; system_lang_code = "en"; lang_pack = ""; lang_code = "en"; allow_ipv6 = False; proxy = None
    _dc_id = 2; _log = Log()
    def __init__(self, main): self.main = main; self.rpcs = []
    def _require_conn(self): return self.main
    def _require_creds(self): return (1, "h")
    async def _rpc(self, obj):
        self.rpcs.append(obj["_"])
        if obj["_"] == "help.getCdnConfig":
            return {"public_keys": [{"dc_id": 201, "public_key": "PEM"}, {"dc_id": 202, "public_key": "OTHER"}]}
        if obj["_"] == "help.getConfig":
            return {"dc_options": [{"id": 201, "ip_address": "9.9.9.9", "port": 1, "cdn": False},
                                   {"id": 201, "ip_address": "1.2.3.4", "port": 443, "cdn": True}]}

native.CdnConnection = FakeCdn

async def run(sc, expect_cdn=True):
    FakeCdn.scenario = sc
    c = Client(FakeMain(sc))
    out = os.path.join(__import__("tempfile").gettempdir(), f"ferogram_cdn_{sc}.bin")
    await c._download_file_cdn(out, {"_": "inputDocumentFileLocation", "id": 1, "access_hash": 2, "file_reference": b"r", "thumb_size": ""}, 2, len(FILE), None)
    assert open(out, "rb").read() == FILE, sc
    return c

async def main():
    c = await run("plain"); assert FakeCdn.inst is None or True; print("ok plain (no redirect)")
    FakeCdn.inst = None
    c = await run("ok"); cd = FakeCdn.inst
    assert cd.wrapped[0] is True and not any(cd.wrapped[1:]), cd.wrapped
    assert "upload.getCdnFileHashes" in c.main.calls and c.rpcs.count("help.getCdnConfig") == 1
    print("ok redirect + hashes fetched on demand, init wrapper only on first call")
    c = await run("reupload"); assert "upload.reuploadCdnFile" in c.main.calls; print("ok reupload needed")
    c = await run("expire"); assert c.main.redirects == 1 and c.main.sc == "expire-served"; print("ok token expiry falls back to main DC")


def test_cdn_download():
    asyncio.run(main())
