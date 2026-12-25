package org.tivirust.spike.guide

import android.os.SystemClock
import java.util.Locale
import java.util.Random

enum class GroupKind { FAVORITES, RECENT, ALL, CATEGORY }

data class Group(val id: String, val name: String, val kind: GroupKind)

data class Channel(
    val id: Int,
    val number: Int,
    val name: String,
    val nameLower: String,
    val groupId: String,
    val groupName: String,
    val initial: String,
    val hasEpg: Boolean,
    val programIds: IntArray,
)

data class Program(
    val id: Int,
    val channelId: Int,
    val title: String,
    val description: String,
    val startMs: Long,
    val endMs: Long,
) {
    val durationMin: Int get() = ((endMs - startMs) / 60_000L).toInt()
}

/** Precomputed horizontal cell geometry for one program, in dp relative to the timeline origin. */
data class CellLayout(val programId: Int, val leftDp: Float, val widthDp: Float)

class DemoData(
    val seed: Long,
    val anchorMs: Long,
    val generatedAtMs: Long,
    val generationMs: Long,
    val channels: List<Channel>,
    val programs: Array<Program>,
    val programsByChannel: Array<IntArray>,
    val cellsByChannel: Array<List<CellLayout>>,
    val groups: List<Group>,
    val categoryNames: List<String>,
    val initialFavoriteIds: Set<Int>,
    val recentIds: List<Int>,
    val contentWidthDp: Float,
    val maxEndMs: Long,
    val searchTitlesLower: Array<String>,
) {
    fun channel(id: Int): Channel = channels[id - 1]
    fun program(id: Int): Program = programs[id]
    fun categoryId(index: Int): String = "cat_$index"
    fun categoryIndex(groupId: String): Int = groupId.removePrefix("cat_").toInt()
}

/**
 * Deterministic synthetic data: 3.000 channels and 50.000 programmes generated with a fixed seed
 * (0x54564952555354 = "TVIRUST"), anchored to the device clock truncated to the minute so the guide
 * always opens around "now". Nothing here comes from a real list, provider or EPG.
 *
 * Allocation: 2.820 channels have EPG (180 have none); of the EPG channels, the first 2.060 get 18
 * programmes and the remaining 760 get 17 → 2.060×18 + 760×17 = 50.000 programmes exactly.
 * Channel `i` (1-based) has no EPG when `(i-1) % 50 ∈ {47, 48, 49}`.
 */
object SyntheticData {
    const val SEED = 0x54564952555354L // "TVIRUST"
    const val CHANNEL_COUNT = 3000
    const val PROGRAM_COUNT = 50000
    const val EPG_CHANNEL_COUNT = 2820
    const val CATEGORY_COUNT = 12
    const val CATEGORY_SIZE = 250
    const val EPG_PROGRAMS_LONG = 18
    const val EPG_PROGRAMS_SHORT = 17
    const val EPG_LONG_CHANNELS = 2060
    const val HORIZON_MINUTES = 22 * 60
    const val FAVORITE_MOD = 23
    const val NO_EPG_MOD = 50
    const val NO_EPG_FROM = 47
    const val MAX_TITLE = 5

    val CATEGORY_NAMES = listOf(
        "Cine Demo", "Deportes Demo", "Documentales Demo", "Series Demo", "Infantil Demo",
        "Noticias Demo", "Música Demo", "Cultura Demo", "Viajes Demo", "Cocina Demo",
        "Naturaleza Demo", "Internacional Demo",
    )
    private val CATEGORY_INITIALS = listOf("Ci", "De", "Do", "Se", "In", "No", "Mú", "Cu", "Vi", "Co", "Na", "In")
    val RECENT_IDS = listOf(4, 7, 12, 19, 23, 31, 46, 58, 64, 77, 92, 101)

    // 10 min exists to exercise the 48 dp minimum cell width; the rest fill the 22 h horizon.
    private val DURATIONS_MIN = intArrayOf(10, 15, 30, 45, 60, 90, 120)

