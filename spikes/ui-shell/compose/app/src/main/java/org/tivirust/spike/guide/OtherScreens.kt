package org.tivirust.spike.guide

import android.content.Context
import android.view.inputmethod.InputMethodManager
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.disabled
import androidx.compose.ui.semantics.role
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.tv.material3.Text

/** Outer focus ring, model B from the spec: 2 dp gap + 3 dp white ring + 2 dp dark edge (7 dp total). */
private fun DrawScope.drawOuterFocusRing(cornerRadiusPx: Float) {
    val gap = 2.dp.toPx()
    val ringW = 3.dp.toPx()
    val edgeW = 2.dp.toPx()
    val edgeInset = gap + ringW + edgeW / 2f
    drawRoundRect(
        color = Tokens.FocusEdge,
        topLeft = Offset(-edgeInset, -edgeInset),
        size = Size(size.width + 2 * edgeInset, size.height + 2 * edgeInset),
        cornerRadius = CornerRadius(cornerRadiusPx + edgeInset),
        style = Stroke(width = edgeW),
    )
    val ringInset = gap + ringW / 2f
    drawRoundRect(
        color = Tokens.FocusRing,
        topLeft = Offset(-ringInset, -ringInset),
        size = Size(size.width + 2 * ringInset, size.height + 2 * ringInset),
        cornerRadius = CornerRadius(cornerRadiusPx + ringInset),
        style = Stroke(width = ringW),
    )
}

@Composable
private fun SheetFrame(content: @Composable () -> Unit) {
    Box(Modifier.fillMaxSize().clip(RoundedCornerShape(12.dp)).background(Tokens.BgSurface)) {
        content()
    }
}

// ================================================================================================
// Search
// ================================================================================================

@Composable
fun SearchScreen(state: GuideState, listState: LazyListState) {
    val wide = state.marginsWide
    val safeW = if (wide) 832.dp else 864.dp
    val safeH = if (wide) 468.dp else 486.dp
    val contentW = safeW - 104.dp
    val fieldW = if (contentW < 640.dp) contentW else 640.dp
    val focus = state.focus
    val rows = state.searchRows
    val density = LocalDensity.current
    val focusRequester = remember { FocusRequester() }
    val keyboard = LocalSoftwareKeyboardController.current
    val focusManager = LocalFocusManager.current
    val view = LocalView.current
    val context = LocalContext.current

    LaunchedEffect(focus) {
        if (focus == Focus.SearchField) {
            focusRequester.requestFocus()
        } else {
            focusManager.clearFocus()
            keyboard?.hide()
            // SoftwareKeyboardController.hide() is not reliable on every image; ask the IMM as well.
            view.post {
                val imm = context.getSystemService(Context.INPUT_METHOD_SERVICE) as? InputMethodManager
                imm?.hideSoftInputFromWindow(view.windowToken, 0)
            }
        }
    }
    LaunchedEffect(state.imeRequestTick) {
        if (state.imeRequestTick > 0 && state.focus == Focus.SearchField) keyboard?.show()
    }
    LaunchedEffect(focus, rows) {
        val f = focus as? Focus.SearchResult ?: return@LaunchedEffect
        val idx = rows.indexOfFirst { searchKey(it) == f.resultId }
        if (idx >= 0) listState.ensureIndexVisible(idx, with(density) { 12.dp.roundToPx() })
    }
    LaunchedEffect(state.query) { listState.scrollToItem(0) }

    Box(Modifier.fillMaxSize()) {
        Rail(state)
        Column(Modifier.offset(x = 80.dp).size(width = contentW, height = safeH)) {
            Text("Buscar", style = Typo.title, color = Tokens.TextPrimary, maxLines = 1)
            Spacer(Modifier.height(2.dp))
            Text(
                "Búsqueda local sobre datos sintéticos: 3.000 canales y 50.000 programas.",
                style = Typo.caption, color = Tokens.TextSecondary, maxLines = 1, overflow = TextOverflow.Ellipsis,
            )
            Spacer(Modifier.height(10.dp))
            SearchField(state, focusRequester, focused = focus == Focus.SearchField, width = fieldW)
            Spacer(Modifier.height(8.dp))
            Text(
                when {
                    focus == Focus.SearchField -> "OK abre el teclado · ↓ baja a los resultados · ← vuelve al rail · Back vuelve a la Guía"
                    focus is Focus.SearchResult -> "↑↓ recorre resultados · ← vuelve al campo · OK abre · MENÚ abre el detalle · Back vuelve a la Guía"
                    else -> "Escribe o edita la búsqueda y pulsa ↓ para recorrer los resultados."
                },
                style = Typo.micro, color = Tokens.TextTertiary, maxLines = 1, overflow = TextOverflow.Ellipsis,
            )
            Spacer(Modifier.height(8.dp))
            LazyColumn(
                state = listState,
                modifier = Modifier.fillMaxWidth().weight(1f).clipToBounds(),
                userScrollEnabled = false,
            ) {
                itemsIndexed(rows, key = { idx, row -> "s_${idx}_${searchKey(row)}" }) { _, row ->
                    SearchRowView(state, row)
                }
                item { Spacer(Modifier.height(8.dp)) }
            }
        }
    }
}

