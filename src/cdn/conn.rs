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

use ferogram_connect::{CdnKey, TransportKind};
use ferogram_mtsender::DcConnection;
use pyo3::prelude::*;
use pyo3_async_runtimes::tokio::future_into_py;
use std::sync::Arc;
use tokio::sync::Mutex;

use crate::connection::parse_socks5;
use crate::py_err;
use crate::raw::RawCall;

#[pyclass]
pub struct CdnConnection {
    inner: Arc<Mutex<DcConnection>>,
    #[pyo3(get)]
    dc_id: i32,
}

#[pymethods]
impl CdnConnection {
    #[staticmethod]
    #[pyo3(signature = (addr, dc_id, pem_keys, proxy=None))]
    fn connect<'py>(
        py: Python<'py>,
        addr: String,
        dc_id: i32,
        pem_keys: Vec<String>,
        proxy: Option<String>,
    ) -> PyResult<Bound<'py, PyAny>> {
        let dc = i16::try_from(dc_id).map_err(|_| py_err("cdn dc_id out of range"))?;
        let socks5 = proxy.as_deref().map(parse_socks5).transpose()?;
        let keys: Vec<CdnKey> = pem_keys.iter().filter_map(|p| CdnKey::from_pem(p)).collect();
        if keys.is_empty() {
            return Err(py_err("no usable CDN public key"));
        }
        future_into_py(py, async move {
            let transport = TransportKind::Obfuscated { secret: None };
            let conn = DcConnection::connect_cdn(&addr, socks5.as_ref(), None, &transport, dc, &keys)
                .await
                .map_err(py_err)?;
            Ok(CdnConnection {
                inner: Arc::new(Mutex::new(conn)),
                dc_id,
            })
        })
    }

    fn rpc_call<'py>(&self, py: Python<'py>, tl_bytes: Vec<u8>) -> PyResult<Bound<'py, PyAny>> {
        let inner = Arc::clone(&self.inner);
        future_into_py(py, async move {
            inner
                .lock()
                .await
                .rpc_call(&RawCall(tl_bytes))
                .await
                .map_err(py_err)
        })
    }

    fn __repr__(&self) -> String {
        format!("CdnConnection(dc_id={})", self.dc_id)
    }
}