    fun generate(nowMs: Long = System.currentTimeMillis()): DemoData {
        val started = SystemClock.uptimeMillis()
        val anchor = Math.floorDiv(nowMs, 60_000L) * 60_000L
        val rng = Random(SEED)

        val groups = ArrayList<Group>(3 + CATEGORY_COUNT)
        groups.add(Group("fav", "Favoritos", GroupKind.FAVORITES))
        groups.add(Group("recent", "Recientes", GroupKind.RECENT))
        groups.add(Group("all", "Todos los canales", GroupKind.ALL))
        for (i in 0 until CATEGORY_COUNT) {
            groups.add(Group("cat_$i", CATEGORY_NAMES[i], GroupKind.CATEGORY))
        }

        val channels = ArrayList<Channel>(CHANNEL_COUNT)
        @Suppress("UNCHECKED_CAST")
        val programs = arrayOfNulls<Program>(PROGRAM_COUNT) as Array<Program>
        val programsByChannel = Array(CHANNEL_COUNT) { IntArray(0) }
        val cellsByChannel = Array(CHANNEL_COUNT) { emptyList<CellLayout>() }
        val titlesLower = Array(PROGRAM_COUNT) { "" }
        val targetEnd = anchor + HORIZON_MINUTES * 60_000L
        var nextProgramId = 0
        var epgSeen = 0
        var contentWidth = 0f
        var maxEnd = anchor

        for (i in 0 until CHANNEL_COUNT) {
            val number = i + 1
            val categoryIdx = i / CATEGORY_SIZE
            val hasEpg = (i % NO_EPG_MOD) < NO_EPG_FROM
            val name = String.format(Locale.ROOT, "Canal Demo %04d", number)
            val groupId = "cat_$categoryIdx"
            if (hasEpg) {
                val count = if (epgSeen < EPG_LONG_CHANNELS) EPG_PROGRAMS_LONG else EPG_PROGRAMS_SHORT
                epgSeen++
                val offsetMin = 5 * (1 + rng.nextInt(18)) // 5..90 minutes before "now"
                var start = anchor - offsetMin * 60_000L
                val ids = IntArray(count)
                val cells = ArrayList<CellLayout>(count)
                var cursorEnd = 0f
                for (k in 0 until count) {
                    var durMin = DURATIONS_MIN[rng.nextInt(DURATIONS_MIN.size)]
                    var end = start + durMin * 60_000L
                    if (k == count - 1 && end < targetEnd) {
                        end = targetEnd
                        durMin = ((end - start) / 60_000L).toInt()
                    }
                    val id = nextProgramId++
                    val title = titleFor(id)
                    programs[id] = Program(id, number, title, descriptionFor(id), start, end)
                    titlesLower[id] = title.lowercase(Locale.ROOT)
                    ids[k] = id
                    if (end > anchor) {
                        val clipStart = maxOf(start, anchor)
                        var left = ((clipStart - anchor).toFloat() / 60_000f) * Geometry.MINUTE_DP
                        if (cells.isNotEmpty()) {
                            // Min-width cells may push the following cells of the same row.
                            val minLeft = cursorEnd + 2f
                            if (left < minLeft) left = minLeft
                        } else {
                            left = 0f
                        }
                        val width = maxOf(Geometry.MIN_CELL_W, ((end - clipStart).toFloat() / 60_000f) * Geometry.MINUTE_DP)
                        cells.add(CellLayout(id, left, width))
                        cursorEnd = left + width
                    }
                    start = end
                }
                programsByChannel[i] = ids
                cellsByChannel[i] = cells
                if (cursorEnd > contentWidth) contentWidth = cursorEnd
                if (start > maxEnd) maxEnd = start
                check(nextProgramId <= PROGRAM_COUNT)
            }
            channels.add(
                Channel(
                    id = number,
                    number = number,
                    name = name,
                    nameLower = name.lowercase(Locale.ROOT),
                    groupId = groupId,
                    groupName = CATEGORY_NAMES[categoryIdx],
                    initial = CATEGORY_INITIALS[categoryIdx],
                    hasEpg = hasEpg,
                    programIds = programsByChannel[i],
                )
            )
        }

        // Total programme count is deterministic: sanity checks fail loudly during development if the
        // generator drifts. They are cheap and run once at startup.
        check(channels.size == CHANNEL_COUNT) { "channel count" }
        check(nextProgramId == PROGRAM_COUNT) { "programme count: $nextProgramId" }
        check(epgSeen == EPG_CHANNEL_COUNT) { "epg channel count: $epgSeen" }

        val favorites = (1..CHANNEL_COUNT).filter { it % FAVORITE_MOD == 0 }.toSet()
        val generationMs = SystemClock.uptimeMillis() - started
        return DemoData(
            seed = SEED,
            anchorMs = anchor,
            generatedAtMs = nowMs,
            generationMs = generationMs,
            channels = channels,
            programs = programs,
            programsByChannel = programsByChannel,
            cellsByChannel = cellsByChannel,
            groups = groups,
            categoryNames = CATEGORY_NAMES,
            initialFavoriteIds = favorites,
            recentIds = RECENT_IDS,
            contentWidthDp = maxOf(contentWidth, 600f),
            maxEndMs = maxEnd,
            searchTitlesLower = titlesLower,
        )
    }

    private fun titleFor(id: Int): String {
        val base = String.format(Locale.ROOT, "Programa de ejemplo %05d", id)
        return when {
            id % 11 == 0 -> "$base — Maratón especial con entrevistas, análisis y resumen de la jornada"
            id % 7 == 0 -> "$base · Edición especial"
            id % 5 == 0 -> "$base (reposición)"
            else -> base
        }
    }

    private fun descriptionFor(id: Int): String {
        val base = String.format(
            Locale.ROOT,
            "Descripción sintética del programa de ejemplo %05d. Contenido inventado para el spike de interfaz: no corresponde a ningún canal ni emisión real.",
            id,
        )
        return if (id % 3 == 0) {
            base + " Incluye una charla inventada con el equipo de producción, un recorrido por los decorados y una ronda de preguntas del público simulado. Todos los nombres, personas y situaciones son ficticios."
        } else {
            base
        }
    }
}
