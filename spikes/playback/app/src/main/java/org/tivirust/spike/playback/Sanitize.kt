package org.tivirust.spike.playback

import android.net.Uri
import java.util.Locale

/**
 * Política de URLs de la spike: solo datos sintéticos.
 *
 * Se admiten `http(s)://127.0.0.1`, `localhost`, `[::1]` y hosts `.invalid` / `.test`.
 * Cualquier otro host se rechaza antes de crear el reproductor (la app no abre red externa).
 * Se descartan userinfo, query y fragmento; la URL saneada es la que se registra y se reproduce.
 */
internal object UrlPolicy {
    fun sanitize(raw: String?): String? {
        val text = raw?.trim().orEmpty()
        if (text.isEmpty()) return null
        val uri: Uri = try {
            Uri.parse(text)
        } catch (_: Throwable) {
            return null
        }
        val scheme = uri.scheme?.lowercase(Locale.ROOT) ?: return null
        if (scheme != "http" && scheme != "https") return null
        if (!uri.userInfo.isNullOrEmpty()) return null
        val host = uri.host?.lowercase(Locale.ROOT)?.trimEnd('.') ?: return null
        if (!isAllowedHost(host)) return null
        val port = uri.port
        val path = uri.encodedPath?.takeIf { it.isNotEmpty() } ?: "/"
        val authority = if (host.contains(':') && !host.startsWith("[")) "[$host]" else host
        val builder = StringBuilder()
        builder.append(scheme).append("://").append(authority)
        if (port != -1) builder.append(':').append(port)
        builder.append(path)
        return builder.toString()
    }

    fun isAllowedHost(host: String): Boolean {
        val h = host.lowercase(Locale.ROOT).trim('[', ']').trimEnd('.')
        return h == "127.0.0.1" || h == "localhost" || h == "::1" ||
            h.endsWith(".invalid") || h.endsWith(".test")
    }

    fun isHls(sanitizedUrl: String): Boolean {
        val path = try {
            Uri.parse(sanitizedUrl).path
        } catch (_: Throwable) {
            null
        } ?: sanitizedUrl
        return path.lowercase(Locale.ROOT).endsWith(".m3u8")
    }
}

/**
 * Saneado de texto libre para evidencia: URLs solo loopback/.invalid/.test, sin MAC,
 * rutas personales ni valores con pinta de token/credencial; longitud acotada.
 */
internal object Sanitizer {
    private val urlRegex = Regex("""https?://[^\s"'<>]+""")
    private val macRegex = Regex("""(?i)\b(?:[0-9a-f]{2}:){5}[0-9a-f]{2}\b""")
    private val personalPathRegex = Regex("""/(?:Users|home)/[^\s"'<>]+""")
    private val secretRegex =
        Regex("""(?i)\b(token|password|passwd|pwd|secret|authorization|bearer|api[_-]?key)\b\s*[=:]\s*[^\s,;]+""")
    private val whitespaceRegex = Regex("""\s+""")

    fun text(input: String?, maxLen: Int = 500): String {
        if (input == null) return ""
        var value = input
        value = urlRegex.replace(value) { match ->
            val raw = match.value.trimEnd('.', ',', ';', ')', ']', '}')
            UrlPolicy.sanitize(raw) ?: "<url-redacted>"
        }
        value = macRegex.replace(value, "<mac-redacted>")
        value = personalPathRegex.replace(value, "<path-redacted>")
        value = secretRegex.replace(value) { match ->
            match.groupValues[1] + "=<redacted>"
        }
        value = whitespaceRegex.replace(value, " ").trim()
        return if (value.length > maxLen) value.take(maxLen) + "..." else value
    }

    fun compactLabel(input: String?, maxLen: Int = 60): String? {
        val value = input?.trim().orEmpty()
        if (value.isEmpty()) return null
        val clean = whitespaceRegex.replace(value, " ")
        return if (clean.length > maxLen) clean.take(maxLen) + "..." else clean
    }
}
