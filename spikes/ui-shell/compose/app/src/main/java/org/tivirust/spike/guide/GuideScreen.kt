package org.tivirust.spike.guide

import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.ScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.snapshotFlow
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.role
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.tv.material3.Text
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.launch

@Composable
fun GuideScreen(
    state: GuideState,
    channelListState: LazyListState,
    groupListState: LazyListState,
    timelineScroll: ScrollState,
) {
    val wide = state.marginsWide
    val safeW = if (wide) 832.dp else 864.dp
    val safeH = if (wide) 468.dp else 486.dp
    val timelineWidth = safeW - 460.dp
    val infoWidth = safeW - 504.dp
    val visibleRows = if (wide) 5 else 6
    val rowsTop = Geometry.ROWS_Y.dp
    val rowsHeight = (Geometry.ROW_PITCH * visibleRows).dp
    val contentWidthDp = state.data.contentWidthDp
    val density = LocalDensity.current

    val visible = remember(state.activeGroupId, state.favorites, state.showNoEpg) { state.visibleChannels() }
    val focus = state.focus

    // Requested scroll resets from the controller (group change, timeline back to "now").
    LaunchedEffect(state.channelListResetTick) { channelListState.scrollToItem(0) }
    LaunchedEffect(state.timelineResetTick) { timelineScroll.scrollTo(0) }

    // Vertical minimum scroll so the focused channel row is fully visible.
    LaunchedEffect(focus, visible, wide) {
        val chId = when (focus) {
            is Focus.Cell -> focus.channelId
            is Focus.Channel -> focus.channelId
            else -> null
        } ?: return@LaunchedEffect
        val idx = visible.indexOfFirst { it.id == chId }
        if (idx >= 0) channelListState.ensureIndexVisible(idx)
    }

    // Minimum scroll in the group column so the focused group is fully visible.
    LaunchedEffect(focus) {
        val g = focus as? Focus.Group ?: return@LaunchedEffect
        val idx = state.data.groups.indexOfFirst { it.id == g.groupId }
        if (idx >= 0) groupListState.ensureIndexVisible(idx)
    }

    // Horizontal minimum scroll so the focused programme cell is fully visible.
    LaunchedEffect(focus, wide) {
        val cellFocus = focus as? Focus.Cell ?: return@LaunchedEffect
        val cells = state.data.cellsByChannel[cellFocus.channelId - 1]
        val cell = cells.firstOrNull { it.programId == cellFocus.programId } ?: return@LaunchedEffect
        val leftPx = with(density) { cell.leftDp.dp.roundToPx() }
        val widthPx = with(density) { cell.widthDp.dp.roundToPx() }
        val viewportPx = with(density) { timelineWidth.roundToPx() }
        snapshotFlow { timelineScroll.maxValue }.first { it > 0 }
        val current = timelineScroll.value
        val target = when {
            leftPx < current -> leftPx
            leftPx + widthPx > current + viewportPx -> leftPx + widthPx - viewportPx
            else -> current
        }.coerceIn(0, timelineScroll.maxValue)
        if (target != current) {
            if (state.reduceMotion) timelineScroll.scrollTo(target)
            else timelineScroll.animateScrollTo(target, tween(Geometry.HSCROLL_MS))
        }
    }

    Box(Modifier.fillMaxSize()) {
        Rail(state)

        Box(Modifier.offset(x = 56.dp).size(width = 180.dp, height = safeH)) {
            GroupsColumn(state, groupListState, Modifier.fillMaxSize())
        }

        // Top block: static preview + information panel that follows focus.
        Box(Modifier.offset(x = 236.dp).size(width = safeW - 236.dp, height = 144.dp)) {
            PreviewCard(state, Modifier.size(width = 256.dp, height = 144.dp))
            InfoPanel(
                state = state,
                modifier = Modifier.offset(x = 268.dp).size(width = infoWidth, height = 144.dp),
            )
        }

        TimelineHeader(
            state = state,
            timelineScroll = timelineScroll,
            contentWidthDp = contentWidthDp,
            timelineWidth = timelineWidth,
            modifier = Modifier.offset(x = 236.dp, y = Geometry.HEADER_Y.dp)
                .size(width = safeW - 236.dp, height = Geometry.HEADER_H.dp),
        )

        ChannelRows(
            state = state,
            visible = visible,
            listState = channelListState,
            timelineScroll = timelineScroll,
            contentWidthDp = contentWidthDp,
            timelineWidth = timelineWidth,
            modifier = Modifier.offset(x = 236.dp, y = rowsTop)
                .size(width = safeW - 236.dp, height = rowsHeight),
        )

        // "Now" line from the top of the timeline header to the bottom of the last row.
        val nowHeight = rowsTop + rowsHeight - Geometry.HEADER_Y.dp
        Canvas(Modifier.offset(x = 460.dp, y = Geometry.HEADER_Y.dp).size(width = timelineWidth, height = nowHeight).clipToBounds()) {
            val px = 1.dp.toPx()
            val nowDp = ((state.nowMs - state.data.anchorMs).coerceAtLeast(0L).toFloat() / 60_000f) * Geometry.MINUTE_DP
            val x = nowDp * px - timelineScroll.value
            if (x < -8 * px || x > size.width + 8 * px) return@Canvas
            drawLine(Tokens.Accent, Offset(x, 0f), Offset(x, size.height), strokeWidth = 2f * px)
            drawCircle(Tokens.Accent, radius = 2.5f * px, center = Offset(x, 3f * px))
        }
    }
}

