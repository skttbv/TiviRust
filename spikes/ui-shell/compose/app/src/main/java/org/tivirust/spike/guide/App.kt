package org.tivirust.spike.guide

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.scrollBy
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.tv.material3.MaterialTheme
import androidx.tv.material3.Text
import androidx.tv.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.runtime.snapshotFlow
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.role
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.platform.LocalDensity
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.first

// NOTE: androidx.tv.material3.MaterialTheme is used as the Compose for TV theme wrapper. All visual
// decisions (colour, type, focus, geometry) come from Tokens, not from the Material defaults.

@Composable
fun TiviRustApp(state: GuideState) {
    MaterialTheme(colorScheme = darkColorScheme()) {
        Box(Modifier.fillMaxSize().background(Tokens.BgBase)) {
            // "now" ticker: refreshes progress, current programme and the now line every 15 s.
            LaunchedEffect(Unit) {
                while (true) {
                    delay(15_000)
                    state.updateNow(System.currentTimeMillis())
                }
            }
            val channelListState = rememberLazyListState()
            val groupListState = rememberLazyListState()
            val timelineScroll = rememberScrollState()
            val searchListState = rememberLazyListState()
            val settingsListState = rememberLazyListState()

            val wide = state.marginsWide
            val safeH = (if (wide) Geometry.SAFE_H_WIDE else Geometry.SAFE_H_NORMAL).dp
            val safeV = (if (wide) Geometry.SAFE_V_WIDE else Geometry.SAFE_V_NORMAL).dp
            Box(Modifier.fillMaxSize().padding(horizontal = safeH, vertical = safeV)) {
                when (state.screen) {
                    Screen.GUIDE -> GuideScreen(state, channelListState, groupListState, timelineScroll)
                    Screen.SEARCH -> SearchScreen(state, searchListState)
                    Screen.SOURCES -> SourcesScreen(state)
                }
            }
            SheetHost(state, settingsListState)
            ToastHost(state, safeH, safeV)
        }
    }
}

@Composable
private fun SheetHost(state: GuideState, settingsListState: LazyListState) {
    val overlay = state.overlay
    var shown by remember { mutableStateOf<Overlay?>(overlay) }
    LaunchedEffect(overlay) {
        if (overlay != null) {
            shown = overlay
        } else if (shown != null) {
            if (state.reduceMotion) {
                shown = null
            } else {
                delay(Geometry.PANEL_EXIT_MS.toLong())
                if (state.overlay == null) shown = null
            }
        }
    }
    val current = overlay ?: shown ?: return
    val motion = !state.reduceMotion
    val alpha by animateFloatAsState(
        targetValue = if (overlay != null) 1f else 0f,
        animationSpec = tween(if (motion) 160 else 0),
        label = "sheetAlpha",
    )
    val slideDp by animateFloatAsState(
        targetValue = if (overlay != null) 0f else 24f,
        animationSpec = tween(if (motion) Geometry.PANEL_ENTER_MS else 0),
        label = "sheetSlide",
    )
    val wide = state.marginsWide
    val safeH = (if (wide) Geometry.SAFE_H_WIDE else Geometry.SAFE_H_NORMAL).dp
    val safeV = (if (wide) Geometry.SAFE_V_WIDE else Geometry.SAFE_V_NORMAL).dp
    Box(Modifier.fillMaxSize()) {
        Box(Modifier.fillMaxSize().background(Color.Black.copy(alpha = 0.6f * alpha)))
        Box(Modifier.fillMaxSize().padding(horizontal = safeH, vertical = safeV)) {
            Box(
                Modifier.align(Alignment.TopEnd)
                    .width(Geometry.SHEET_W.dp)
                    .fillMaxHeight()
                    .graphicsLayer {
                        this.alpha = alpha
                        translationX = slideDp.dp.toPx()
                    }
            ) {
                when (current) {
                    Overlay.SETTINGS -> SettingsSheet(state, settingsListState)
                    Overlay.DETAIL -> DetailSheet(state)
                    Overlay.LICENSES -> LicensesSheet(state)
                }
            }
        }
    }
}

