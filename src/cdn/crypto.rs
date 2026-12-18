// Copyright (c) Ankit Chaubey <ankitchaubey.dev@gmail.com>
//
// ferogram: async Telegram MTProto client in Rust
// https://github.com/ankit-chaubey/ferogram
//
// Licensed under either the MIT License or the Apache License 2.0.
// See the LICENSE-MIT or LICENSE-APACHE file in this repository:
// https://github.com/ankit-chaubey/ferogram
//
// Feel free to use, modify, and share this code.
// Please keep this notice when redistributing.

use ferogram_crypto::aes::{ctr_crypt, ctr_iv_at_offset};
use pyo3::prelude::*;

use crate::py_err;

#[pyfunction]
pub fn cdn_decrypt(mut data: Vec<u8>, key: &[u8], iv: &[u8], offset: u64) -> PyResult<Vec<u8>> {
    let key: [u8; 32] = key.try_into().map_err(|_| py_err("key must be 32 bytes"))?;
    let iv: [u8; 16] = iv.try_into().map_err(|_| py_err("iv must be 16 bytes"))?;
    ctr_crypt(&mut data, &key, &ctr_iv_at_offset(&iv, offset));
    Ok(data)
}
