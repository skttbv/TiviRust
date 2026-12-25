package org.tivirust.spike.guide

import android.util.Log
import android.view.KeyEvent
import androidx.compose.foundation.ScrollState
import androidx.compose.foundation.gestures.scrollBy
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch
import java.util.Locale

enum class Screen { GUIDE, SEARCH, SOURCES }

enum class Overlay { SETTINGS, DETAIL, LICENSES }

enum class RailSlot(val label: String) { SEARCH("Buscar"), GUIDE("Guía"), SOURCES("Fuentes"), SETTINGS("Ajustes") }

enum class Dir { UP, DOWN, LEFT, RIGHT }

/**
 * Logical focus target. The prototype owns the D-pad focus model instead of relying on Compose
 * focus traversal, so every zone transition and every overlay restore is explicit and testable.
 */
sealed interface Focus {
    data class Rail(val slot: RailSlot) : Focus
    data class Group(val groupId: String) : Focus
    data class Channel(val channelId: Int) : Focus
    data class Cell(val channelId: Int, val programId: Int) : Focus
    data class SettingsRow(val rowId: String) : Focus
    data class DetailAction(val actionId: String) : Focus
    data class SourceRow(val sourceId: String) : Focus
    data class SearchResult(val resultId: String) : Focus
    data object SearchField : Focus
    data object LicensesBody : Focus
}

data class KeyResult(val handled: Boolean, val changed: Boolean, val key: String)

data class ToastMsg(val id: Long, val text: String)

sealed interface SearchRow {
    data class Header(val title: String, val count: Int) : SearchRow
    data class ChannelRow(val channel: Channel) : SearchRow
    data class ProgramRow(val program: Program) : SearchRow
    data class Note(val text: String) : SearchRow
}

object SettingsRows {
    const val MARGINS = "margins"
    const val MOTION = "motion"
    const val HOUR = "hour"
    const val SHOW_NO_EPG = "no_epg"
    const val PREVIEW = "preview"
    const val LICENSES = "licenses"
    const val VERSION = "version"
    val FOCUSABLE = listOf(MARGINS, MOTION, HOUR, SHOW_NO_EPG, PREVIEW, LICENSES)
}

object DetailActionIds {
    const val WATCH = "watch"
    const val FAVORITE = "favorite"
    const val CLOSE = "close"
    val ALL = listOf(WATCH, FAVORITE, CLOSE)
}

const val DEMO_SOURCE_ID = "demo"
const val SEARCH_LIMIT = 30
const val INITIAL_CURRENT_CHANNEL = 4

/**
 * Session state + navigation controller for the spike. UI reads Compose state from here; key events
 * are routed by MainActivity to [onKeyDown] / [onCenter] / [onMenu] / [onLongPress] / [handleBack].
 */
