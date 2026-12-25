package org.tivirust.spike.guide

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.size
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.drawIntoCanvas
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import kotlin.math.cos
import kotlin.math.sin

/**
 * Minimal icon set drawn by hand with Canvas primitives (own expression, no third-party icon
 * files or TiviMate assets are bundled). Each glyph lives in a 24×24 virtual grid.
 */
enum class GlyphKind {
    SEARCH, GUIDE, SOURCES, SETTINGS, STAR, STAR_FILL, PLAY, CHECK, CLOCK, PLUS, INFO, CLOSE,
    WARN, CHEVRON_RIGHT, LIST, TV_OFF,
}

@Composable
fun Glyph(
    kind: GlyphKind,
    size: Dp,
    color: Color,
    modifier: Modifier = Modifier,
    stroke: Float = 2f,
) {
    Canvas(modifier = modifier.size(size)) {
        val s = this.size.minDimension / 24f
        val sw = stroke * s
        fun p(x: Float, y: Float) = Offset(x * s, y * s)
        val round = Stroke(width = sw, cap = StrokeCap.Round, join = StrokeJoin.Round)
        when (kind) {
            GlyphKind.SEARCH -> {
                drawCircle(color, radius = 6.0f * s, center = p(10.4f, 10.4f), style = round)
                drawLine(color, p(15.0f, 15.0f), p(20.4f, 20.4f), strokeWidth = sw, cap = StrokeCap.Round)
            }
            GlyphKind.GUIDE -> {
                drawRoundRect(
                    color, topLeft = p(3.2f, 5.0f), size = androidx.compose.ui.geometry.Size(17.6f * s, 12.6f * s),
                    cornerRadius = androidx.compose.ui.geometry.CornerRadius(2.2f * s), style = round,
                )
                drawLine(color, p(8.4f, 20.2f), p(15.6f, 20.2f), strokeWidth = sw, cap = StrokeCap.Round)
                drawLine(color, p(12f, 17.6f), p(12f, 20.2f), strokeWidth = sw, cap = StrokeCap.Round)
            }
            GlyphKind.SOURCES -> {
                for (y in floatArrayOf(6f, 12f, 18f)) {
                    drawCircle(color, radius = 1.15f * s, center = p(4.6f, y))
                    drawLine(color, p(8.2f, y), p(20f, y), strokeWidth = sw, cap = StrokeCap.Round)
                }
            }
            GlyphKind.SETTINGS -> {
                drawCircle(color, radius = 3.1f * s, center = p(12f, 12f), style = round)
                for (i in 0 until 8) {
                    val a = Math.toRadians(i * 45.0)
                    val c = cos(a).toFloat()
                    val sn = sin(a).toFloat()
                    drawLine(
                        color,
                        Offset((12f + 6.2f * c) * s, (12f + 6.2f * sn) * s),
                        Offset((12f + 9.2f * c) * s, (12f + 9.2f * sn) * s),
                        strokeWidth = sw, cap = StrokeCap.Round,
                    )
                }
            }
            GlyphKind.STAR, GlyphKind.STAR_FILL -> {
                val path = starPath(12f * s, 12.3f * s, 9.6f * s, 4.4f * s)
                if (kind == GlyphKind.STAR_FILL) drawPath(path, color)
                else drawPath(path, color, style = Stroke(width = 1.8f * s, join = StrokeJoin.Round, cap = StrokeCap.Round))
            }
            GlyphKind.PLAY -> {
                val path = Path().apply {
                    moveTo(8.2f * s, 5.2f * s)
                    lineTo(19.2f * s, 12f * s)
                    lineTo(8.2f * s, 18.8f * s)
                    close()
                }
                drawPath(path, color)
            }
            GlyphKind.CHECK -> {
                drawPath(
                    Path().apply {
                        moveTo(5.0f * s, 12.6f * s)
                        lineTo(10.0f * s, 17.4f * s)
                        lineTo(19.0f * s, 7.0f * s)
                    },
                    color, style = round,
                )
            }
            GlyphKind.CLOCK -> {
                drawCircle(color, radius = 8.4f * s, center = p(12f, 12f), style = round)
                drawLine(color, p(12f, 7.0f), p(12f, 12.2f), strokeWidth = sw, cap = StrokeCap.Round)
                drawLine(color, p(12f, 12.2f), p(16.2f, 14.4f), strokeWidth = sw, cap = StrokeCap.Round)
            }
            GlyphKind.PLUS -> {
                drawLine(color, p(12f, 5f), p(12f, 19f), strokeWidth = sw, cap = StrokeCap.Round)
                drawLine(color, p(5f, 12f), p(19f, 12f), strokeWidth = sw, cap = StrokeCap.Round)
            }
            GlyphKind.INFO -> {
                drawCircle(color, radius = 8.6f * s, center = p(12f, 12f), style = round)
                drawCircle(color, radius = 1.25f * s, center = p(12f, 7.9f))
                drawLine(color, p(12f, 11.2f), p(12f, 16.6f), strokeWidth = sw, cap = StrokeCap.Round)
            }
            GlyphKind.CLOSE -> {
                drawLine(color, p(6.2f, 6.2f), p(17.8f, 17.8f), strokeWidth = sw, cap = StrokeCap.Round)
                drawLine(color, p(17.8f, 6.2f), p(6.2f, 17.8f), strokeWidth = sw, cap = StrokeCap.Round)
            }
            GlyphKind.WARN -> {
                drawCircle(color, radius = 8.6f * s, center = p(12f, 12f), style = round)
                drawLine(color, p(12f, 7.6f), p(12f, 12.8f), strokeWidth = sw, cap = StrokeCap.Round)
                drawCircle(color, radius = 1.25f * s, center = p(12f, 16.2f))
            }
            GlyphKind.CHEVRON_RIGHT -> {
                drawPath(
                    Path().apply {
                        moveTo(9.0f * s, 5.5f * s)
                        lineTo(15.5f * s, 12f * s)
                        lineTo(9.0f * s, 18.5f * s)
                    },
                    color, style = round,
                )
            }
            GlyphKind.LIST -> {
                for (y in floatArrayOf(6f, 12f, 18f)) {
                    drawCircle(color, radius = 1.2f * s, center = p(4.5f, y))
                    drawLine(color, p(8.0f, y), p(19.5f, y), strokeWidth = sw, cap = StrokeCap.Round)
                }
            }
            GlyphKind.TV_OFF -> {
                drawRoundRect(
                    color, topLeft = p(3.2f, 5.0f), size = androidx.compose.ui.geometry.Size(17.6f * s, 12.6f * s),
                    cornerRadius = androidx.compose.ui.geometry.CornerRadius(2.2f * s), style = round,
                )
                drawLine(color, p(4.5f, 4.5f), p(19.5f, 19.5f), strokeWidth = sw, cap = StrokeCap.Round)
            }
        }
    }
}

private fun starPath(cx: Float, cy: Float, outer: Float, inner: Float): Path {
    val path = Path()
    for (i in 0 until 10) {
        val r = if (i % 2 == 0) outer else inner
        val a = Math.toRadians(-90.0 + i * 36.0)
        val x = cx + (r * cos(a)).toFloat()
        val y = cy + (r * sin(a)).toFloat()
        if (i == 0) path.moveTo(x, y) else path.lineTo(x, y)
    }
    path.close()
    return path
}
