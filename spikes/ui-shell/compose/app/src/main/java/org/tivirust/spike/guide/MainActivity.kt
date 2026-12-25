package org.tivirust.spike.guide

import android.content.Context
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import android.util.Log
import android.view.inputmethod.InputMethodManager
import android.view.KeyEvent
import androidx.activity.ComponentActivity
import androidx.activity.OnBackPressedCallback
import androidx.activity.compose.setContent
import androidx.core.view.ViewCompat
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat

/**
 * Single-activity host of the Compose for TV prototype.
 *
 * D-pad / OK / Menu / Back are intercepted at the Activity so the prototype's own focus controller
 * ([GuideState]) is the only owner of spatial navigation. This also lets us timestamp the input
 * event → first Choreographer frame (see [PerfProbe]). Printable keys are passed through so the
 * search text field can receive hardware-keyboard input / the system IME.
 */
class MainActivity : ComponentActivity() {
    private lateinit var state: GuideState
    private lateinit var probe: PerfProbe
    private val handler = Handler(Looper.getMainLooper())
    private var okDown = false
    private var okLongFired = false
    private var pendingBack = false
    private var backEventTime = 0L

    private val longPressRunnable = Runnable {
        if (okDown && !okLongFired) {
            okLongFired = true
            val handled = state.onLongPress()
            Log.i(SPIKE_TAG, "longpress handled=$handled target=${state.focusLabel()}")
            if (handled) probe.mark(SystemClock.uptimeMillis(), "LONG_OK", state.focusLabel())
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        applyImmersive()
        val startedAt = SystemClock.uptimeMillis()
        val data = SyntheticData.generate()
        state = GuideState(data, resources.displayMetrics.density)
        probe = PerfProbe()
        Log.i(
            SPIKE_TAG,
            "app onCreate genMs=${data.generationMs} totalInitMs=${SystemClock.uptimeMillis() - startedAt} " +
                "channels=${data.channels.size} programs=${data.programs.size} anchorMs=${data.anchorMs} " +
                "generatedAtMs=${data.generatedAtMs} seed=${data.seed} contentWidthDp=${data.contentWidthDp} " +
                "density=${resources.displayMetrics.density} fontScale=${resources.configuration.fontScale}",
        )
        setContent { TiviRustApp(state) }
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (handleBackOrExit(SystemClock.uptimeMillis())) return
                isEnabled = false
                onBackPressedDispatcher.onBackPressed()
            }
        })
    }

    override fun onWindowFocusChanged(hasFocus: Boolean) {
        super.onWindowFocusChanged(hasFocus)
        if (hasFocus) applyImmersive()
    }

    override fun onDestroy() {
        handler.removeCallbacks(longPressRunnable)
        handler.removeCallbacks(syncImeRunnable)
        super.onDestroy()
    }

    /** Full-screen TV presentation: hide status/navigation bars (app-level immersive mode). */
    private fun applyImmersive() {
        WindowCompat.setDecorFitsSystemWindows(window, false)
        WindowInsetsControllerCompat(window, window.decorView).apply {
            hide(WindowInsetsCompat.Type.systemBars())
            systemBarsBehavior = WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
        }
    }

    private val handledKeys = setOf(
        KeyEvent.KEYCODE_DPAD_UP, KeyEvent.KEYCODE_DPAD_DOWN, KeyEvent.KEYCODE_DPAD_LEFT, KeyEvent.KEYCODE_DPAD_RIGHT,
        KeyEvent.KEYCODE_DPAD_CENTER, KeyEvent.KEYCODE_ENTER, KeyEvent.KEYCODE_NUMPAD_ENTER,
        KeyEvent.KEYCODE_MENU, KeyEvent.KEYCODE_BACK, KeyEvent.KEYCODE_ESCAPE,
    )

    override fun dispatchKeyEvent(event: KeyEvent): Boolean {
        val code = event.keyCode
        if (code !in handledKeys) return super.dispatchKeyEvent(event)
        try {
            return dispatchHandledKey(event, code)
        } finally {
            scheduleImeSync()
        }
    }

    private fun dispatchHandledKey(event: KeyEvent, code: Int): Boolean {
        when (event.action) {
            KeyEvent.ACTION_DOWN -> {
                when (code) {
                    KeyEvent.KEYCODE_BACK -> {
                        if (event.repeatCount == 0) {
                            pendingBack = true
                            backEventTime = event.eventTime
                        }
                        return true
                    }
                    KeyEvent.KEYCODE_ESCAPE -> {
                        if (event.repeatCount == 0) {
                            if (!handleBackOrExit(event.eventTime)) finish()
                        }
                        return true
                    }
                    KeyEvent.KEYCODE_DPAD_CENTER, KeyEvent.KEYCODE_ENTER, KeyEvent.KEYCODE_NUMPAD_ENTER -> {
                        if (event.repeatCount == 0) {
                            okDown = true
                            okLongFired = false
                            if (event.flags and KeyEvent.FLAG_LONG_PRESS != 0) {
                                // `adb shell input keyevent --longpress` delivers a flagged DOWN; a real
                                // remote holds the key and is handled by the 400 ms timer below.
                                okLongFired = true
                                val handled = state.onLongPress()
                                Log.i(SPIKE_TAG, "longpress(flag) handled=$handled target=${state.focusLabel()}")
                                if (handled) probe.mark(event.eventTime, "LONG_OK", state.focusLabel())
                            } else {
                                handler.postDelayed(longPressRunnable, LONG_PRESS_MS)
                            }
                        }
                        return true
                    }
                    KeyEvent.KEYCODE_MENU -> {
                        if (event.repeatCount == 0) {
                            val handled = state.onMenu()
                            Log.i(SPIKE_TAG, "menu handled=$handled target=${state.focusLabel()}")
                            if (handled) probe.mark(event.eventTime, "MENU", state.focusLabel())
                        }
                        return true
                    }
                    else -> {
                        val r = state.onKeyDown(code)
                        if (r.handled && r.changed) probe.mark(event.eventTime, r.key, state.focusLabel())
                        return true
                    }
                }
            }
            KeyEvent.ACTION_UP -> {
                when (code) {
                    KeyEvent.KEYCODE_BACK -> {
                        if (pendingBack) {
                            pendingBack = false
                            val consumed = handleBackOrExit(backEventTime)
                            if (!consumed) {
                                @Suppress("DEPRECATION")
                                finish()
                            }
                        }
                        return true
                    }
                    KeyEvent.KEYCODE_ESCAPE -> return true
                    KeyEvent.KEYCODE_DPAD_CENTER, KeyEvent.KEYCODE_ENTER, KeyEvent.KEYCODE_NUMPAD_ENTER -> {
                        handler.removeCallbacks(longPressRunnable)
                        if (okDown && !okLongFired) {
                            val r = state.onCenter()
                            Log.i(SPIKE_TAG, "ok handled=${r.handled} changed=${r.changed} target=${state.focusLabel()}")
                            if (r.handled && r.changed) probe.mark(event.eventTime, "OK", state.focusLabel())
                        }
                        okDown = false
                        return true
                    }
                    else -> return true
                }
            }
        }
        return super.dispatchKeyEvent(event)
    }

    private val syncImeRunnable = Runnable {
        if (state.focus != Focus.SearchField) hideIme()
    }

    /** With D-pad focus outside the search field the system IME must not stay on screen. */
    private fun scheduleImeSync() {
        handler.removeCallbacks(syncImeRunnable)
        handler.postDelayed(syncImeRunnable, 70)
    }

    private fun imeVisible(): Boolean =
        ViewCompat.getRootWindowInsets(window.decorView)?.isVisible(WindowInsetsCompat.Type.ime()) == true

    private fun hideIme() {
        val imm = getSystemService(Context.INPUT_METHOD_SERVICE) as InputMethodManager
        imm.hideSoftInputFromWindow(window.decorView.windowToken, 0)
        WindowInsetsControllerCompat(window, window.decorView).hide(WindowInsetsCompat.Type.ime())
    }

    /** Returns true when the prototype consumed Back; false means root → leave the app. */
    private fun handleBackOrExit(eventTimeMs: Long): Boolean {
        if (state.focus == Focus.SearchField && imeVisible()) {
            hideIme()
            Log.i(SPIKE_TAG, "back consumed by IME")
            return true
        }
        val consumed = state.handleBack()
        Log.i(
            SPIKE_TAG,
            "back consumed=$consumed target=${state.focusLabel()} screen=${state.screen.name} overlay=${state.overlay?.name ?: "none"}",
        )
        if (consumed) probe.mark(eventTimeMs, "BACK", state.focusLabel())
        return consumed
    }

    companion object {
        private const val LONG_PRESS_MS = 400L
    }
}
