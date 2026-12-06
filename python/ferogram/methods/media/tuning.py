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

"""Part sizes and worker counts for transfers."""

from __future__ import annotations




class TransferTuning:
    @staticmethod
    def _upload_part_size(file_size: int) -> tuple[int, int]:
        """Choose part size and total parts matching ferogram's
        upload_part_size() (media.rs). Three-tier table:

        | File size    | Part size |
        |--------------|-----------|
        | < 1 MB       | 128 KB    |
        | 1 MB - 50 MB | 256 KB    |
        | >= 50 MB     | 512 KB    |
        """
        if file_size < 1024 * 1024:
            ps = 128 * 1024
        elif file_size < 50 * 1024 * 1024:
            ps = 256 * 1024
        else:
            ps = 512 * 1024
        total_parts = (file_size + ps - 1) // ps
        if total_parts > 8000:
            raise ValueError(f"file of {file_size} bytes exceeds the maximum upload size of {8000 * ps} bytes")
        return ps, total_parts

    def _upload_worker_count(self, file_size: int) -> int:
        """Mirrors ferogram upload_worker_count(), capped by
        `TransferLimits.upload_tcp_connections`. With
        `bypass_tcp_allotments` set, skips the size table entirely and
        always returns the configured ceiling."""
        limits = self._transfer_limits
        if limits.bypass_tcp_allotments:
            return limits.upload_tcp_connections
        if file_size < 10 * 1024 * 1024:
            table = 1
        elif file_size < 100 * 1024 * 1024:
            table = 2
        elif file_size < 500 * 1024 * 1024:
            table = 3
        else:
            table = 4
        return max(1, min(table, limits.upload_tcp_connections))

    @staticmethod
    def _download_chunk_size(file_size: int) -> int:
        """Mirrors ferogram download_chunk_size()."""
        if file_size < 50 * 1024 * 1024:
            return 256 * 1024
        # Capped at 512 KB: 1 MiB replies overflow ferogram-mtsender's read
        # buffer (READ_BUF_CAP) -> "server outpaced frame draining".
        return 512 * 1024

    def _download_worker_count(self, file_size: int) -> int:
        """Mirrors ferogram download_worker_count(), capped by
        `TransferLimits.download_tcp_connections`. With
        `bypass_tcp_allotments` set, skips the size table entirely and
        always returns the configured ceiling."""
        limits = self._transfer_limits
        if limits.bypass_tcp_allotments:
            return limits.download_tcp_connections
        if file_size < 10 * 1024 * 1024:
            table = 1
        elif file_size < 50 * 1024 * 1024:
            table = 2
        elif file_size < 300 * 1024 * 1024:
            table = 3
        else:
            table = 4
        return max(1, min(table, limits.download_tcp_connections))