@Composable
private fun SearchField(state: GuideState, focusRequester: FocusRequester, focused: Boolean, width: Dp) {
    val shape = RoundedCornerShape(8.dp)
    Box(Modifier.width(width).height(56.dp)) {
        Box(
            Modifier.fillMaxSize()
                .then(if (focused) Modifier.drawBehind { drawOuterFocusRing(8.dp.toPx()) } else Modifier)
                .background(Tokens.BgSurface, shape)
                .border(if (focused) 2.dp else 1.dp, if (focused) Tokens.Accent else Tokens.BorderControl, shape)
                .padding(horizontal = 16.dp),
            contentAlignment = Alignment.CenterStart,
        ) {
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Glyph(GlyphKind.SEARCH, 20.dp, if (focused) Tokens.Accent else Tokens.TextSecondary)
                Spacer(Modifier.width(10.dp))
                Box(Modifier.weight(1f)) {
                    BasicTextField(
                        value = state.query,
                        onValueChange = { state.updateQuery(it) },
                        singleLine = true,
                        textStyle = Typo.body.copy(color = Tokens.TextPrimary),
                        cursorBrush = SolidColor(Tokens.Accent),
                        modifier = Modifier.fillMaxWidth()
                            .focusRequester(focusRequester)
                            .semantics { contentDescription = "Buscar canales o programas" },
                        decorationBox = { inner ->
                            Box(contentAlignment = Alignment.CenterStart) {
                                if (state.query.isEmpty()) {
                                    Text("Buscar canales o programas", style = Typo.body, color = Tokens.TextTertiary, maxLines = 1)
                                }
                                inner()
                            }
                        },
                    )
                }
            }
        }
    }
}

private fun searchKey(row: SearchRow): String = when (row) {
    is SearchRow.ChannelRow -> "c:${row.channel.id}"
    is SearchRow.ProgramRow -> "p:${row.program.id}"
    is SearchRow.Header -> "h:${row.title}"
    is SearchRow.Note -> "n:${row.text.hashCode()}"
}

