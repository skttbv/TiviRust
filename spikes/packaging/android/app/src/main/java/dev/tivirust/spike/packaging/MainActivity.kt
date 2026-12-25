package dev.tivirust.spike.packaging

import android.app.Activity
import android.graphics.Color
import android.graphics.Typeface
import android.os.Bundle
import android.view.ViewGroup
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView

/**
 * Packaging-spike host: a plain framework Activity with TextViews (no AndroidX).
 *
 * On startup it reads two synthetic fixtures from APK assets, calls the real
 * Rust parser through JNI twice (valid and invalid) and renders the literal
 * line-oriented output. Everything on screen is synthetic lab data and the
 * title/labels say so.
 */
class MainActivity : Activity() {
    private val validProtocol: String by lazy {
        runNativeCall("valid.invalid.m3u")
    }

    private val invalidProtocol: String by lazy {
        runNativeCall("invalid.invalid.m3u")
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val title = TextView(this).apply {
            text = "TiviRust · spike de empaquetado"
            setTextColor(Color.rgb(17, 24, 39))
            setTextSize(android.util.TypedValue.COMPLEX_UNIT_SP, 24f)
            setTypeface(typeface, Typeface.BOLD)
        }
        val subtitle = TextView(this).apply {
            text = "APK por ABI · llamada Rust real vía JNI · datos sintéticos (.invalid)"
            setTextColor(Color.rgb(75, 85, 99))
            setTextSize(android.util.TypedValue.COMPLEX_UNIT_SP, 14f)
            setPadding(0, 8, 0, 20)
        }
        val body = TextView(this).apply {
            text = buildReport()
            setTextColor(Color.rgb(17, 24, 39))
            setTextSize(android.util.TypedValue.COMPLEX_UNIT_SP, 14f)
            setTypeface(Typeface.MONOSPACE)
            setLineSpacing(0f, 1.2f)
            setTextIsSelectable(true)
        }
        val footer = TextView(this).apply {
            text = "Los bloques anteriores son la salida literal del cdylib Rust. " +
                "Spike de laboratorio: no es una app de producto ni una release."
            setTextColor(Color.rgb(107, 114, 128))
            setTextSize(android.util.TypedValue.COMPLEX_UNIT_SP, 12f)
            setPadding(0, 24, 0, 0)
        }

        val column = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(48, 40, 48, 40)
            setBackgroundColor(Color.rgb(249, 250, 251))
            addView(title)
            addView(subtitle)
            addView(body)
            addView(footer)
            layoutParams = ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
            )
        }
        val scroll = ScrollView(this).apply {
            setBackgroundColor(Color.rgb(249, 250, 251))
            isFillViewport = true
            addView(column)
        }
        setContentView(scroll)
    }

    private fun readAsset(name: String): String? = try {
        assets.open(name).bufferedReader(Charsets.UTF_8).use { it.readText() }
    } catch (error: Exception) {
        null
    }

    /** Reads one fixture asset, calls Rust and returns a printable block. */
    private fun runNativeCall(assetName: String): String {
        val fixture = readAsset(assetName)
            ?: return "ERROR\nline=0\nkind=MissingAsset\nmessage=asset not found: $assetName"
        return try {
            NativeBridge.analyze(fixture)
        } catch (error: Throwable) {
            "ERROR\nline=0\nkind=NativeCallFailed\nmessage=" +
                (error.message ?: error.javaClass.simpleName)
        }
    }

    private fun label(protocol: String): String = when {
        protocol.startsWith("OK\n") -> "OK (canales y grupos parseados por Rust)"
        protocol.startsWith("ERROR\n") -> "ERROR mapeado desde tivirust-m3u"
        else -> "respuesta inesperada"
    }

    private fun buildReport(): String {
        val valid = validProtocol
        val invalid = invalidProtocol
        return buildString {
            appendLine("Aplicación: $packageName")
            appendLine("Versión: 0.1.0-spike")
            appendLine()
            appendLine("1) Fixture válido: assets/valid.invalid.m3u")
            appendLine("   Estado: " + label(valid))
            appendLine(valid.trimEnd())
            appendLine()
            appendLine("2) Fixture inválido: assets/invalid.invalid.m3u")
            appendLine("   Estado: " + label(invalid))
            appendLine(invalid.trimEnd())
        }
    }
}
