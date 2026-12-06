// Generates python/ferogram/raw/generated/ from schema/api.tl.
// Needs Python 3.10+ on PATH. Skip with FEROGRAM_SKIP_CODEGEN=1.

use std::path::Path;
use std::process::Command;

fn interpreters() -> Vec<String> {
    #[allow(deprecated)]
    let mut found: Vec<String> = pyo3_build_config::get().executable.clone().into_iter().collect();
    found.extend(std::env::var("PYO3_PYTHON"));
    found.extend(["python3", "python", "py"].map(String::from));
    found
}

fn main() {
    println!("cargo:rerun-if-changed=schema/api.tl");
    println!("cargo:rerun-if-changed=tools/codegen.py");
    println!("cargo:rerun-if-env-changed=FEROGRAM_SKIP_CODEGEN");

    if std::env::var("FEROGRAM_SKIP_CODEGEN").is_ok() {
        return;
    }

    let root = std::env::var("CARGO_MANIFEST_DIR").unwrap();
    let root = Path::new(&root);
    let args = [
        root.join("tools/codegen.py"),
        root.join("schema/api.tl"),
        root.join("python/ferogram/raw/generated"),
    ];

    for python in interpreters() {
        match Command::new(&python).args(&args).status() {
            Ok(status) if status.success() => return,
            Ok(status) => panic!("codegen.py exited with {status}"),
            Err(_) => continue,
        }
    }
    panic!("TL codegen needs Python 3.10+ on PATH (tried python3, python, py)");
}
