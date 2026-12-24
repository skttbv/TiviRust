#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

printf '==> Documentación\n'
if command -v python3 >/dev/null 2>&1; then
    python3 scripts/check-docs.py
else
    printf 'Error: no se encuentra python3. Hace falta para scripts/check-docs.py\n' >&2
    exit 1
fi

if command -v cargo >/dev/null 2>&1; then
    cargo_cmd=(cargo)
elif command -v rustup >/dev/null 2>&1; then
    # `rustup run` no añade los binarios de la toolchain al PATH y Cargo busca
    # rustfmt/clippy como subcomandos externos. Prependemos su directorio.
    toolchain_channel="$(awk -F'"' '/^[[:space:]]*channel[[:space:]]*=/ { print $2; exit }' rust-toolchain.toml)"
    if [ -z "$toolchain_channel" ]; then
        printf 'Error: no se pudo leer la toolchain de rust-toolchain.toml\n' >&2
        exit 1
    fi
    toolchain_bin="$(rustup run "$toolchain_channel" rustc --print sysroot)/bin"
    export PATH="$toolchain_bin:$PATH"
    cargo_cmd=(cargo)
else
    printf 'Error: no se encuentra cargo ni rustup. Instala Rust desde https://rustup.rs\n' >&2
    exit 1
fi

printf '==> Formato\n'
"${cargo_cmd[@]}" fmt --all -- --check

printf '==> Clippy\n'
"${cargo_cmd[@]}" clippy --workspace --all-targets --all-features --locked -- -D warnings

printf '==> Tests\n'
"${cargo_cmd[@]}" test --workspace --all-targets --all-features --locked

printf '==> Doctests\n'
"${cargo_cmd[@]}" test --workspace --doc --all-features --locked

printf '==> Rustdoc\n'
RUSTDOCFLAGS="-D warnings" "${cargo_cmd[@]}" doc --workspace --no-deps --locked

printf 'OK: documentación, formato, Clippy, tests y rustdoc.\n'
