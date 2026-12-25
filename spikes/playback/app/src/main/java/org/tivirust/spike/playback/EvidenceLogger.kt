package org.tivirust.spike.playback

import android.util.Log
import org.json.JSONObject
import java.io.File
import java.io.FileOutputStream
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger

/**
 * Evidencia JSONL de una ejecución (`tivirust.playback.evidence.v1`).
 *
 * Cada evento se escribe:
 *  1. en logcat con tag [TAG] y prefijo [PREFIX] (`TIVIRUST_EVIDENCE {...}`), y
 *  2. como una línea en `files/runs/<run_id>.jsonl` (recuperable con `run-as` en debug).
 *
 * El `summary` se escribe además en `files/runs/<run_id>.summary.json`.
 * Las escrituras se serializan en un único hilo para no bloquear el hilo principal del
 * reproductor y conservar el orden de los eventos. `finish()` espera a que se vacíe la cola.
 */
internal class EvidenceLogger(private val runId: String, filesDir: File) {
    companion object {
        const val SCHEMA = "tivirust.playback.evidence.v1"
        const val TAG = "TiviRustPlayback"
        const val PREFIX = "TIVIRUST_EVIDENCE "

        // logd trunca/dividde mensajes largos (~4 KB). Mantenemos cada línea muy por debajo;
        // si un evento excediera el límite, en logcat se emite un marcador y el evento completo
        // queda solo en el fichero interno.
        private const val MAX_LOGCAT_CHARS = 3500
        private val RESERVED_KEYS = setOf("schema", "seq", "ts", "run_id", "event")
    }

    private val runsDir = File(filesDir, "runs")
    val jsonlFile = File(runsDir, "$runId.jsonl")
    val summaryFile = File(runsDir, "$runId.summary.json")

    private val seq = AtomicInteger(0)
    private val executor = Executors.newSingleThreadExecutor { runnable ->
        Thread(runnable, "tivirust-evidence").apply { isDaemon = true }
    }

    @Volatile
    private var closed = false
    private var out: FileOutputStream? = null

    init {
        try {
            runsDir.mkdirs()
        } catch (_: Throwable) {
            // se registrará al intentar escribir
        }
    }

    /** Encola un evento; añade schema/seq/ts/run_id/event canónicos si no vienen dados. */
    fun emit(event: JSONObject) {
        if (closed) return
        val payload = JSONObject()
        payload.put("schema", SCHEMA)
        payload.put("seq", seq.incrementAndGet())
        payload.put("ts", event.optLong("ts", System.currentTimeMillis()))
        payload.put("run_id", runId)
        payload.put("event", event.optString("event"))
        val keys = event.keys()
        while (keys.hasNext()) {
            val key = keys.next()
            if (key in RESERVED_KEYS) continue
            payload.put(key, event.get(key))
        }
        val line = payload.toString()
        val logLine: String
        if (line.length <= MAX_LOGCAT_CHARS) {
            logLine = PREFIX + line
        } else {
            val marker = JSONObject()
                .put("schema", SCHEMA)
                .put("seq", payload.optInt("seq"))
                .put("ts", payload.optLong("ts"))
                .put("run_id", runId)
                .put("event", "log_truncated")
                .put("original_event", payload.optString("event"))
                .put("original_chars", line.length)
                .put("note", "evento completo solo en files/runs/$runId.jsonl")
            logLine = PREFIX + marker.toString()
        }
        executor.execute { appendEvent(line, logLine) }
    }

    /** Encola la copia independiente del summary (`<run_id>.summary.json`). Llamar antes de finish(). */
    fun writeSummaryFile(summary: JSONObject) {
        if (closed) return
        val text = summary.toString() + "\n"
        executor.execute {
            try {
                summaryFile.writeText(text, Charsets.UTF_8)
            } catch (t: Throwable) {
                Log.e(TAG, "evidence_summary_write_failed " + t.javaClass.simpleName)
            }
        }
    }

    /** Cierra el fichero y espera (hasta 5 s) a que se escriban todos los eventos encolados. */
    fun finish() {
        if (closed) return
        closed = true
        executor.execute {
            try {
                out?.flush()
                out?.close()
            } catch (_: Throwable) {
                // nada más que hacer al cerrar
            }
            out = null
        }
        executor.shutdown()
        try {
            executor.awaitTermination(5, TimeUnit.SECONDS)
        } catch (_: InterruptedException) {
            Thread.currentThread().interrupt()
        }
    }

    private fun appendEvent(line: String, logLine: String) {
        try {
            if (out == null) out = FileOutputStream(jsonlFile, false)
            out?.write((line + "\n").toByteArray(Charsets.UTF_8))
            out?.flush()
        } catch (t: Throwable) {
            Log.e(TAG, "evidence_file_write_failed " + t.javaClass.simpleName + ": " + t.message)
            try {
                out?.close()
            } catch (_: Throwable) {
            }
            out = null
        }
        try {
            Log.i(TAG, logLine)
        } catch (_: Throwable) {
            // logcat no disponible: el fichero interno sigue siendo la fuente
        }
    }
}
