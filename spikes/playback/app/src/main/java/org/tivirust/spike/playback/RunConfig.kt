package org.tivirust.spike.playback

import android.content.Intent
import java.util.Locale

/**
 * Contrato de extras del intent de [PlaybackActivity], ya normalizado.
 *
 * Obligatorios (en la práctica): `scenario` y `url`. Si faltan, la ejecución no crashea:
 * emite `run_start` + `error` + `summary` con resultado `ERROR`.
 *
 * Opcionales: `run_id`, `duration_ms`, `loop`, `audio_lang`, `text_lang`, `text_enabled`,
 * `heartbeat_ms`, `notes` y `subtitle_url` (extensión documentada para sidecars de S10).
 */
internal data class RunConfig(
    val scenario: String,
    val rawUrl: String?,
    val runId: String,
    val durationMs: Long,
    val loop: Boolean,
    val audioLang: String?,
    val textLang: String?,
    val textEnabled: Boolean,
    val heartbeatMs: Long,
    val notes: String?,
    val subtitleUrl: String?,
) {
    companion object {
        const val DEFAULT_DURATION_MS = 30_000L
        const val MIN_DURATION_MS = 1_000L
        const val MAX_DURATION_MS = 86_400_000L
        const val DEFAULT_HEARTBEAT_SMOKE_MS = 5_000L
        const val DEFAULT_HEARTBEAT_SOAK_MS = 30_000L
        const val SOAK_THRESHOLD_MS = 120_000L
        const val DEFAULT_HEARTBEAT_EXTRA_KEY = "heartbeat_ms"
        const val SUBTITLE_URL_EXTRA_KEY = "subtitle_url"

        fun fromIntent(intent: Intent): RunConfig {
            val scenario = sanitizeToken(intent.getStringExtra("scenario"), 40) ?: "UNKNOWN"
            val rawUrl = intent.getStringExtra("url")?.trim()?.takeIf { it.isNotEmpty() }
            val runId = sanitizeRunId(intent.getStringExtra("run_id"))
                ?: ("run-" + System.currentTimeMillis())
            val requestedDuration = longExtra(intent, "duration_ms", DEFAULT_DURATION_MS)
            val durationMs = if (requestedDuration <= 0L) {
                DEFAULT_DURATION_MS
            } else {
                requestedDuration.coerceIn(MIN_DURATION_MS, MAX_DURATION_MS)
            }
            val loop = boolExtra(intent, "loop", false)
            val audioLang = normalizeLang(intent.getStringExtra("audio_lang"))
            val textLang = normalizeLang(intent.getStringExtra("text_lang"))
            val textEnabled = boolExtra(intent, "text_enabled", true)
            val defaultHeartbeatMs =
                if (durationMs <= SOAK_THRESHOLD_MS) DEFAULT_HEARTBEAT_SMOKE_MS else DEFAULT_HEARTBEAT_SOAK_MS
            val requestedHeartbeat = longExtra(intent, DEFAULT_HEARTBEAT_EXTRA_KEY, defaultHeartbeatMs)
            val heartbeatMs = if (requestedHeartbeat < 500L) {
                defaultHeartbeatMs
            } else {
                requestedHeartbeat.coerceAtMost(300_000L)
            }
            val notes = intent.getStringExtra("notes")
                ?.let { Sanitizer.text(it, 240) }
                ?.takeIf { it.isNotEmpty() }
            val subtitleUrl = intent.getStringExtra(SUBTITLE_URL_EXTRA_KEY)
                ?.trim()
                ?.takeIf { it.isNotEmpty() }

            return RunConfig(
                scenario = scenario,
                rawUrl = rawUrl,
                runId = runId,
                durationMs = durationMs,
                loop = loop,
                audioLang = audioLang,
                textLang = textLang,
                textEnabled = textEnabled,
                heartbeatMs = heartbeatMs,
                notes = notes,
                subtitleUrl = subtitleUrl,
            )
        }

        /** run_id seguro para nombre de fichero: [A-Za-z0-9._-], sin `..`, máx. 80. */
        internal fun sanitizeRunId(raw: String?): String? {
            val base = raw?.trim().orEmpty()
            if (base.isEmpty()) return null
            val clean = base
                .replace(Regex("[^A-Za-z0-9._-]"), "_")
                .replace("..", "_")
                .trim('.', '_', '-')
                .take(80)
            return clean.ifEmpty { null }
        }

        private fun sanitizeToken(raw: String?, max: Int): String? {
            val value = raw?.trim().orEmpty()
            if (value.isEmpty()) return null
            val clean = value.replace(Regex("[^A-Za-z0-9._-]"), "_").take(max)
            return clean.ifEmpty { null }
        }

        private fun normalizeLang(raw: String?): String? {
            val value = raw?.trim()?.lowercase(Locale.ROOT).orEmpty()
            if (value.isEmpty() || value == "null" || value == "none" || value == "auto" || value == "default") {
                return null
            }
            return value.take(16)
        }

        @Suppress("DEPRECATION")
        private fun extraValue(intent: Intent, key: String): Any? {
            val extras = intent.extras ?: return null
            if (!extras.containsKey(key)) return null
            return try {
                extras.get(key)
            } catch (_: Throwable) {
                null
            }
        }

        /** Acepta `--el` (long), `--es` (string numérica) o número; si no, el valor por defecto. */
        private fun longExtra(intent: Intent, key: String, default: Long): Long {
            return when (val value = extraValue(intent, key)) {
                is Number -> value.toLong()
                is String -> value.trim().toLongOrNull() ?: default
                is Boolean -> if (value) 1L else 0L
                else -> default
            }
        }

        /** Acepta `--ez` (boolean) o `--es true|false`; si no, el valor por defecto. */
        private fun boolExtra(intent: Intent, key: String, default: Boolean): Boolean {
            return when (val value = extraValue(intent, key)) {
                is Boolean -> value
                is String -> when (value.trim().lowercase(Locale.ROOT)) {
                    "true", "1", "yes", "on" -> true
                    "false", "0", "no", "off" -> false
                    else -> default
                }
                is Number -> value.toInt() != 0
                else -> default
            }
        }
    }
}
