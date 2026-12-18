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

from .util import CdnError


class CdnKeys:
    _cdn_keys = None
    _cdn_dcs = None

    async def _cdn_pem(self, dc_id):
        if self._cdn_keys is None:
            cfg = await self._rpc({"_": "help.getCdnConfig"})
            self._cdn_keys = list(cfg.get("public_keys") or [])
        pem = [k["public_key"] for k in self._cdn_keys if int(k["dc_id"]) == dc_id]
        if not pem:
            raise CdnError(f"no CDN public key for DC{dc_id}")
        return pem

    async def _cdn_addr(self, dc_id):
        if self._cdn_dcs is None:
            cfg = await self._rpc({"_": "help.getConfig"})
            self._cdn_dcs = list(cfg.get("dc_options") or [])
        v6 = bool(getattr(self, "allow_ipv6", False))
        opts = [
            o for o in self._cdn_dcs
            if int(o.get("id", 0)) == dc_id and o.get("cdn") and not o.get("secret")
        ]
        if not opts:
            raise CdnError(f"no address for CDN DC{dc_id}")
        best = next((o for o in opts if bool(o.get("ipv6")) == v6), opts[0])
        return f"{best['ip_address']}:{best['port']}"