class GuideState(
    val data: DemoData,
    val density: Float,
) {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)
    private var toastSeq = 0L

    // ---- session settings (in-memory only; the spike does not persist them) -------------------
    var marginsWide by mutableStateOf(false)
        private set
    var reduceMotion by mutableStateOf(false)
        private set
    var hour12 by mutableStateOf(false)
        private set
    var showNoEpg by mutableStateOf(true)
        private set
    var previewEnabled by mutableStateOf(true)
        private set

    // ---- navigation ----------------------------------------------------------------------------
    var screen by mutableStateOf(Screen.GUIDE)
        private set
    var overlay by mutableStateOf<Overlay?>(null)
        private set

    private val startFocus: Focus = focusForChannelAt(INITIAL_CURRENT_CHANNEL, data.anchorMs)

    var focus by mutableStateOf(startFocus)
        private set
    /** Last focus in the guide grid (Channel or Cell). Rail "Guía" and Back from rail/groups restore it. */
    var guideGridFocus by mutableStateOf(startFocus)
        private set
    var overlayReturnFocus: Focus? = null
        private set

    var activeGroupId by mutableStateOf("all")
        private set
    var currentChannelId by mutableStateOf(INITIAL_CURRENT_CHANNEL)
        private set
    var favorites by mutableStateOf(data.initialFavoriteIds)
        private set
    var anchorMs by mutableStateOf(data.anchorMs)
        private set
    var nowMs by mutableStateOf(data.anchorMs)
        private set
    var lastInfoChannelId by mutableStateOf(INITIAL_CURRENT_CHANNEL)
        private set
    private var lastGridRowIndex = INITIAL_CURRENT_CHANNEL - 1

    // ---- search --------------------------------------------------------------------------------
    var query by mutableStateOf("Canal Demo 00")
        private set
    var searchRows by mutableStateOf<List<SearchRow>>(emptyList())
        private set
    var imeRequestTick by mutableStateOf(0)
        private set

    // ---- detail --------------------------------------------------------------------------------
    var detailChannelId by mutableStateOf<Int?>(null)
        private set
    var detailProgramId by mutableStateOf<Int?>(null)
        private set

    // ---- misc UI signals -----------------------------------------------------------------------
    var toastMsg by mutableStateOf<ToastMsg?>(null)
        private set
    var channelListResetTick by mutableStateOf(0)
        private set
    var timelineResetTick by mutableStateOf(0)
        private set
    val licensesScroll = ScrollState(0)

    init {
        rebuildSearch()
        Log.i(SPIKE_TAG, "focus=${focusLabel()} screen=${screen.name} overlay=none")
    }

    // ---- clock ---------------------------------------------------------------------------------
    fun updateNow(now: Long) {
        if (now > nowMs) nowMs = now
    }

    private fun effectiveAnchor(): Long = maxOf(anchorMs, nowMs)

    // ---- data helpers --------------------------------------------------------------------------
    fun visibleChannels(groupId: String = activeGroupId): List<Channel> {
        val all = data.channels
        val out = ArrayList<Channel>()
        when (groupId) {
            "fav" -> for (c in all) if (c.id in favorites && (showNoEpg || c.hasEpg)) out.add(c)
            "recent" -> for (id in data.recentIds) {
                val c = data.channel(id)
                if (showNoEpg || c.hasEpg) out.add(c)
            }
            "all" -> for (c in all) if (showNoEpg || c.hasEpg) out.add(c)
            else -> {
                val start = data.categoryIndex(groupId) * SyntheticData.CATEGORY_SIZE
                for (i in start until start + SyntheticData.CATEGORY_SIZE) {
                    val c = all[i]
                    if (showNoEpg || c.hasEpg) out.add(c)
                }
            }
        }
        return out
    }

    fun groupCount(groupId: String): Int = visibleChannels(groupId).size

    fun programAt(channelId: Int, t: Long): Program? {
        val ch = data.channel(channelId)
        for (pid in ch.programIds) {
            val p = data.programs[pid]
            if (t >= p.startMs && t < p.endMs) return p
        }
        return null
    }

    private fun firstProgramEndingAfter(channelId: Int, t: Long): Program? {
        for (pid in data.channel(channelId).programIds) {
            val p = data.programs[pid]
            if (p.endMs > t) return p
        }
        return null
    }

    fun focusForChannelAt(channelId: Int, t: Long): Focus {
        val ch = data.channel(channelId)
        if (!ch.hasEpg) return Focus.Channel(channelId)
        val p = programAt(channelId, t) ?: firstProgramEndingAfter(channelId, t) ?: return Focus.Channel(channelId)
        return Focus.Cell(channelId, p.id)
    }

    fun nextProgram(channelId: Int, programId: Int): Program? {
        val ids = data.channel(channelId).programIds
        val idx = ids.indexOfFirst { it == programId }
        if (idx < 0 || idx >= ids.lastIndex) return null
        return data.programs[ids[idx + 1]]
    }

    fun detailChannel(): Channel? = detailChannelId?.let { data.channel(it) }

    fun detailProgram(): Program? = detailProgramId?.let { data.program(it) }

    fun isDetailChannelFavorite(): Boolean = detailChannelId?.let { it in favorites } == true

    fun settingValue(id: String): String = when (id) {
        SettingsRows.MARGINS -> if (marginsWide) "Amplios" else "Normal"
        SettingsRows.MOTION -> if (reduceMotion) "Activado" else "Desactivado"
        SettingsRows.HOUR -> if (hour12) "12 h" else "24 h"
        SettingsRows.SHOW_NO_EPG -> if (showNoEpg) "Activado" else "Desactivado"
        SettingsRows.PREVIEW -> if (previewEnabled) "Activado" else "Desactivado"
        else -> ""
    }

    fun focusLabel(f: Focus = focus): String = when (f) {
        is Focus.Rail -> "rail:${f.slot.name.lowercase(Locale.ROOT)}"
        is Focus.Group -> "group_${f.groupId}"
        is Focus.Channel -> "channel_${f.channelId}"
        is Focus.Cell -> "cell_${f.channelId}_${f.programId}"
        is Focus.SettingsRow -> "setting_${f.rowId}"
        is Focus.DetailAction -> "detail_${f.actionId}"
        is Focus.SourceRow -> "source_${f.sourceId}"
        is Focus.SearchResult -> "result_${f.resultId.replace(':', '_')}"
        Focus.SearchField -> "search_field"
        Focus.LicensesBody -> "licenses_body"
    }

    // ---- focus plumbing ------------------------------------------------------------------------
    private fun logFocus() {
        Log.i(SPIKE_TAG, "focus=${focusLabel()} screen=${screen.name} overlay=${overlay?.name ?: "none"}")
    }

    private fun setRawFocus(new: Focus) {
        if (new == focus) return
        focus = new
        logFocus()
    }

    private fun applyGuideFocus(new: Focus) {
        if (new != focus) {
            focus = new
            logFocus()
        }
        when (new) {
            is Focus.Channel -> {
                guideGridFocus = new
                registerGrid(new.channelId)
            }
            is Focus.Cell -> {
                guideGridFocus = new
                registerGrid(new.channelId)
                anchorMs = maxOf(nowMs, data.program(new.programId).startMs)
            }
            else -> Unit
        }
    }

    /** Single entry point: route to guide memory or raw focus depending on current context. */
    private fun applyFocus(new: Focus) {
        if (screen == Screen.GUIDE && overlay == null) applyGuideFocus(new) else setRawFocus(new)
    }

    private fun registerGrid(channelId: Int) {
        lastInfoChannelId = channelId
        val idx = visibleChannels().indexOfFirst { it.id == channelId }
        if (idx >= 0) lastGridRowIndex = idx
    }

    // ---- toasts --------------------------------------------------------------------------------
    private fun showToast(text: String) {
        toastMsg = ToastMsg(++toastSeq, text)
    }

    fun clearToast(id: Long) {
        if (toastMsg?.id == id) toastMsg = null
    }

    // ---- key entry points ----------------------------------------------------------------------
    fun onKeyDown(keyCode: Int): KeyResult {
        val key = when (keyCode) {
            KeyEvent.KEYCODE_DPAD_UP -> "DPAD_UP"
            KeyEvent.KEYCODE_DPAD_DOWN -> "DPAD_DOWN"
            KeyEvent.KEYCODE_DPAD_LEFT -> "DPAD_LEFT"
            KeyEvent.KEYCODE_DPAD_RIGHT -> "DPAD_RIGHT"
            else -> return KeyResult(false, false, "UNKNOWN")
        }
        val dir = when (keyCode) {
            KeyEvent.KEYCODE_DPAD_UP -> Dir.UP
            KeyEvent.KEYCODE_DPAD_DOWN -> Dir.DOWN
            KeyEvent.KEYCODE_DPAD_LEFT -> Dir.LEFT
            else -> Dir.RIGHT
        }
        val changed = navigate(dir)
        return KeyResult(true, changed, key)
    }

    private fun navigate(dir: Dir): Boolean = when (val f = focus) {
        is Focus.Rail -> railNavigate(f.slot, dir)
        is Focus.Group -> groupNavigate(f.groupId, dir)
        is Focus.Channel -> channelNavigate(f, dir)
        is Focus.Cell -> cellNavigate(f, dir)
        is Focus.SettingsRow -> settingsNavigate(f.rowId, dir)
        is Focus.DetailAction -> detailNavigate(f.actionId, dir)
        is Focus.SearchResult -> searchResultNavigate(f, dir)
        Focus.SearchField -> searchFieldNavigate(dir)
        is Focus.SourceRow -> sourceNavigate(dir)
        Focus.LicensesBody -> licensesNavigate(dir)
    }

    private fun railNavigate(slot: RailSlot, dir: Dir): Boolean {
        val slots = RailSlot.entries
        return when (dir) {
            Dir.UP -> if (slot.ordinal > 0) {
                applyFocus(Focus.Rail(slots[slot.ordinal - 1]))
                true
            } else false
            Dir.DOWN -> if (slot.ordinal < slots.lastIndex) {
                applyFocus(Focus.Rail(slots[slot.ordinal + 1]))
                true
            } else false
            Dir.LEFT -> false
            Dir.RIGHT -> when (screen) {
                Screen.GUIDE -> {
                    val vis = visibleChannels()
                    if (vis.isEmpty()) false else {
                        applyFocus(Focus.Group(activeGroupId))
                        true
                    }
                }
                Screen.SEARCH -> {
                    applyFocus(Focus.SearchField)
                    true
                }
                Screen.SOURCES -> {
                    applyFocus(Focus.SourceRow(DEMO_SOURCE_ID))
                    true
                }
            }
        }
    }

    private fun groupNavigate(groupId: String, dir: Dir): Boolean {
        val idx = data.groups.indexOfFirst { it.id == groupId }
        return when (dir) {
            Dir.UP -> if (idx > 0) {
                applyFocus(Focus.Group(data.groups[idx - 1].id))
                true
            } else false
            Dir.DOWN -> if (idx in 0 until data.groups.lastIndex) {
                applyFocus(Focus.Group(data.groups[idx + 1].id))
                true
            } else false
            Dir.LEFT -> {
                applyFocus(Focus.Rail(RailSlot.GUIDE))
                true
            }
            Dir.RIGHT -> {
                val vis = visibleChannels()
                if (vis.isEmpty()) false else {
                    // "Fila actual": the last channel row the user was on (top row after selecting a group).
                    val cur = vis.indexOfFirst { it.id == lastInfoChannelId }
                    val target = vis[if (cur >= 0) cur else 0]
                    applyFocus(Focus.Channel(target.id))
                    true
                }
            }
        }
    }

    private fun channelNavigate(f: Focus.Channel, dir: Dir): Boolean {
        val vis = visibleChannels()
        val idx = vis.indexOfFirst { it.id == f.channelId }
        if (idx < 0) return false
        return when (dir) {
            Dir.LEFT -> {
                applyFocus(Focus.Group(activeGroupId))
                true
            }
            Dir.RIGHT -> {
                if (!data.channel(f.channelId).hasEpg) false else {
                    val target = focusForChannelAt(f.channelId, effectiveAnchor())
                    if (target is Focus.Cell) {
                        applyFocus(target)
                        true
                    } else false
                }
            }
            Dir.UP -> if (idx > 0) {
                applyFocus(Focus.Channel(vis[idx - 1].id))
                true
            } else false
            Dir.DOWN -> if (idx < vis.lastIndex) {
                applyFocus(Focus.Channel(vis[idx + 1].id))
                true
            } else false
        }
    }

    private fun cellNavigate(f: Focus.Cell, dir: Dir): Boolean {
        val cells = data.cellsByChannel[f.channelId - 1]
        val ci = cells.indexOfFirst { it.programId == f.programId }
        val vis = visibleChannels()
        val row = vis.indexOfFirst { it.id == f.channelId }
        if (ci < 0 || row < 0) return false
        val anchor = effectiveAnchor()
        return when (dir) {
            Dir.LEFT -> {
                if (ci == 0) applyFocus(Focus.Channel(f.channelId)) else applyFocus(Focus.Cell(f.channelId, cells[ci - 1].programId))
                true
            }
            Dir.RIGHT -> if (ci < cells.lastIndex) {
                applyFocus(Focus.Cell(f.channelId, cells[ci + 1].programId))
                true
            } else false
            Dir.UP -> if (row > 0) {
                applyFocus(focusForChannelAt(vis[row - 1].id, anchor))
                true
            } else false
            Dir.DOWN -> if (row < vis.lastIndex) {
                applyFocus(focusForChannelAt(vis[row + 1].id, anchor))
                true
            } else false
        }
    }

    private fun settingsNavigate(rowId: String, dir: Dir): Boolean {
        val rows = SettingsRows.FOCUSABLE
        val idx = rows.indexOf(rowId)
        if (idx < 0) return false
        return when (dir) {
            Dir.UP -> if (idx > 0) {
                applyFocus(Focus.SettingsRow(rows[idx - 1]))
                true
            } else false
            Dir.DOWN -> if (idx < rows.lastIndex) {
                applyFocus(Focus.SettingsRow(rows[idx + 1]))
                true
            } else false
            Dir.LEFT -> changeSetting(rowId, -1)
            Dir.RIGHT -> changeSetting(rowId, 1)
        }
    }

    private fun changeSetting(rowId: String, direction: Int): Boolean {
        return when (rowId) {
            SettingsRows.MARGINS -> {
                marginsWide = !marginsWide
                val v = settingValue(rowId)
                Log.i(SPIKE_TAG, "setting margins=${if (marginsWide) "wide" else "normal"}")
                showToast("Márgenes de pantalla: $v")
                true
            }
            SettingsRows.MOTION -> {
                reduceMotion = !reduceMotion
                val v = settingValue(rowId)
                Log.i(SPIKE_TAG, "setting reduceMotion=${if (reduceMotion) "on" else "off"}")
                showToast("Reducir movimiento: $v")
                true
            }
            SettingsRows.HOUR -> {
                hour12 = !hour12
                val v = settingValue(rowId)
                Log.i(SPIKE_TAG, "setting hourFormat=${if (hour12) "12h" else "24h"}")
                showToast("Formato de hora: $v")
                true
            }
            SettingsRows.SHOW_NO_EPG -> {
                showNoEpg = !showNoEpg
                val v = settingValue(rowId)
                Log.i(SPIKE_TAG, "setting showNoEpg=${if (showNoEpg) "on" else "off"}")
                showToast("Mostrar canales sin guía: $v")
                true
            }
            SettingsRows.PREVIEW -> {
                previewEnabled = !previewEnabled
                val v = settingValue(rowId)
                Log.i(SPIKE_TAG, "setting preview=${if (previewEnabled) "on" else "off"}")
                showToast("Preview en la guía: $v")
                true
            }
            SettingsRows.LICENSES -> if (direction == 0) {
                scope.launch { licensesScroll.scrollTo(0) }
                overlay = Overlay.LICENSES
                applyFocus(Focus.LicensesBody)
                Log.i(SPIKE_TAG, "overlay=LICENSES")
                true
            } else false
            else -> false
        }
    }

    private fun detailNavigate(actionId: String, dir: Dir): Boolean {
        val idx = DetailActionIds.ALL.indexOf(actionId)
        if (idx < 0) return false
        return when (dir) {
            Dir.UP, Dir.LEFT -> if (idx > 0) {
                applyFocus(Focus.DetailAction(DetailActionIds.ALL[idx - 1]))
                true
            } else false
            Dir.DOWN, Dir.RIGHT -> if (idx < DetailActionIds.ALL.lastIndex) {
                applyFocus(Focus.DetailAction(DetailActionIds.ALL[idx + 1]))
                true
            } else false
        }
    }

    private fun searchFieldNavigate(dir: Dir): Boolean = when (dir) {
        Dir.DOWN -> {
            val first = firstSearchResult()
            if (first != null) {
                applyFocus(Focus.SearchResult(first))
                true
            } else false
        }
        Dir.LEFT -> {
            applyFocus(Focus.Rail(RailSlot.SEARCH))
            true
        }
        else -> false
    }

    private fun searchResultNavigate(f: Focus.SearchResult, dir: Dir): Boolean {
        val ids = searchResultIds()
        val idx = ids.indexOf(f.resultId)
        return when (dir) {
            Dir.LEFT -> {
                applyFocus(Focus.SearchField)
                true
            }
            Dir.UP -> {
                if (idx <= 0) applyFocus(Focus.SearchField) else applyFocus(Focus.SearchResult(ids[idx - 1]))
                true
            }
            Dir.DOWN -> if (idx in 0 until ids.lastIndex) {
                applyFocus(Focus.SearchResult(ids[idx + 1]))
                true
            } else false
            Dir.RIGHT -> false
        }
    }

    private fun sourceNavigate(dir: Dir): Boolean = when (dir) {
        Dir.LEFT -> {
            applyFocus(Focus.Rail(RailSlot.SOURCES))
            true
        }
        else -> false
    }

    private fun licensesNavigate(dir: Dir): Boolean = when (dir) {
        Dir.UP -> if (licensesScroll.canScrollBackward) {
            scope.launch { licensesScroll.scrollBy(-40f * density) }
            true
        } else false
        Dir.DOWN -> if (licensesScroll.canScrollForward) {
            scope.launch { licensesScroll.scrollBy(40f * density) }
            true
        } else false
        else -> false
    }

    // ---- centre (OK) ---------------------------------------------------------------------------
    fun onCenter(): KeyResult {
        var handled = true
        val changed = when (overlay) {
            Overlay.SETTINGS -> {
                val row = (focus as? Focus.SettingsRow)?.rowId
                if (row == null) {
                    handled = false
                    false
                } else changeSetting(row, 0)
            }
            Overlay.DETAIL -> {
                val act = (focus as? Focus.DetailAction)?.actionId
                if (act == null) {
                    handled = false
                    false
                } else activateDetailAction(act)
            }
            Overlay.LICENSES -> {
                handled = false
                false
            }
            null -> when (screen) {
                Screen.GUIDE -> when (val f = focus) {
                    is Focus.Rail -> activateRail(f.slot)
                    is Focus.Group -> {
                        selectGroup(f.groupId)
                        true
                    }
                    is Focus.Channel -> {
                        tune(f.channelId, programAt(f.channelId, nowMs))
                        true
                    }
                    is Focus.Cell -> {
                        tune(f.channelId, data.program(f.programId))
                        true
                    }
                    else -> {
                        handled = false
                        false
                    }
                }
                Screen.SEARCH -> when (val f = focus) {
                    Focus.SearchField -> {
                        imeRequestTick++
                        true
                    }
                    is Focus.SearchResult -> activateSearchResult(f.resultId)
                    is Focus.Rail -> activateRail(f.slot)
                    else -> {
                        handled = false
                        false
                    }
                }
                Screen.SOURCES -> when (val f = focus) {
                    is Focus.SourceRow -> {
                        showToast("Lista demo sintética · solo lectura en el spike")
                        true
                    }
                    is Focus.Rail -> activateRail(f.slot)
                    else -> {
                        handled = false
                        false
                    }
                }
            }
        }
        return KeyResult(handled, changed, "OK")
    }

    private fun activateRail(slot: RailSlot): Boolean {
        when (slot) {
            RailSlot.SEARCH -> {
                screen = Screen.SEARCH
                applyFocus(Focus.SearchField)
            }
            RailSlot.GUIDE -> {
                screen = Screen.GUIDE
                applyFocus(sanitizeGuideFocus(guideGridFocus))
            }
            RailSlot.SOURCES -> {
                screen = Screen.SOURCES
                applyFocus(Focus.SourceRow(DEMO_SOURCE_ID))
            }
            RailSlot.SETTINGS -> openSettings()
        }
        return true
    }

    private fun openSettings() {
        overlayReturnFocus = focus
        overlay = Overlay.SETTINGS
        applyFocus(Focus.SettingsRow(SettingsRows.MARGINS))
        Log.i(SPIKE_TAG, "overlay=SETTINGS return=${overlayReturnFocus?.let { focusLabel(it) }}")
    }

    private fun selectGroup(groupId: String) {
        if (data.groups.none { it.id == groupId }) return
        activeGroupId = groupId
        anchorMs = nowMs
        val vis = visibleChannels(groupId)
        lastGridRowIndex = 0
        if (vis.isNotEmpty()) {
            applyFocus(focusForChannelAt(vis[0].id, nowMs))
        }
        channelListResetTick++
        timelineResetTick++
        Log.i(SPIKE_TAG, "group=$groupId visible=${vis.size} focus=${focusLabel()}")
    }

    private fun activateSearchResult(resultId: String): Boolean {
        return when {
            resultId.startsWith("c:") -> {
                val chId = resultId.substring(2).toIntOrNull() ?: return false
                tune(chId, programAt(chId, nowMs))
                true
            }
            resultId.startsWith("p:") -> {
                val pid = resultId.substring(2).toIntOrNull() ?: return false
                val p = data.program(pid)
                openDetail(Focus.SearchResult(resultId), p.channelId, p.id)
            }
            else -> false
        }
    }

    private fun activateDetailAction(actionId: String): Boolean {
        when (actionId) {
            DetailActionIds.WATCH -> {
                val ch = detailChannelId ?: return false
                val prog = detailProgramId?.let { data.program(it) } ?: programAt(ch, nowMs)
                overlay = null
                restoreAfterOverlay()
                tune(ch, prog)
                return true
            }
            DetailActionIds.FAVORITE -> {
                val ch = detailChannelId ?: return false
                toggleFavorite(ch)
                return true
            }
            DetailActionIds.CLOSE -> {
                overlay = null
                restoreAfterOverlay()
                return true
            }
            else -> return false
        }
    }

    private fun tune(channelId: Int, program: Program?) {
        val ch = data.channel(channelId)
        currentChannelId = channelId
        val title = program?.title ?: "Sin información de programa"
        showToast("${ch.name} · $title · sintonizado (sin vídeo en el spike)")
        Log.i(SPIKE_TAG, "tune channel=$channelId program=${program?.id ?: -1}")
    }

    private fun toggleFavorite(channelId: Int) {
        val was = channelId in favorites
        favorites = if (was) favorites - channelId else favorites + channelId
        val name = data.channel(channelId).name
        showToast(if (was) "$name · quitado de favoritos" else "$name · añadido a favoritos")
        Log.i(SPIKE_TAG, "favorite channel=$channelId now=${!was}")
    }

    // ---- menu / long-press / detail ------------------------------------------------------------
    fun onMenu(): Boolean {
        if (overlay != null) return false
        return openDetailFromFocus()
    }

    fun onLongPress(): Boolean {
        if (overlay != null) return false
        return openDetailFromFocus()
    }

    private fun openDetailFromFocus(): Boolean {
        val f = focus
        var ch: Int? = null
        var pid: Int? = null
        when (f) {
            is Focus.Cell -> {
                ch = f.channelId
                pid = f.programId
            }
            is Focus.Channel -> {
                ch = f.channelId
                pid = programAt(f.channelId, nowMs)?.id
            }
            is Focus.SearchResult -> {
                if (f.resultId.startsWith("p:")) {
                    val p = data.program(f.resultId.substring(2).toInt())
                    ch = p.channelId
                    pid = p.id
                } else if (f.resultId.startsWith("c:")) {
                    val id = f.resultId.substring(2).toInt()
                    ch = id
                    pid = programAt(id, nowMs)?.id
                }
            }
            else -> Unit
        }
        val channelId = ch ?: return false
        return openDetail(f, channelId, pid)
    }

    private fun openDetail(returnFocus: Focus, channelId: Int, programId: Int?): Boolean {
        overlayReturnFocus = returnFocus
        detailChannelId = channelId
        detailProgramId = programId
        overlay = Overlay.DETAIL
        applyFocus(Focus.DetailAction(DetailActionIds.WATCH))
        Log.i(
            SPIKE_TAG,
            "overlay=DETAIL channel=$channelId program=${programId ?: -1} return=${focusLabel(returnFocus)}",
        )
        return true
    }

    private fun restoreAfterOverlay() {
        val requested = overlayReturnFocus ?: guideGridFocus
        overlayReturnFocus = null
        val resolved = if (screen == Screen.GUIDE) sanitizeGuideFocus(requested) else sanitizeRawFocus(requested)
        applyFocus(resolved)
        Log.i(SPIKE_TAG, "overlay=none focus=${focusLabel(resolved)}")
    }

    private fun sanitizeGuideFocus(f: Focus): Focus {
        val vis = visibleChannels()
        return when (f) {
            is Focus.Rail -> f
            is Focus.Group -> if (data.groups.any { it.id == f.groupId }) f else Focus.Group(activeGroupId)
            is Focus.Channel -> if (vis.any { it.id == f.channelId }) f else fallbackGridFocus(vis)
            is Focus.Cell -> when {
                vis.none { it.id == f.channelId } -> fallbackGridFocus(vis)
                data.channel(f.channelId).programIds.none { it == f.programId } -> focusForChannelAt(f.channelId, effectiveAnchor())
                else -> f
            }
            else -> guideGridFocus
        }
    }

    private fun fallbackGridFocus(vis: List<Channel>): Focus {
        if (vis.isEmpty()) return Focus.Rail(RailSlot.GUIDE)
        val idx = lastGridRowIndex.coerceIn(0, vis.lastIndex)
        val target = vis[idx]
        return focusForChannelAt(target.id, effectiveAnchor())
    }

    private fun sanitizeRawFocus(f: Focus): Focus = when (f) {
        is Focus.SearchResult -> if (searchRows.any { rowId(it) == f.resultId }) f else Focus.SearchField
        is Focus.Rail, is Focus.SourceRow -> f
        else -> Focus.SearchField
    }

    // ---- back ----------------------------------------------------------------------------------
    /** Returns true when the prototype consumed Back; false means "root: leave the app". */
    fun handleBack(): Boolean {
        val ov = overlay
        if (ov != null) {
            when (ov) {
                Overlay.LICENSES -> {
                    overlay = Overlay.SETTINGS
                    applyFocus(Focus.SettingsRow(SettingsRows.LICENSES))
                }
                Overlay.DETAIL, Overlay.SETTINGS -> {
                    overlay = null
                    restoreAfterOverlay()
                }
            }
            return true
        }
        if (screen == Screen.SEARCH) {
            screen = Screen.GUIDE
            applyFocus(Focus.Rail(RailSlot.SEARCH))
            return true
        }
        if (screen == Screen.SOURCES) {
            screen = Screen.GUIDE
            applyFocus(Focus.Rail(RailSlot.SOURCES))
            return true
        }
        val f = focus
        if (f is Focus.Channel || f is Focus.Cell) return false
        // Rail / groups: Back does not leave the app; it returns to the grid focus.
        applyFocus(sanitizeGuideFocus(guideGridFocus))
        return true
    }

    // ---- search --------------------------------------------------------------------------------
    fun updateQuery(q: String) {
        if (q == query) return
        query = q
        rebuildSearch()
        if (focus is Focus.SearchResult) applyFocus(Focus.SearchField)
    }

    private fun rowId(row: SearchRow): String? = when (row) {
        is SearchRow.ChannelRow -> "c:${row.channel.id}"
        is SearchRow.ProgramRow -> "p:${row.program.id}"
        else -> null
    }

    fun searchResultIds(): List<String> = searchRows.mapNotNull { rowId(it) }

    fun firstSearchResult(): String? = searchResultIds().firstOrNull()

    private fun rebuildSearch() {
        val q = query.trim()
        if (q.isEmpty()) {
            searchRows = listOf(SearchRow.Note("Escribe para buscar canales o programas."))
            return
        }
        val needle = q.lowercase(Locale.ROOT)
        val rows = ArrayList<SearchRow>()
        val chMatches = data.channels.filter { it.nameLower.contains(needle) || it.number.toString() == needle }
        rows.add(SearchRow.Header("Canales", chMatches.size))
        if (chMatches.isEmpty()) {
            rows.add(SearchRow.Note("Sin coincidencias en canales."))
        } else {
            val shown = chMatches.take(SEARCH_LIMIT)
            for (c in shown) rows.add(SearchRow.ChannelRow(c))
            if (chMatches.size > shown.size) rows.add(SearchRow.Note("Mostrando ${shown.size} de ${chMatches.size} canales. Afina la búsqueda."))
        }
        var count = 0
        val shownPrograms = ArrayList<Program>(SEARCH_LIMIT)
        for (i in 0 until SyntheticData.PROGRAM_COUNT) {
            if (data.searchTitlesLower[i].contains(needle)) {
                count++
                if (shownPrograms.size < SEARCH_LIMIT) shownPrograms.add(data.programs[i])
            }
        }
        rows.add(SearchRow.Header("Programas", count))
        if (shownPrograms.isEmpty()) {
            rows.add(SearchRow.Note("Sin coincidencias en programas."))
        } else {
            for (p in shownPrograms) rows.add(SearchRow.ProgramRow(p))
            if (count > shownPrograms.size) rows.add(SearchRow.Note("Mostrando ${shownPrograms.size} de $count programas. Afina la búsqueda."))
        }
        searchRows = rows
        Log.i(SPIKE_TAG, "search query=${q.length} chars channels=${chMatches.size} programs=$count")
    }
}
