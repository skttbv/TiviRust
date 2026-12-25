package dev.tivirust.spike.packaging

/**
 * Thin JNI entry point to the packaging-spike Rust library.
 *
 * The native symbol is `Java_dev_tivirust_spike_packaging_NativeBridge_analyze`
 * (see spikes/packaging/rust/src/lib.rs). The method returns a line-oriented
 * protocol (version 1): either an `OK` summary or an `ERROR` with line, kind
 * and message mapped from `tivirust-m3u`.
 */
object NativeBridge {
    init {
        System.loadLibrary("tivirust_packaging_spike")
    }

    external fun analyze(m3u: String): String
}
