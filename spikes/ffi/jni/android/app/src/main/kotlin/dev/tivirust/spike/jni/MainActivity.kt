package dev.tivirust.spike.jni

import android.app.Activity
import android.graphics.Color
import android.graphics.Typeface
import android.os.Bundle
import android.util.Log
import android.view.ViewGroup
import android.widget.ScrollView
import android.widget.TextView

/**
 * Tiny JNI spike screen: on launch it calls the real Rust `tivirust-m3u`
 * parser through [NativeBridge.summarizePlaylist] and renders the mapped
 * success summaries and the mapped error of the synthetic fixtures.
 */
class MainActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val report = buildReport()
        Log.i(TAG, "JNI spike report:\n$report")

        val text = TextView(this).apply {
            typeface = Typeface.MONOSPACE
            textSize = 12f
            setTextColor(Color.rgb(24, 24, 24))
            setBackgroundColor(Color.WHITE)
            setPadding(36, 28, 36, 28)
            setTextIsSelectable(true)
            text = report
        }
        val scroll = ScrollView(this).apply {
            setBackgroundColor(Color.WHITE)
            addView(
                text,
                ViewGroup.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT,
                ),
            )
        }
        setContentView(scroll)
    }

    private fun buildReport(): String = buildString {
        appendLine("TiviRust · Spike JNI manual (AG-003)")
        appendLine("Datos sintéticos (.invalid) · parser Rust real tivirust-m3u vía JNI")
        appendLine()

        for (fixture in SUCCESS_FIXTURES) {
            appendLine("[OK] Éxito · $fixture")
            try {
                val summary = NativeBridge.summarizePlaylist(readAsset(fixture))
                append(renderSummary(summary))
                Log.i(
                    TAG,
                    "OK $fixture: channelCount=${summary.channelCount} " +
                        "groupCount=${summary.groupCount} " +
                        "firstChannel=${summary.firstChannel} " +
                        "firstGroup=${summary.firstGroup}",
                )
            } catch (t: Throwable) {
                appendLine("  [FALLO] ${t.javaClass.name}: ${t.message}")
                Log.e(TAG, "Unexpected failure for $fixture", t)
            }
            appendLine()
        }

        appendLine("[ERROR] Fixture inválido · $ERROR_FIXTURE")
        try {
            val unexpected = NativeBridge.summarizePlaylist(readAsset(ERROR_FIXTURE))
            appendLine("  [INESPERADO] El fixture inválido devolvió un resumen: $unexpected")
            Log.e(TAG, "Invalid fixture unexpectedly parsed: $unexpected")
        } catch (e: SummaryException) {
            appendLine("  SummaryException capturada en Kotlin")
            appendLine("  line = ${e.line}")
            appendLine("  kind = \"${e.kind}\"")
            appendLine("  message = \"${e.message}\"")
            Log.w(TAG, "Mapped error for $ERROR_FIXTURE: line=${e.line} kind=${e.kind}")
        } catch (t: Throwable) {
            appendLine("  [FALLO NO TIPADO] ${t.javaClass.name}: ${t.message}")
            Log.e(TAG, "Unexpected failure for $ERROR_FIXTURE", t)
        }

        appendLine()
        appendLine("Fin del informe. Llamada JNI real; sin red, sin datos reales.")
    }

    private fun renderSummary(s: PlaylistSummary): String = buildString {
        appendLine("  channel_count = ${s.channelCount}")
        appendLine("  group_count = ${s.groupCount}")
        appendLine("  first_channel = \"${s.firstChannel}\"")
        appendLine("  first_group = ${s.firstGroup?.let { "\"$it\"" } ?: "null (Option::None)"}")
        appendLine("  names = [${s.names.joinToString(", ") { "\"$it\"" }}]")
    }

    private fun readAsset(name: String): String =
        assets.open(name).bufferedReader(Charsets.UTF_8).use { it.readText() }

    private companion object {
        const val TAG = "TiviRustJniSpike"
        val SUCCESS_FIXTURES = listOf("playlist_ok.m3u", "playlist_ungrouped.m3u")
        const val ERROR_FIXTURE = "playlist_bad.m3u"
    }
}