// ------------------------------------------------------------------------------------------------
// Rail is shared with Search/Sources; see App.kt.
// ------------------------------------------------------------------------------------------------

@Composable
private fun GroupsColumn(state: GuideState, listState: LazyListState, modifier: Modifier) {
    val rows = remember(state.activeGroupId, state.favorites, state.showNoEpg) {
        state.data.groups.map { g -> g to state.groupCount(g.id) }
    }
    LazyColumn(state = listState, modifier = modifier.clipToBounds(), userScrollEnabled = false) {
        itemsIndexed(rows, key = { _, r -> r.first.id }) { _, row ->
            val group = row.first
            val count = row.second
            val focused = (state.focus as? Focus.Group)?.groupId == group.id
            val active = state.activeGroupId == group.id
            Box(
                Modifier.width(180.dp).height(44.dp).padding(top = 2.dp, bottom = 2.dp, end = 4.dp)
            ) {
                Box(
                    Modifier.fillMaxSize()
                        .background(
                            when {
                                focused -> Tokens.FocusFill
                                active -> Tokens.SelectionFill
                                else -> Color.Transparent
                            },
                            RoundedCornerShape(8.dp),
                        )
                        .semantics {
                            contentDescription = "${group.name}, $count canales"
                            selected = active
                            role = Role.Tab
                        }
                        .padding(start = 6.dp, end = 4.dp),
                    contentAlignment = Alignment.CenterStart,
                ) {
                    Row(Modifier.fillMaxSize(), verticalAlignment = Alignment.CenterVertically) {
                        if (active) {
                            Box(
                                Modifier.width(3.dp).height(20.dp)
                                    .background(if (focused) Tokens.TextInverse else Tokens.Accent, RoundedCornerShape(2.dp))
                            )
                            Spacer(Modifier.width(5.dp))
                        }
                        Text(
                            text = group.name,
                            style = Typo.captionStrong,
                            color = if (focused) Tokens.TextInverse else Tokens.TextPrimary,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis,
                            modifier = Modifier.weight(1f),
                        )
                        // Counter only when it fits next to the label (density decision; see README).
                        if (group.name.length <= 15) {
                            Spacer(Modifier.width(4.dp))
                            Text(
                                text = count.toString(),
                                style = Typo.microTabular,
                                color = if (focused) Tokens.TextInverse else if (active) Tokens.TextSecondary else Tokens.TextTertiary,
                                maxLines = 1,
                                softWrap = false,
                            )
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun PreviewCard(state: GuideState, modifier: Modifier) {
    val ch = state.data.channel(state.lastInfoChannelId)
    Box(
        modifier.clip(RoundedCornerShape(12.dp)).background(Tokens.BgInset)
            .semantics { contentDescription = "Vista previa estática de ${ch.name}" }
    ) {
        if (state.previewEnabled) {
            Row(Modifier.fillMaxSize().padding(20.dp), verticalAlignment = Alignment.CenterVertically) {
                Box(
                    Modifier.size(48.dp).background(Tokens.BgSurface, RoundedCornerShape(8.dp)),
                    contentAlignment = Alignment.Center,
                ) {
                    Text(ch.initial, style = Typo.heading, color = Tokens.Accent, maxLines = 1)
                }
                Spacer(Modifier.width(16.dp))
                Column(Modifier.weight(1f)) {
                    Text(ch.name, style = Typo.captionStrong, color = Tokens.TextPrimary, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    Spacer(Modifier.height(2.dp))
                    Text("Vista previa", style = Typo.caption, color = Tokens.TextSecondary, maxLines = 1)
                    Spacer(Modifier.height(2.dp))
                    Text("Sin vídeo en el spike", style = Typo.micro, color = Tokens.TextTertiary, maxLines = 1)
                }
            }
        } else {
            Row(Modifier.fillMaxSize().padding(20.dp), verticalAlignment = Alignment.CenterVertically) {
                Glyph(GlyphKind.TV_OFF, 32.dp, Tokens.TextTertiary)
                Spacer(Modifier.width(12.dp))
                Text("Vista previa desactivada", style = Typo.caption, color = Tokens.TextSecondary, maxLines = 2)
            }
        }
    }
}

@Composable
private fun InfoPanel(state: GuideState, modifier: Modifier) {
    val ch = state.data.channel(state.lastInfoChannelId)
    val now = state.nowMs
    val focusedProgram = (state.focus as? Focus.Cell)?.let { state.data.program(it.programId) }
    val program = focusedProgram ?: state.programAt(ch.id, now)
    val next = if (program != null) state.nextProgram(ch.id, program.id) else null
    Column(modifier) {
        Text(
            text = ch.name,
            style = Typo.captionStrong,
            color = Tokens.Accent,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
        if (program == null) {
            Spacer(Modifier.height(4.dp))
            Text("Sin información de programa", style = Typo.bodyStrong, color = Tokens.TextPrimary, maxLines = 2)
            Spacer(Modifier.height(4.dp))
            Text("Este canal no tiene guía en los datos sintéticos.", style = Typo.caption, color = Tokens.TextSecondary, maxLines = 1, overflow = TextOverflow.Ellipsis)
            Spacer(Modifier.height(2.dp))
            Text("Puedes sintonizarlo igualmente.", style = Typo.caption, color = Tokens.TextSecondary, maxLines = 1)
        } else {
            Spacer(Modifier.height(2.dp))
            Text(program.title, style = Typo.bodyStrong, color = Tokens.TextPrimary, maxLines = 2, overflow = TextOverflow.Ellipsis)
            Spacer(Modifier.height(2.dp))
            val progress = progressOf(program, now)
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(
                    text = "${state.range(program.startMs, program.endMs)} · ${program.durationMin} min",
                    style = Typo.caption,
                    color = Tokens.TextSecondary,
                    maxLines = 1,
                    softWrap = false,
                )
                Spacer(Modifier.width(8.dp))
                ProgressBar(progress = progress, width = if (state.hour12) 48.dp else 80.dp)
                Spacer(Modifier.width(6.dp))
                Text(
                    text = "${(progress * 100).toInt()} %",
                    style = Typo.caption,
                    color = Tokens.TextSecondary,
                    maxLines = 1,
                    softWrap = false,
                )
            }
            Spacer(Modifier.height(2.dp))
            val nextLabel = if (next != null) {
                "A continuación · ${state.clock(next.startMs)} · ${next.title}"
            } else {
                "A continuación · sin más programas en la ventana"
            }
            Text(nextLabel, style = Typo.caption, color = Tokens.TextSecondary, maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
    }
}

@Composable
private fun TimelineHeader(
    state: GuideState,
    timelineScroll: ScrollState,
    contentWidthDp: Float,
    timelineWidth: Dp,
    modifier: Modifier,
) {
    Box(modifier) {
        Box(
            Modifier.offset(x = 0.dp).size(width = 224.dp, height = Geometry.HEADER_H.dp),
            contentAlignment = Alignment.CenterStart,
        ) {
            Text(
                text = formatHeaderDate(state.nowMs, state.hour12),
                style = Typo.captionStrongTabular,
                color = Tokens.Accent,
                maxLines = 1,
                softWrap = false,
            )
        }
        Box(
            Modifier.offset(x = 224.dp).size(width = timelineWidth, height = Geometry.HEADER_H.dp)
                .clipToBounds()
                .horizontalScroll(timelineScroll, enabled = false)
        ) {
            val anchor = state.data.anchorMs
            val step = 30 * 60_000L
            val first = ((anchor + step - 1) / step) * step
            Box(Modifier.size(width = contentWidthDp.dp, height = Geometry.HEADER_H.dp)) {
                var t = first
                while (true) {
                    val xDp = ((t - anchor).toFloat() / 60_000f) * Geometry.MINUTE_DP
                    if (xDp >= contentWidthDp) break
                    Box(
                        Modifier.offset(x = xDp.dp, y = 18.dp).size(width = 1.dp, height = 8.dp)
                            .background(Tokens.BorderSubtle)
                    )
                    Box(
                        Modifier.offset(x = (xDp + 4f).dp).height(Geometry.HEADER_H.dp),
                        contentAlignment = Alignment.CenterStart,
                    ) {
                        Text(
                            text = formatTime(t, state.hour12),
                            style = Typo.microTabular,
                            color = Tokens.TextSecondary,
                            maxLines = 1,
                            softWrap = false,
                        )
                    }
                    t += step
                }
            }
        }
        Box(
            Modifier.align(Alignment.BottomStart).offset(x = 224.dp)
                .size(width = timelineWidth, height = 1.dp).background(Tokens.BorderSubtle)
        )
    }
}

@Composable
private fun ChannelRows(
    state: GuideState,
    visible: List<Channel>,
    listState: LazyListState,
    timelineScroll: ScrollState,
    contentWidthDp: Float,
    timelineWidth: Dp,
    modifier: Modifier,
) {
    val focus = state.focus
    LazyColumn(state = listState, modifier = modifier.clipToBounds(), userScrollEnabled = false) {
        items(items = visible, key = { it.id }) { ch ->
            val focusedChannel = (focus as? Focus.Channel)?.channelId == ch.id
            val focusedProgram = ((focus as? Focus.Cell)?.takeIf { it.channelId == ch.id })?.programId
            ChannelRow(
                state = state,
                ch = ch,
                focusedChannel = focusedChannel,
                focusedProgramId = focusedProgram,
                timelineScroll = timelineScroll,
                contentWidthDp = contentWidthDp,
                timelineWidth = timelineWidth,
            )
        }
    }
}

@Composable
private fun ChannelRow(
    state: GuideState,
    ch: Channel,
    focusedChannel: Boolean,
    focusedProgramId: Int?,
    timelineScroll: ScrollState,
    contentWidthDp: Float,
    timelineWidth: Dp,
) {
    val current = state.currentChannelId == ch.id
    val favorite = ch.id in state.favorites
    val now = state.nowMs
    val hour12 = state.hour12
    Box(Modifier.fillMaxWidth().height(Geometry.ROW_PITCH.dp)) {
        ChannelCell(ch = ch, focused = focusedChannel, current = current, favorite = favorite)
        Box(
            Modifier.offset(x = 224.dp).size(width = timelineWidth, height = Geometry.ROW_PITCH.dp)
                .clipToBounds()
        ) {
            if (!ch.hasEpg) {
                Text(
                    text = "Sin guía",
                    style = Typo.caption,
                    color = Tokens.TextTertiary,
                    maxLines = 1,
                    modifier = Modifier.offset(x = 10.dp, y = 10.dp),
                )
            } else {
                Box(Modifier.fillMaxSize().horizontalScroll(timelineScroll, enabled = false)) {
                    Box(Modifier.size(width = contentWidthDp.dp, height = Geometry.CELL_H.dp)) {
                        val cells = state.data.cellsByChannel[ch.id - 1]
                        for (cell in cells) {
                            val p = state.data.programs[cell.programId]
                            if (cell.leftDp >= contentWidthDp) continue
                            val running = now >= p.startMs && now < p.endMs
                            val label = "${p.title}, ${formatRange(p.startMs, p.endMs, hour12)}, ${
                                when {
                                    running -> "En emisión"
                                    now < p.startMs -> "Pendiente"
                                    else -> "Finalizado"
                                }
                            }"
                            TimelineCell(
                                program = p,
                                focused = focusedProgramId == p.id,
                                current = running,
                                label = label,
                                modifier = Modifier.offset(x = cell.leftDp.dp).size(width = cell.widthDp.dp, height = Geometry.CELL_H.dp),
                            )
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun ChannelCell(ch: Channel, focused: Boolean, current: Boolean, favorite: Boolean) {
    val fill = when {
        focused -> Tokens.FocusFill
        current -> Tokens.SelectionFill
        else -> Color.Transparent
    }
    val mainColor = if (focused) Tokens.TextInverse else Tokens.TextPrimary
    val accentOrInverse = if (focused) Tokens.TextInverse else Tokens.Accent
    Box(
        Modifier.size(width = 220.dp, height = Geometry.CELL_H.dp)
            .background(fill, RoundedCornerShape(8.dp))
            .semantics {
                contentDescription = buildString {
                    append("Canal ${ch.number}, ${ch.name}")
                    if (favorite) append(", favorito")
                    if (current) append(", canal actual")
                }
                selected = current
                role = Role.Button
            }
    ) {
        if (current) {
            Box(
                Modifier.align(Alignment.CenterStart).offset(x = 3.dp).size(width = 3.dp, height = 20.dp)
                    .background(accentOrInverse, RoundedCornerShape(2.dp))
            )
        }
        Row(
            Modifier.fillMaxSize().padding(start = 10.dp, end = 4.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(
                text = ch.number.toString(),
                style = Typo.microTabular,
                color = if (focused) Tokens.TextInverse else Tokens.TextSecondary,
                maxLines = 1,
                softWrap = false,
                modifier = Modifier.width(33.dp),
            )
            Spacer(Modifier.width(2.dp))
            Box(
                Modifier.size(22.dp).background(Tokens.BgInset, RoundedCornerShape(4.dp)),
                contentAlignment = Alignment.Center,
            ) {
                Text(ch.initial, style = Typo.micro, color = Tokens.Accent, maxLines = 1)
                if (favorite) {
                    Box(
                        Modifier.align(Alignment.TopEnd).offset(x = 5.dp, y = (-5).dp).size(12.dp)
                            .background(if (focused) Tokens.FocusFill else Tokens.BgInset, RoundedCornerShape(6.dp)),
                        contentAlignment = Alignment.Center,
                    ) {
                        Glyph(GlyphKind.STAR_FILL, 11.dp, accentOrInverse)
                    }
                }
            }
            Spacer(Modifier.width(4.dp))
            Text(
                text = ch.name,
                style = Typo.captionStrong,
                color = mainColor,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
                modifier = Modifier.weight(1f),
            )
            if (current) {
                Spacer(Modifier.width(2.dp))
                Glyph(GlyphKind.PLAY, 12.dp, accentOrInverse)
            }
        }
    }
}

@Composable
private fun TimelineCell(program: Program, focused: Boolean, current: Boolean, label: String, modifier: Modifier) {
    val fill = when {
        focused -> Tokens.FocusFill
        current -> Tokens.AccentSubtle
        else -> Tokens.BgSurface
    }
    val textColor = if (focused) Tokens.TextInverse else Tokens.TextPrimary
    Box(
        modifier.background(fill, RoundedCornerShape(8.dp))
            .semantics {
                contentDescription = label
                selected = current
                role = Role.Button
            }
            .padding(horizontal = 10.dp),
        contentAlignment = Alignment.CenterStart,
    ) {
        Text(
            text = program.title,
            style = Typo.captionStrong,
            color = textColor,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
            softWrap = false,
        )
    }
}

@Composable
fun ProgressBar(progress: Float, width: Dp, height: Dp = 4.dp) {
    Box(Modifier.size(width = width, height = height).clip(RoundedCornerShape(4.dp)).background(Tokens.BorderControl)) {
        Box(
            Modifier.fillMaxHeight().fillMaxWidth(progress.coerceIn(0f, 1f))
                .clip(RoundedCornerShape(4.dp)).background(Tokens.Accent)
        )
    }
}
