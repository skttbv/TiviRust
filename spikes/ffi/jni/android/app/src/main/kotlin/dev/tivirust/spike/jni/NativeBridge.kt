package dev.tivirust.spike.jni

/**
 * Hand-written JNI contract for the spike.
 *
 * The native symbol for [summarizePlaylist] is
 * `Java_dev_tivirust_spike_jni_NativeBridge_summarizePlaylist` in
 * `libtivirust_jni_spike.so`. Because [NativeBridge] is a Kotlin `object`,
 * the JVM method is an instance method: its second JNI parameter is `this`,
 * not a `jclass`.
 *
 * There is no code generation. The JVM descriptor of [PlaylistSummary]'s
 * primary constructor and of [SummaryException]'s constructor must match
 * `SUMMARY_CTOR_SIG` and `SUMMARY_EXCEPTION_CTOR_SIG` in
 * `spikes/ffi/jni/rust/src/lib.rs`; changing a field or its type means
 * editing the Kotlin class, the Rust glue and the JNI signature by hand.
 */
object NativeBridge {
    init {
        System.loadLibrary("tivirust_jni_spike")
    }

    /**
     * Calls the real Rust `tivirust-m3u` parser through JNI.
     *
     * @throws SummaryException when Rust rejects the playlist.
     */
    external fun summarizePlaylist(m3u: String): PlaylistSummary
}

/**
 * Summary returned by Rust. Field order and JVM types match the constructor
 * signature used from native code.
 */
data class PlaylistSummary(
    val channelCount: Int,
    val groupCount: Int,
    val firstChannel: String,
    val firstGroup: String?,
    val names: List<String>,
)

/** Typed parse error thrown from Rust; [line] is 1-based. */
class SummaryException(val line: Int, val kind: String) : Exception("line $line: $kind")