@Composable
private fun SearchRowView(state: GuideState, row: SearchRow) {
    when (row) {
        is SearchRow.Header -> Row(
            Modifier.fillMaxWidth().height(32.dp).padding(top = 4.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(row.title, style = Typo.micro, color = Tokens.Accent, maxLines = 1)
            Spacer(Modifier.width(6.dp))
            Text(row.count.toString(), style = Typo.microTabular, color = Tokens.TextTertiary, maxLines = 1)
        }
        is SearchRow.Note -> Text(
            row.text, style = Typo.micro, color = Tokens.TextTertiary, maxLines = 2,
            modifier = Modifier.fillMaxWidth().padding(vertical = 6.dp),
        )
        is SearchRow.ChannelRow -> {
            val id = "c:${row.channel.id}"
            val focused = (state.focus as? Focus.SearchResult)?.resultId == id
            ResultRow(
                focused = focused,
                title = row.channel.name,
                subtitle = "Canal ${row.channel.number} · ${row.channel.groupName}" + if (row.channel.hasEpg) "" else " · sin EPG",
                label = "Canal ${row.channel.number}, ${row.channel.name}, ${row.channel.groupName}",
            ) {
                Box(
                    Modifier.size(28.dp).background(Tokens.BgInset, RoundedCornerShape(4.dp)),
                    contentAlignment = Alignment.Center,
                ) {
                    Text(row.channel.initial, style = Typo.micro, color = Tokens.Accent, maxLines = 1)
                }
            }
        }
        is SearchRow.ProgramRow -> {
            val p = row.program
            val id = "p:${p.id}"
            val focused = (state.focus as? Focus.SearchResult)?.resultId == id
            val ch = state.data.channel(p.channelId)
            val range = formatRange(p.startMs, p.endMs, state.hour12)
            val status = programStateLabel(p, state.nowMs)
            ResultRow(
                focused = focused,
                title = p.title,
                subtitle = "${ch.name} · $range · $status",
                label = "${p.title}, ${ch.name}, $range, $status",
            ) {
                Glyph(GlyphKind.CLOCK, 20.dp, if (focused) Tokens.TextInverse else Tokens.TextSecondary)
            }
        }
    }
}

@Composable
private fun ResultRow(
    focused: Boolean,
    title: String,
    subtitle: String,
    label: String,
    leading: @Composable () -> Unit,
) {
    Row(
        Modifier.fillMaxWidth().height(48.dp)
            .background(if (focused) Tokens.FocusFill else Color.Transparent, RoundedCornerShape(8.dp))
            .semantics {
                contentDescription = label
                role = Role.Button
            }
            .padding(horizontal = 8.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        leading()
        Spacer(Modifier.width(10.dp))
        Column(Modifier.weight(1f)) {
            Text(
                title, style = Typo.captionStrong,
                color = if (focused) Tokens.TextInverse else Tokens.TextPrimary,
                maxLines = 1, overflow = TextOverflow.Ellipsis,
            )
            Text(
                subtitle, style = Typo.micro,
                color = if (focused) Tokens.TextInverse else Tokens.TextSecondary,
                maxLines = 1, overflow = TextOverflow.Ellipsis,
            )
        }
    }
}

// ================================================================================================
// Sources
// ================================================================================================

@Composable
fun SourcesScreen(state: GuideState) {
    val wide = state.marginsWide
    val safeW = if (wide) 832.dp else 864.dp
    val safeH = if (wide) 468.dp else 486.dp
    val contentW = safeW - 104.dp
    val rowW = if (contentW < 640.dp) contentW else 640.dp
    val focused = (state.focus as? Focus.SourceRow)?.sourceId == DEMO_SOURCE_ID

    Box(Modifier.fillMaxSize()) {
        Rail(state)
        Column(Modifier.offset(x = 80.dp).size(width = contentW, height = safeH)) {
            Text("Fuentes", style = Typo.title, color = Tokens.TextPrimary, maxLines = 1)
            Spacer(Modifier.height(2.dp))
            Text("Listas y guía cargadas en este spike.", style = Typo.caption, color = Tokens.TextSecondary, maxLines = 1)
            Spacer(Modifier.height(20.dp))
            SourceRow(focused = focused, modifier = Modifier.width(rowW))
            Spacer(Modifier.height(12.dp))
            Text(
                "Origen: generador determinista local · semilla 0x54564952555354 · sin red ni cuentas",
                style = Typo.micro, color = Tokens.TextTertiary, maxLines = 1, overflow = TextOverflow.Ellipsis,
            )
            Spacer(Modifier.height(20.dp))
            // Informative, non-focusable "add source": it is not implemented, so it is not focusable.
            Row(
                Modifier.height(48.dp).background(Tokens.BgRaised, RoundedCornerShape(24.dp)).padding(horizontal = 20.dp)
                    .semantics {
                        contentDescription = "Añadir fuente, no disponible en este spike"
                        disabled()
                    },
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Glyph(GlyphKind.PLUS, 20.dp, Tokens.TextDisabled)
                Spacer(Modifier.width(8.dp))
                Text("Añadir fuente", style = Typo.captionStrong, color = Tokens.TextDisabled, maxLines = 1)
            }
            Spacer(Modifier.height(8.dp))
            Text(
                "No disponible en el spike: la lista sintética es de solo lectura.",
                style = Typo.micro, color = Tokens.TextTertiary, maxLines = 2,
            )
            Spacer(Modifier.height(20.dp))
            Box(Modifier.width(rowW).background(Tokens.BgSurface, RoundedCornerShape(8.dp)).padding(16.dp)) {
                Column {
                    Text("Qué hay en la lista", style = Typo.captionStrong, color = Tokens.TextPrimary, maxLines = 1)
                    Spacer(Modifier.height(4.dp))
                    Text(
                        "3.000 canales en 12 grupos de 250 · 2.820 con EPG y 180 sin guía · 50.000 programas en una ventana de 22 h desde «ahora».",
                        style = Typo.micro, color = Tokens.TextSecondary, maxLines = 3,
                    )
                    Spacer(Modifier.height(4.dp))
                    Text(
                        "Gestionar fuentes reales (M3U/Xtream, editor, borrado) queda fuera de este prototipo.",
                        style = Typo.micro, color = Tokens.TextTertiary, maxLines = 2,
                    )
                }
            }
            Spacer(Modifier.height(12.dp))
            Text(
                if (focused) "OK muestra el estado de la fuente · ← vuelve al rail · Back vuelve a la Guía"
                else "→ enfoca la fuente · ↑/↓ mueven el rail · Back vuelve a la Guía",
                style = Typo.micro, color = Tokens.TextTertiary, maxLines = 1, overflow = TextOverflow.Ellipsis,
            )
        }
    }
}

@Composable
private fun SourceRow(focused: Boolean, modifier: Modifier) {
    val shape = RoundedCornerShape(8.dp)
    Box(
        modifier.height(80.dp)
            .background(if (focused) Tokens.FocusFill else Tokens.BgSurface, shape)
            .semantics {
                contentDescription = "Lista demo sintética, 3.000 canales, 50.000 programas, 180 sin guía, estado cargada"
                role = Role.Button
                stateDescription = if (focused) "Enfocada" else "Cargada"
            },
        contentAlignment = Alignment.CenterStart,
    ) {
        Row(Modifier.fillMaxSize().padding(horizontal = 16.dp), verticalAlignment = Alignment.CenterVertically) {
            Box(Modifier.size(40.dp).background(Tokens.BgInset, RoundedCornerShape(8.dp)), contentAlignment = Alignment.Center) {
                Text("LS", style = Typo.captionStrong, color = Tokens.Accent, maxLines = 1)
            }
            Spacer(Modifier.width(12.dp))
            Column(Modifier.weight(1f)) {
                Text(
                    "Lista demo sintética", style = Typo.bodyStrong,
                    color = if (focused) Tokens.TextInverse else Tokens.TextPrimary, maxLines = 1,
                )
                Spacer(Modifier.height(2.dp))
                Text(
                    "M3U local · 3.000 canales · 50.000 programas · 180 sin guía",
                    style = Typo.micro,
                    color = if (focused) Tokens.TextInverse else Tokens.TextSecondary,
                    maxLines = 1, overflow = TextOverflow.Ellipsis,
                )
            }
            Spacer(Modifier.width(12.dp))
            Row(
                Modifier.height(28.dp).background(if (focused) Tokens.BgInset else Tokens.SuccessSubtle, RoundedCornerShape(14.dp)).padding(horizontal = 10.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Glyph(GlyphKind.CHECK, 14.dp, if (focused) Tokens.Accent else Tokens.SuccessOnSubtle)
                Spacer(Modifier.width(4.dp))
                Text("Cargada", style = Typo.micro, color = if (focused) Tokens.Accent else Tokens.SuccessOnSubtle, maxLines = 1)
            }
        }
    }
}

// ================================================================================================
// Settings sheet (7 rows from D-11: 6 focusable + informative version)
// ================================================================================================

private sealed interface SettingItem {
    data class Title(val text: String) : SettingItem
    data class Section(val title: String) : SettingItem
    data class RowItem(val id: String, val label: String) : SettingItem
    data class Footer(val version: String, val privacy: String) : SettingItem
    data class Space(val height: Int) : SettingItem
}

private fun buildSettingsItems(): List<SettingItem> = listOf(
    SettingItem.Space(24),
    SettingItem.Title("Ajustes"),
    SettingItem.Section("Apariencia"),
    SettingItem.RowItem(SettingsRows.MARGINS, "Márgenes de pantalla"),
    SettingItem.RowItem(SettingsRows.MOTION, "Reducir movimiento"),
    SettingItem.Section("Guía"),
    SettingItem.RowItem(SettingsRows.HOUR, "Formato de hora"),
    SettingItem.RowItem(SettingsRows.SHOW_NO_EPG, "Mostrar canales sin guía"),
    SettingItem.RowItem(SettingsRows.PREVIEW, "Preview en la guía"),
    SettingItem.Section("Acerca de"),
    SettingItem.RowItem(SettingsRows.LICENSES, "Licencias de código abierto"),
    SettingItem.Footer(
        version = "Versión 0.1.0-spike (build 1) · solo informativa",
        privacy = "TiviRust no tiene cuentas, anuncios ni telemetría. Tus datos se quedan en el dispositivo. En este spike, todos los canales y programas son sintéticos.",
    ),
    SettingItem.Space(24),
)

@Composable
fun SettingsSheet(state: GuideState, listState: LazyListState) {
    val items = remember { buildSettingsItems() }
    val density = LocalDensity.current
    LaunchedEffect(state.focus) {
        val f = state.focus as? Focus.SettingsRow ?: return@LaunchedEffect
        val idx = items.indexOfFirst { it is SettingItem.RowItem && it.id == f.rowId }
        if (idx >= 0) {
            // Leave room below: when the last row is focused, also reveal the informative footer.
            val extra = with(density) { (if (f.rowId == SettingsRows.LICENSES) 150.dp else 16.dp).roundToPx() }
            listState.ensureIndexVisible(idx, extra)
        }
    }
    SheetFrame {
        LazyColumn(state = listState, modifier = Modifier.fillMaxSize(), userScrollEnabled = false) {
            itemsIndexed(items, key = { idx, item -> "set_${idx}_${settingKey(item)}" }) { _, item ->
                when (item) {
                    is SettingItem.Space -> Spacer(Modifier.height(item.height.dp))
                    is SettingItem.Title -> Text(
                        item.text, style = Typo.heading, color = Tokens.TextPrimary, maxLines = 1,
                        modifier = Modifier.padding(horizontal = 24.dp).padding(top = 4.dp),
                    )
                    is SettingItem.Section -> Text(
                        item.title, style = Typo.micro, color = Tokens.Accent, maxLines = 1,
                        modifier = Modifier.padding(horizontal = 24.dp).padding(top = 14.dp, bottom = 4.dp),
                    )
                    is SettingItem.RowItem -> SettingRowView(state, item)
                    is SettingItem.Footer -> Column(
                        Modifier.padding(horizontal = 24.dp).padding(top = 12.dp)
                    ) {
                        Text(item.version, style = Typo.caption, color = Tokens.TextSecondary, maxLines = 2)
                        Spacer(Modifier.height(6.dp))
                        Text(item.privacy, style = Typo.micro, color = Tokens.TextTertiary, maxLines = 4)
                    }
                }
            }
        }
    }
}

private fun settingKey(item: SettingItem): String = when (item) {
    is SettingItem.Title -> "title_${item.text}"
    is SettingItem.Section -> "sec_${item.title}"
    is SettingItem.RowItem -> "row_${item.id}"
    is SettingItem.Footer -> "footer"
    is SettingItem.Space -> "space_${item.height}"
}

@Composable
private fun SettingRowView(state: GuideState, item: SettingItem.RowItem) {
    val focused = (state.focus as? Focus.SettingsRow)?.rowId == item.id
    val value = if (item.id == SettingsRows.LICENSES) "Abrir" else state.settingValue(item.id)
    Box(Modifier.fillMaxWidth().padding(horizontal = 24.dp).padding(vertical = 2.dp)) {
        Row(
            Modifier.fillMaxWidth().height(48.dp)
                .background(if (focused) Tokens.FocusFill else Color.Transparent, RoundedCornerShape(8.dp))
                .semantics {
                    contentDescription = "${item.label}, $value"
                    stateDescription = value
                    role = Role.Button
                }
                .padding(horizontal = 12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(
                item.label, style = Typo.captionStrong,
                color = if (focused) Tokens.TextInverse else Tokens.TextPrimary,
                maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.weight(1f),
            )
            Spacer(Modifier.width(8.dp))
            Text(
                value, style = Typo.caption,
                color = if (focused) Tokens.TextInverse else Tokens.TextSecondary,
                maxLines = 1, softWrap = false,
            )
        }
    }
}

// ================================================================================================
// Detail sheet
// ================================================================================================

@Composable
fun DetailSheet(state: GuideState) {
    val ch = state.detailChannel() ?: return
    val program = state.detailProgram() ?: state.programAt(ch.id, state.nowMs)
    val favorite = state.isDetailChannelFavorite()
    val now = state.nowMs
    SheetFrame {
        Column(Modifier.fillMaxSize().padding(24.dp)) {
            Text(
                ch.name, style = Typo.captionStrong, color = Tokens.Accent,
                maxLines = 1, overflow = TextOverflow.Ellipsis,
            )
            Spacer(Modifier.height(4.dp))
            if (program != null) {
                Text(
                    program.title, style = Typo.heading, color = Tokens.TextPrimary,
                    maxLines = 2, overflow = TextOverflow.Ellipsis,
                )
                Spacer(Modifier.height(6.dp))
                Text(
                    "${state.range(program.startMs, program.endMs)} · ${program.durationMin} min",
                    style = Typo.caption, color = Tokens.TextSecondary, maxLines = 1, softWrap = false,
                )
                Spacer(Modifier.height(4.dp))
                val progress = progressOf(program, now)
                val status = programStateLabel(program, now)
                Row(verticalAlignment = Alignment.CenterVertically) {
                    ProgressBar(progress = progress, width = 120.dp)
                    Spacer(Modifier.width(12.dp))
                    Text("${(progress * 100).toInt()} %", style = Typo.caption, color = Tokens.TextSecondary, maxLines = 1)
                    Spacer(Modifier.width(12.dp))
                    Text(
                        status, style = Typo.captionStrong,
                        color = if (status == "En emisión") Tokens.Accent else Tokens.TextSecondary,
                        maxLines = 1,
                    )
                }
                Spacer(Modifier.height(8.dp))
                Text(
                    program.description, style = Typo.caption, color = Tokens.TextSecondary,
                    maxLines = if (state.marginsWide) 3 else 4, overflow = TextOverflow.Ellipsis,
                )
            } else {
                Text(
                    "Sin información de programa", style = Typo.heading, color = Tokens.TextPrimary,
                    maxLines = 2,
                )
                Spacer(Modifier.height(8.dp))
                Text(
                    "Este canal no tiene guía en los datos sintéticos. Puedes sintonizarlo igualmente.",
                    style = Typo.caption, color = Tokens.TextSecondary, maxLines = 3,
                )
                Spacer(Modifier.height(8.dp))
                Text(
                    "No hay más programas en la ventana de 22 h para este canal.",
                    style = Typo.caption, color = Tokens.TextSecondary, maxLines = 2,
                )
            }
            Spacer(Modifier.weight(1f))
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                DetailActionButton(state, DetailActionIds.WATCH, "Ver ahora", primary = true)
                DetailActionButton(
                    state, DetailActionIds.FAVORITE,
                    if (favorite) "Quitar de favoritos" else "Añadir a favoritos",
                )
                DetailActionButton(state, DetailActionIds.CLOSE, "Cerrar")
            }
        }
    }
}

@Composable
private fun DetailActionButton(
    state: GuideState,
    actionId: String,
    label: String,
    primary: Boolean = false,
) {
    val focused = (state.focus as? Focus.DetailAction)?.actionId == actionId
    val shape = RoundedCornerShape(24.dp)
    val fill = when {
        primary -> Tokens.ActionPrimaryFill
        focused -> Tokens.FocusFill
        else -> Tokens.ActionSecondaryFill
    }
    val fg = when {
        primary -> Tokens.ActionPrimaryFg
        focused -> Tokens.TextInverse
        else -> Tokens.ActionSecondaryFg
    }
    Box(
        Modifier.fillMaxWidth().height(48.dp)
            .then(if (primary && focused) Modifier.drawBehind { drawOuterFocusRing(24.dp.toPx()) } else Modifier)
            .background(fill, shape)
            .semantics {
                contentDescription = label
                role = Role.Button
                stateDescription = if (focused) "Enfocado" else "Normal"
            }
            .padding(horizontal = 20.dp),
        contentAlignment = Alignment.CenterStart,
    ) {
        Text(label, style = Typo.captionStrong, color = fg, maxLines = 1)
    }
}

// ================================================================================================
// Licenses sheet (informative, scrollable; Back returns to Settings)
// ================================================================================================

@Composable
fun LicensesSheet(state: GuideState) {
    SheetFrame {
        Column(
            Modifier.fillMaxSize().verticalScroll(state.licensesScroll).padding(24.dp)
        ) {
            Text("Licencias de código abierto", style = Typo.heading, color = Tokens.TextPrimary, maxLines = 2)
            Spacer(Modifier.height(8.dp))
            Text("TiviRust · Guía (spike) · 0.1.0-spike (build 1)", style = Typo.caption, color = Tokens.TextSecondary, maxLines = 1)
            Spacer(Modifier.height(16.dp))
            LicenseBlock(
                title = "Código del spike",
                body = "Prototipo propio de esta tarea. Sin código, iconos, textos, capturas ni assets de TiviMate. Los iconos se dibujan con Canvas propio; no se empaqueta ninguna fuente ni imagen de terceros.",
            )
            LicenseBlock(
                title = "AndroidX y Jetpack Compose",
                body = "Compose UI, Foundation, Runtime y Animation; Compose for TV (androidx.tv:tv-material 1.0.1); Activity Compose 1.9.3; Lifecycle; Kotlin stdlib 2.0.21; kotlinx-coroutines. Licencia Apache 2.0. Copyright The Android Open Source Project / Google LLC; Kotlin, Copyright JetBrains s.r.o.",
            )
            LicenseBlock(
                title = "Android Gradle Plugin 8.7.3 y Gradle 8.9",
                body = "Herramientas de compilación; no se incluyen en el APK. Licencia Apache 2.0.",
            )
            LicenseBlock(
                title = "Roboto",
                body = "Fuente del sistema Android, no empaquetada en el APK. Licencia SIL Open Font License 1.1. Copyright 2011 The Roboto Project Authors. En el emulador se usa la Roboto del sistema.",
            )
            LicenseBlock(
                title = "Datos sintéticos",
                body = "Canales, grupos, programas y descripciones son inventados y se generan en el dispositivo con semilla fija; no hay listas, EPG ni datos reales.",
            )
            LicenseBlock(
                title = "Limitaciones de este spike",
                body = "Esta pantalla es un resumen informativo: no incluye los textos completos de las licencias en el APK. Antes de distribuir código derivado hay que conservar avisos y textos completos, como describe docs/ del repositorio.",
            )
            Spacer(Modifier.height(8.dp))
            Text("↑/↓ desplaza · Back vuelve a Ajustes", style = Typo.micro, color = Tokens.TextTertiary, maxLines = 1)
        }
    }
}

@Composable
private fun LicenseBlock(title: String, body: String) {
    Text(title, style = Typo.captionStrong, color = Tokens.TextPrimary, maxLines = 2)
    Spacer(Modifier.height(4.dp))
    Text(body, style = Typo.caption, color = Tokens.TextSecondary)
    Spacer(Modifier.height(16.dp))
}
