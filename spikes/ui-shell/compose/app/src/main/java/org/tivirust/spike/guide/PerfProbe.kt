package org.tivirust.spike.guide

import android.os.SystemClock
import android.util.Log
import android.view.Choreographer

/** Log tag used by every instrumentation line of the prototype. */
const val SPIKE_TAG = "TiviRustSpike"

/**
 * Perceived-response probe.
 *
 * For every handled D-pad / OK / Menu / Back action we remember the input event timestamp and ask
 * [Choreographer] for the next frame callback. When it fires we log the elapsed time.
 *
 * Honest limits (also stated in the README):
 *  - `frameLatencyMs` is measured from the key event timestamp to the first Choreographer frame
 *    callback after the state change, on the main thread. It approximates "input → first frame",
 *    not display scan-out, and it includes the emulator's input dispatch delay.
 *  - `inputAgeMs` is the time between the injected event timestamp and its dispatch in the app.
 *  - Frame callbacks are coalesced by vsync, so values are quantised by the emulator refresh rate.
 */
class PerfProbe {
    private val choreographer = Choreographer.getInstance()

    fun mark(eventTimeMs: Long, key: String, target: String) {
        val now = SystemClock.uptimeMillis()
        val inputAge = (now - eventTimeMs).coerceAtLeast(0L)
        choreographer.postFrameCallback { frameTimeNanos ->
            val uptimeAtFrame = SystemClock.uptimeMillis()
            val latency = (uptimeAtFrame - eventTimeMs).coerceAtLeast(0L)
            val frameDelay = (latency - inputAge).coerceAtLeast(0L)
            Log.i(
                SPIKE_TAG,
                "perf key=$key target=$target inputAgeMs=$inputAge frameDelayMs=$frameDelay frameLatencyMs=$latency frameTimeNanos=$frameTimeNanos",
            )
        }
    }
}