@Composable
private fun ToastHost(state: GuideState, safeH: Dp, safeV: Dp) {
    val toast = state.toastMsg
    LaunchedEffect(toast?.id) {
        if (toast != null) {
            delay(Geometry.TOAST_MS)
            state.clearToast(toast.id)
        }
    }
    val alpha by animateFloatAsState(
        targetValue = if (toast != null) 1f else 0f,
        animationSpec = tween(if (state.reduceMotion) 0 else 150),
        label = "toastAlpha",
    )
    if (toast != null) {
        Box(
            Modifier.fillMaxSize().padding(horizontal = safeH, vertical = safeV),
            contentAlignment = Alignment.BottomCenter,
        ) {
            Box(
                Modifier.padding(bottom = 16.dp)
                    .widthIn(max = 480.dp)
                    .graphicsLayer { this.alpha = alpha }
                    .background(Tokens.ActionPrimaryFill, RoundedCornerShape(8.dp))
                    .padding(horizontal = 16.dp, vertical = 10.dp)
            ) {
                Text(
                    text = toast.text,
                    style = Typo.captionStrong,
                    color = Tokens.TextInverse,
                    textAlign = TextAlign.Center,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                )
            }
        }
    }
}

/** Shared left rail: 56 dp wide, four 48×48 targets, active slot marked with fill + accent bar. */
@Composable
fun Rail(state: GuideState) {
    val active = when {
        state.overlay == Overlay.SETTINGS -> RailSlot.SETTINGS
        state.screen == Screen.SEARCH -> RailSlot.SEARCH
        state.screen == Screen.SOURCES -> RailSlot.SOURCES
        else -> RailSlot.GUIDE
    }
    Column(Modifier.width(Geometry.RAIL_W.dp).fillMaxHeight()) {
        for (slot in RailSlot.entries) {
            val focused = (state.focus as? Focus.Rail)?.slot == slot
            val activeSlot = slot == active
            Box(
                Modifier.offset(x = 4.dp)
                    .size(48.dp)
                    .background(
                        when {
                            focused -> Tokens.FocusFill
                            activeSlot -> Tokens.SelectionFill
                            else -> Color.Transparent
                        },
                        RoundedCornerShape(8.dp),
                    )
                    .semantics {
                        contentDescription = slot.label
                        selected = activeSlot
                        role = Role.Tab
                    },
                contentAlignment = Alignment.Center,
            ) {
                if (activeSlot) {
                    Box(
                        Modifier.align(Alignment.CenterStart).offset(x = 3.dp).size(width = 3.dp, height = 20.dp)
                            .background(if (focused) Tokens.TextInverse else Tokens.Accent, RoundedCornerShape(2.dp))
                    )
                }
                Glyph(
                    kind = when (slot) {
                        RailSlot.SEARCH -> GlyphKind.SEARCH
                        RailSlot.GUIDE -> GlyphKind.GUIDE
                        RailSlot.SOURCES -> GlyphKind.SOURCES
                        RailSlot.SETTINGS -> GlyphKind.SETTINGS
                    },
                    size = 24.dp,
                    color = when {
                        focused -> Tokens.TextInverse
                        activeSlot -> Tokens.Accent
                        else -> Tokens.TextSecondary
                    },
                )
            }
            Spacer(Modifier.height(8.dp))
        }
        Spacer(Modifier.weight(1f))
        Box(
            Modifier.offset(x = 4.dp).size(width = 48.dp, height = 24.dp)
                .background(Tokens.BgRaised, RoundedCornerShape(12.dp)),
            contentAlignment = Alignment.Center,
        ) {
            Text("Spike", style = Typo.micro, color = Tokens.TextSecondary, maxLines = 1)
        }
        Spacer(Modifier.height(2.dp))
    }
}

/** Keep a LazyColumn item fully visible using the smallest possible scroll (no jump to top). */
suspend fun LazyListState.ensureIndexVisible(index: Int, bottomMarginPx: Int = 0) {
    if (layoutInfo.visibleItemsInfo.isEmpty()) {
        snapshotFlow { layoutInfo.visibleItemsInfo.isNotEmpty() }.first { it }
    }
    val info = layoutInfo
    val item = info.visibleItemsInfo.firstOrNull { it.index == index }
    if (item == null) {
        scrollToItem(index)
        return
    }
    val effectiveEnd = info.viewportEndOffset - bottomMarginPx
    val delta = when {
        item.offset < info.viewportStartOffset -> item.offset - info.viewportStartOffset
        item.offset + item.size > effectiveEnd -> item.offset + item.size - effectiveEnd
        else -> 0
    }
    if (delta != 0) scrollBy(delta.toFloat())
}
