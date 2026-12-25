//! Host-side `uniffi-bindgen` entry point (built only with the
//! `uniffi-bindgen` feature, so the Android build does not compile the CLI).

fn main() {
    uniffi::uniffi_bindgen_main();
}
