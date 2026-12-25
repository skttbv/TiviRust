package org.tivirust.spike.guide

import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

private val ES: Locale = Locale.forLanguageTag("es-ES")

/** Formats a clock time using Spanish locale; 24 h by default, optional 12 h ("6:30 p. m."). */
fun formatTime(ms: Long, hour12: Boolean): String =
    SimpleDateFormat(if (hour12) "h:mm a" else "HH:mm", ES).format(Date(ms))

fun formatRange(startMs: Long, endMs: Long, hour12: Boolean): String =
    "${formatTime(startMs, hour12)}–${formatTime(endMs, hour12)}"

/** Timeline header label: weekday, day, month abbreviation and current time. */
fun formatHeaderDate(ms: Long, hour12: Boolean): String {
    val raw = SimpleDateFormat(if (hour12) "EEE d MMM · h:mm a" else "EEE d MMM · HH:mm", ES).format(Date(ms))
    return raw.replaceFirstChar { if (it.isLowerCase()) it.titlecase(ES) else it.toString() }
}

fun progressOf(program: Program, nowMs: Long): Float {
    val total = (program.endMs - program.startMs).coerceAtLeast(1L)
    return ((nowMs - program.startMs).toFloat() / total.toFloat()).coerceIn(0f, 1f)
}

fun programStateLabel(program: Program, nowMs: Long): String = when {
    nowMs < program.startMs -> "Pendiente"
    nowMs >= program.endMs -> "Finalizado"
    else -> "En emisión"
}

/** 24 h or 12 h, depending on the in-app "Formato de hora" setting. */
fun GuideState.clock(ms: Long): String = formatTime(ms, hour12)

fun GuideState.range(startMs: Long, endMs: Long): String = formatRange(startMs, endMs, hour12)
