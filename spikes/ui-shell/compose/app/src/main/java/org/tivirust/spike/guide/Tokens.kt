package org.tivirust.spike.guide

import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/**
 * Design tokens transcribed from docs/visual-spec.md §3 for the UI-shell spike.
 * The spec is the source of truth; this object is the single place where the prototype
 * maps its names to values.
 */
object Tokens {
    // §3.1.1 surfaces
    val BgBase = Color(0xFF101316)
    val BgSurface = Color(0xFF1D2023)
    val BgRaised = Color(0xFF2B2E31)
    val BgInset = Color(0xFF060809)
    val BgPressed = Color(0xFF333B45)
    val SelectionFill = Color(0xFF23384F)
    val FocusFill = Color(0xFFE1E3E5)
    val FocusRing = Color(0xFFFFFFFF)
    val FocusEdge = Color(0xFF060809)
    val SkeletonBase = Color(0xFF2E3740)
    val SkeletonHighlight = Color(0xFF414D59)

    // §3.1.2 text
    val TextPrimary = Color(0xFFE8EBEE)
    val TextSecondary = Color(0xFFB4BEC9)
    val TextTertiary = Color(0xFF9CA7B3)
    val TextDisabled = Color(0xFF8C97A3)
    val TextInverse = Color(0xFF0B0E12)
    val TextOnAccent = Color(0xFF06121E)
    val TextOnMedia = Color(0xFFFFFFFF)

    // §3.1.3 action / focus
    val ActionPrimaryFill = Color(0xFFE1E3E5)
    val ActionPrimaryPressed = Color(0xFFC9CED4)
    val ActionPrimaryFg = Color(0xFF0B0E12)
    val ActionSecondaryFill = Color(0xFF2B2E31)
    val ActionSecondaryFg = Color(0xFFE8EBEE)

    // §3.1.4 accent / semantic
    val Accent = Color(0xFF90CAF9)
    val AccentPressed = Color(0xFF6FB3E8)
    val AccentSubtle = Color(0xFF15324A)
    val AccentOnSubtle = Color(0xFFCDE9FF)
    val Danger = Color(0xFFFF8A85)
    val DangerSubtle = Color(0xFF3B1C1F)
    val DangerOnSubtle = Color(0xFFFFC5C0)
    val Success = Color(0xFF34D399)
    val SuccessSubtle = Color(0xFF10342A)
    val SuccessOnSubtle = Color(0xFF9CF0CE)
    val Warning = Color(0xFFFBBF24)
    val WarningSubtle = Color(0xFF3A2B0F)
    val WarningOnSubtle = Color(0xFFFFE2A6)

    // §3.1.5 borders
    val BorderSubtle = Color(0xFF363F49)
    val BorderControl = Color(0xFF77828E)

    // §3.1.1 bg.scrim: black at 60 % over the app
    val Scrim = Color(0x99000000)
}

/** Typographic scale from docs/visual-spec.md §3.2. System sans-serif (Roboto on the AOSP image). */
object Typo {
    private const val FAMILY_NOTE = "" // Roboto is provided by the system; no font is bundled.

    private fun style(size: Int, line: Int, weight: FontWeight, tabular: Boolean = false) = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = weight,
        fontSize = size.sp,
        lineHeight = line.sp,
        fontFeatureSettings = if (tabular) "tnum" else null,
    )

    val display = style(44, 52, FontWeight.Medium)
    val title = style(32, 40, FontWeight.Medium)
    val heading = style(24, 32, FontWeight.Medium)
    val body = style(20, 28, FontWeight.Normal)
    val bodyStrong = style(20, 28, FontWeight.Medium)
    val caption = style(16, 24, FontWeight.Normal)
    val captionStrong = style(16, 24, FontWeight.Medium)
    val captionStrongTabular = style(16, 24, FontWeight.Medium, tabular = true)
    val micro = style(14, 20, FontWeight.Medium)
    val microTabular = style(14, 20, FontWeight.Medium, tabular = true)
}

/** Geometry constants from docs/visual-spec.md §4 (in dp). */
object Geometry {
    const val SAFE_H_NORMAL = 48f
    const val SAFE_V_NORMAL = 27f
    const val SAFE_H_WIDE = 64f
    const val SAFE_V_WIDE = 36f
    const val RAIL_W = 56f
    const val GROUPS_W = 180f
    const val CHANNEL_W = 224f
    const val ROW_PITCH = 48f
    const val CELL_H = 44f
    const val ROW_GAP = 4f
    const val PREVIEW_W = 256f
    const val PREVIEW_H = 144f
    const val INFO_X = 268f // inside the top row: 256 preview + 12 gap
    const val TOP_Y = 0f
    const val HEADER_Y = 152f
    const val HEADER_H = 28f
    const val ROWS_Y = 184f
    const val SHEET_W = 360f
    const val SHEET_H_NORMAL = 486f
    const val SHEET_H_WIDE = 468f
    const val FOCUS_EDGE_W = 2f
    const val FOCUS_RING_W = 3f
    const val FOCUS_GAP = 2f
    const val PANEL_ENTER_MS = 180
    const val PANEL_EXIT_MS = 140
    const val HSCROLL_MS = 140
    const val TOAST_MS = 3600L
    const val MINUTE_DP = 4f // 4 dp per minute → 240 dp per hour
    const val MIN_CELL_W = 48f
}
