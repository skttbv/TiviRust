package org.tivirust.spike.playback

import android.app.ActivityManager
import android.content.Context
import android.os.Debug
import android.os.Process
import android.system.Os
import android.system.OsConstants
import java.io.File
import kotlin.math.roundToLong

/** Muestra puntual de memoria y CPU del proceso de la app (sin datos de dispositivo). */
internal data class MemorySample(
    val pssKb: Long,
    val rssKb: Long,
    val javaHeapUsedBytes: Long,
    val javaHeapMaxBytes: Long,
    val nativeHeapAllocatedBytes: Long,
    val cpuSeconds: Double,
)

/**
 * Métricas del propio proceso:
 * - PSS (KB): ActivityManager.getProcessMemoryInfo(pid).totalPss — incluye memoria nativa/gráfica.
 * - RSS (KB): /proc/self/status VmRSS — residente real; ActivityManager no expone RSS total.
 * - Java heap: Runtime.totalMemory() - freeMemory() y maxMemory().
 * - Heap nativo: Debug.getNativeHeapAllocatedSize().
 * - CPU acumulada: utime + stime de /proc/self/stat / CLK_TCK (segundos de CPU del proceso,
 *   sumando todos sus hilos; no es porcentaje).
 */
internal object ProcessMetrics {
    private const val CLK_TCK_FALLBACK = 100.0
    private val clkTck: Double by lazy {
        try {
            val value = Os.sysconf(OsConstants._SC_CLK_TCK).toDouble()
            if (value > 0.0) value else CLK_TCK_FALLBACK
        } catch (_: Throwable) {
            CLK_TCK_FALLBACK
        }
    }

    fun sample(context: Context): MemorySample {
        val runtime = Runtime.getRuntime()
        val javaUsed = (runtime.totalMemory() - runtime.freeMemory()).coerceAtLeast(0L)
        val javaMax = runtime.maxMemory().coerceAtLeast(0L)
        val nativeAllocated = try {
            Debug.getNativeHeapAllocatedSize().coerceAtLeast(0L)
        } catch (_: Throwable) {
            0L
        }
        return MemorySample(
            pssKb = readPssKb(context),
            rssKb = readRssKb(),
            javaHeapUsedBytes = javaUsed,
            javaHeapMaxBytes = javaMax,
            nativeHeapAllocatedBytes = nativeAllocated,
            cpuSeconds = readCpuSeconds(),
        )
    }

    private fun readPssKb(context: Context): Long {
        return try {
            val activityManager = context.getSystemService(Context.ACTIVITY_SERVICE) as? ActivityManager
                ?: return 0L
            val infos = activityManager.getProcessMemoryInfo(intArrayOf(Process.myPid()))
            infos?.firstOrNull()?.totalPss?.toLong() ?: 0L
        } catch (_: Throwable) {
            0L
        }
    }

    private fun readRssKb(): Long {
        return try {
            File("/proc/self/status").useLines { lines ->
                lines.firstOrNull { it.startsWith("VmRSS:") }
                    ?.trim()
                    ?.split(Regex("\\s+"))
                    ?.getOrNull(1)
                    ?.toLongOrNull()
                    ?: 0L
            }
        } catch (_: Throwable) {
            0L
        }
    }

    private fun readCpuSeconds(): Double {
        return try {
            val stat = File("/proc/self/stat").readText()
            val commEnd = stat.lastIndexOf(") ")
            if (commEnd < 0) return 0.0
            // Tras ") ": índice 0 = state (campo 3), 11 = utime (campo 14), 12 = stime (campo 15).
            val fields = stat.substring(commEnd + 2).trim().split(Regex("\\s+"))
            val utime = fields.getOrNull(11)?.toLongOrNull() ?: 0L
            val stime = fields.getOrNull(12)?.toLongOrNull() ?: 0L
            (utime + stime) / clkTck
        } catch (_: Throwable) {
            0.0
        }
    }

    fun round3(value: Double): Double = (value * 1000.0).roundToLong() / 1000.0
}
