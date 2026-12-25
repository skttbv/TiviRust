package org.tivirust.spike.playback

import android.app.Activity
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import android.util.TypedValue
import android.view.WindowManager
import android.widget.TextView
import androidx.media3.common.AudioAttributes
import androidx.media3.common.C
import androidx.media3.common.Format
import androidx.media3.common.MediaItem
import androidx.media3.common.ParserException
import androidx.media3.common.PlaybackException
import androidx.media3.common.Player
import androidx.media3.common.TrackSelectionOverride
import androidx.media3.common.Tracks
import androidx.media3.common.VideoSize
import androidx.media3.common.util.UnstableApi
import androidx.media3.datasource.DefaultHttpDataSource
import androidx.media3.datasource.HttpDataSource
import androidx.media3.exoplayer.DecoderReuseEvaluation
import androidx.media3.exoplayer.ExoPlayer
import androidx.media3.exoplayer.analytics.AnalyticsListener
import androidx.media3.exoplayer.hls.HlsMediaSource
import androidx.media3.exoplayer.source.DefaultMediaSourceFactory
import androidx.media3.exoplayer.source.LoadEventInfo
import androidx.media3.exoplayer.source.MediaLoadData
import androidx.media3.exoplayer.source.MediaSource
import androidx.media3.exoplayer.trackselection.DefaultTrackSelector
import androidx.media3.exoplayer.upstream.DefaultLoadErrorHandlingPolicy
import androidx.media3.ui.PlayerView
import org.json.JSONArray
import org.json.JSONObject
import java.io.IOException
import java.net.SocketTimeoutException
import java.net.UnknownHostException
import java.util.Locale

/**
 * Harness de reproducción de la spike S7 (AG-002/AG-009). NO es la app de producto.
 *
 * Una ejecución = un intent -> un `run_id` -> eventos `tivirust.playback.evidence.v1` por
 * logcat (tag `TiviRustPlayback`, prefijo `TIVIRUST_EVIDENCE `) y por
 * `files/runs/<run_id>.jsonl` (+ `files/runs/<run_id>.summary.json`).
 *
 * Comportamiento:
 *  - `url` acabada en `.m3u8` -> HlsMediaSource con DefaultHttpDataSource.Factory y
 *    DefaultLoadErrorHandlingPolicy estándar; resto -> DefaultMediaSourceFactory (MP4/TS).
 *  - `duration_ms` es el tope desde el inicio de la ejecución. Al alcanzarlo: `summary` con
 *    result TIMEOUT / end_reason "timeout" y fin de la Activity.
 *  - `loop=true`: en STATE_ENDED -> evento `loop_restart`, seekTo(0) + play(), loops++,
 *    hasta el tope. `loop=false`: en STATE_ENDED -> `ended` + `summary` ENDED y fin.
 *  - Error de Media3 (`onPlayerError`): `error` + `summary` ERROR; nunca crashea.
 *  - Errores de carga no fatales: `load_error` (AnalyticsListener.onLoadError), con
 *    retryCount observado en onLoadStarted y contador `load_error_count` en el summary.
 */
class PlaybackActivity : Activity(), Player.Listener {

    private class RunState(
        val config: RunConfig,
        val startedAtElapsed: Long,
        val startedAtEpoch: Long,
    ) {
        var url: String? = null
        var sourceType: String = "progressive"
        var prepareAtElapsed: Long = -1L
        var firstFrameElapsed: Long = -1L
        var timeToFirstFrameMs: Long? = null
        var playbackState: Int = Player.STATE_IDLE
        var isBuffering: Boolean = false
        var isPlaying: Boolean = false
        var playWhenReady: Boolean = false
        var loops: Int = 0
        var droppedFrames: Int = 0
        var droppedPending: Int = 0
        var lastDroppedEmitAt: Long = 0L
        var maxPositionMs: Long = 0L
        var loadErrorCount: Int = 0
        var loadErrorCanceledCount: Int = 0
        var loadErrorTotal: Int = 0
        var retryStarts: Int = 0
        var maxRetryCount: Int = 0
        var playbackEnded: Boolean = false
        var finalized: Boolean = false
        var lastStateKey: String = ""
        var nextHeartbeatAtElapsed: Long = 0L
        val memorySamples: MutableList<MemorySample> = ArrayList()
        var errorInfo: JSONObject? = null
        var appliedAudioKey: String? = null
        var appliedTextKey: String? = null
    }

    private lateinit var playerView: PlayerView
    private lateinit var overlayView: TextView
    private val mainHandler = Handler(Looper.getMainLooper())
    private var player: ExoPlayer? = null
    private var trackSelector: DefaultTrackSelector? = null
    private var evidence: EvidenceLogger? = null
    private var activeRun: RunState? = null

    /** Último retryCount visto en onLoadStarted por loadTaskId (Media3 1.6.1 no lo da en onLoadError). */
    private val retryCounts = HashMap<Long, Int>()

    // ---------------------------------------------------------------------------------------------
    // Ciclo de vida
    // ---------------------------------------------------------------------------------------------

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        setShowWhenLocked(true)
        setTurnScreenOn(true)
        setContentView(R.layout.activity_playback)

        playerView = findViewById(R.id.player_view)
        overlayView = findViewById(R.id.overlay)
        playerView.useController = false
        playerView.subtitleView?.let { subtitleView ->
            // Subtítulos propios legibles en 1080p: tamaño fijo grande, sin estilos embebidos.
            subtitleView.setApplyEmbeddedStyles(false)
            subtitleView.setApplyEmbeddedFontSizes(false)
            subtitleView.setFixedTextSize(TypedValue.COMPLEX_UNIT_SP, 24f)
        }

        startRun(intent)
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        // launchMode="singleTask": si llega un escenario nuevo con una ejecución en curso, se
        // cierra la anterior de forma ordenada (STOPPED/"replaced") y se arranca la nueva.
        val current = activeRun
        if (current != null && !current.finalized) {
            finalizeRun(current, "STOPPED", "replaced", finishActivity = false)
        }
        startRun(intent)
    }

    @Suppress("DEPRECATION", "OVERRIDE_DEPRECATION")
    override fun onBackPressed() {
        val run = activeRun
        if (run != null && !run.finalized) {
            finalizeRun(run, "STOPPED", "stopped", finishActivity = true)
        } else {
            super.onBackPressed()
        }
    }

    override fun onDestroy() {
        val run = activeRun
        if (run != null && !run.finalized) {
            // Cierre no ordenado (p. ej. el sistema mata la Activity): dejar constancia si se puede.
            finalizeRun(run, "STOPPED", "destroyed", finishActivity = false)
        } else {
            releasePlayer()
        }
        mainHandler.removeCallbacksAndMessages(null)
        super.onDestroy()
    }

    // Nota: no se entra en modo inmersivo (hide system bars) a propósito. En Android 15 el
    // primer hide con BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE muestra el diálogo de sistema
    // «Viewing full screen», que taparía vídeo/subtítulos en la captura. El tema ya oculta la
    // barra de estado con windowFullscreen; la barra de navegación queda visible (spike, no UI
    // de producto).

    // ---------------------------------------------------------------------------------------------
    // Arranque de una ejecución
    // ---------------------------------------------------------------------------------------------

    private fun startRun(intent: Intent) {
        releasePlayer()
        retryCounts.clear()
        mainHandler.removeCallbacksAndMessages(null)

        val config = RunConfig.fromIntent(intent)
        val startedAtElapsed = SystemClock.elapsedRealtime()
        val startedAtEpoch = System.currentTimeMillis()
        val logger = EvidenceLogger(config.runId, filesDir)
        evidence = logger
        val run = RunState(config, startedAtElapsed, startedAtEpoch)
        activeRun = run

        val rawUrl = config.rawUrl
        val safeUrl = UrlPolicy.sanitize(rawUrl)
        run.url = safeUrl
        run.sourceType = if (safeUrl != null && UrlPolicy.isHls(safeUrl)) "hls" else "progressive"
        val safeSubtitleUrl = UrlPolicy.sanitize(config.subtitleUrl)

        val extras = JSONObject()
            .put("scenario", config.scenario)
            .put("url", safeUrl ?: JSONObject.NULL)
            .put("run_id", config.runId)
            .put("duration_ms", config.durationMs)
            .put("loop", config.loop)
            .put("audio_lang", config.audioLang ?: JSONObject.NULL)
            .put("text_lang", config.textLang ?: JSONObject.NULL)
            .put("text_enabled", config.textEnabled)
            .put("heartbeat_ms", config.heartbeatMs)
            .put("subtitle_url", safeSubtitleUrl ?: JSONObject.NULL)

        val runStart = JSONObject()
            .put("ts", startedAtEpoch)
            .put("event", "run_start")
            .put("scenario", config.scenario)
            .put("url", safeUrl ?: JSONObject.NULL)
            .put("duration_ms", config.durationMs)
            .put("loop", config.loop)
            .put("audio_lang", config.audioLang ?: JSONObject.NULL)
            .put("text_lang", config.textLang ?: JSONObject.NULL)
            .put("text_enabled", config.textEnabled)
            .put("heartbeat_ms", config.heartbeatMs)
            .put("source_type", run.sourceType)
            .put("app_version", BuildConfig.VERSION_NAME)
            .put("version_code", BuildConfig.VERSION_CODE)
            .put("media3_version", BuildConfig.MEDIA3_VERSION)
            .put("device", deviceSnapshot(this))
            .put("extras", extras)
        if (config.notes != null) runStart.put("notes", config.notes)
        logger.emit(runStart)

        if (rawUrl == null) {
            failHarness(
                run,
                code = -1001,
                codeName = "MISSING_URL",
                message = "Missing required intent extra 'url'"
            )
            return
        }
        if (safeUrl == null) {
            failHarness(
                run,
                code = -1002,
                codeName = "URL_NOT_ALLOWED",
                message = "URL rejected by synthetic-only policy: only loopback and .invalid/.test hosts are allowed"
            )
            return
        }

        // --- reproductor y selector de pistas estándar -----------------------------------------
        val selector = DefaultTrackSelector(this)
        trackSelector = selector
        selector.setParameters(
            selector.buildUponParameters()
                .setPreferredAudioLanguage(config.audioLang)
                // El texto se elige explícitamente en onTracksChanged (pista autoral, no CEA-608
                // por defecto); hasta entonces queda deshabilitado para no auto-seleccionar
                // pistas de captioning no deseadas.
                .setPreferredTextLanguage(null)
                .setSelectUndeterminedTextLanguage(false)
                .setTrackTypeDisabled(C.TRACK_TYPE_TEXT, true)
        )

        val exo = try {
            ExoPlayer.Builder(this)
                .setTrackSelector(selector)
                // Sin gestión de audio focus: el harness no debe pausarse por cambios de foco.
                .setAudioAttributes(
                    AudioAttributes.Builder()
                        .setUsage(C.USAGE_MEDIA)
                        .setContentType(C.AUDIO_CONTENT_TYPE_MOVIE)
                        .build(),
                    false
                )
                .build()
        } catch (t: Throwable) {
            val ev = harnessErrorEvent(
                run,
                code = -1010,
                codeName = "PLAYER_INIT_FAILED",
                message = "ExoPlayer.Builder failed: " + Sanitizer.text(t.javaClass.name + ": " + t.message, 200)
            )
            run.errorInfo = errorInfo(ev)
            logger.emit(ev)
            finalizeRun(run, "ERROR", "error", finishActivity = true)
            return
        }
        player = exo
        exo.addListener(this)
        exo.addAnalyticsListener(analyticsListener)
        playerView.player = exo

        val mediaItemBuilder = MediaItem.Builder()
            .setUri(safeUrl)
            .setMediaId(config.scenario)
        if (safeSubtitleUrl != null) {
            // Extensión opcional (no está en el contrato mínimo del PLAN): sidecar SRT/WebVTT para S10.
            val lower = safeSubtitleUrl.lowercase(Locale.ROOT)
            val mime = when {
                lower.endsWith(".srt") -> "application/x-subrip"
                lower.endsWith(".vtt") -> "text/vtt"
                else -> "text/vtt"
            }
            val subtitle = MediaItem.SubtitleConfiguration.Builder(Uri.parse(safeSubtitleUrl))
                .setMimeType(mime)
                .setLanguage(config.textLang ?: "und")
                .setLabel("sidecar")
                .setSelectionFlags(C.SELECTION_FLAG_DEFAULT)
                .build()
            mediaItemBuilder.setSubtitleConfigurations(listOf(subtitle))
        }
        val mediaItem = mediaItemBuilder.build()

        val mediaSource: MediaSource = if (run.sourceType == "hls") {
            HlsMediaSource.Factory(DefaultHttpDataSource.Factory())
                .setLoadErrorHandlingPolicy(DefaultLoadErrorHandlingPolicy())
                .createMediaSource(mediaItem)
        } else {
            DefaultMediaSourceFactory(this)
                .setLoadErrorHandlingPolicy(DefaultLoadErrorHandlingPolicy())
                .createMediaSource(mediaItem)
        }

        exo.setMediaSource(mediaSource)
        run.prepareAtElapsed = SystemClock.elapsedRealtime()
        val prepareEvent = JSONObject()
            .put("event", "prepare")
            .put("elapsed_ms", run.prepareAtElapsed - run.startedAtElapsed)
            .put("source_type", run.sourceType)
            .put("data_source", if (run.sourceType == "hls") "DefaultHttpDataSource.Factory" else "DefaultMediaSourceFactory")
            .put("load_error_handling_policy", "DefaultLoadErrorHandlingPolicy")
            .put("connect_timeout_ms", 8000)
            .put("read_timeout_ms", 8000)
            .put("media3_version", BuildConfig.MEDIA3_VERSION)
            .put("audio_lang_pref", config.audioLang ?: JSONObject.NULL)
            .put("text_lang_pref", config.textLang ?: JSONObject.NULL)
            .put("text_enabled", config.textEnabled)
        exo.prepare()
        exo.play()
        logger.emit(prepareEvent)

        run.nextHeartbeatAtElapsed = run.startedAtElapsed + FIRST_HEARTBEAT_DELAY_MS
        mainHandler.postDelayed(tickRunnable, TICK_MS)
        mainHandler.postDelayed(timeoutRunnable, config.durationMs)
        updateOverlay(run, 0L, SystemClock.elapsedRealtime())
    }

    // ---------------------------------------------------------------------------------------------
    // Tick periódico, heartbeat y timeout
    // ---------------------------------------------------------------------------------------------

    private val tickRunnable = object : Runnable {
        override fun run() {
            val run = activeRun ?: return
            if (run.finalized) return
            val exo = player ?: return
            val now = SystemClock.elapsedRealtime()
            val pos = safePosition(exo)
            if (pos > run.maxPositionMs) run.maxPositionMs = pos
            run.playbackState = exo.playbackState
            run.isBuffering = exo.playbackState == Player.STATE_BUFFERING
            run.isPlaying = exo.isPlaying
            run.playWhenReady = exo.playWhenReady
            updateOverlay(run, pos, now)
            if (now >= run.nextHeartbeatAtElapsed) {
                emitHeartbeat(run, now, pos)
                while (run.nextHeartbeatAtElapsed <= now) {
                    run.nextHeartbeatAtElapsed += run.config.heartbeatMs
                }
            }
            if (!run.finalized && activeRun === run) {
                mainHandler.postDelayed(this, TICK_MS)
            }
        }
    }

    private val timeoutRunnable = Runnable {
        val run = activeRun ?: return@Runnable
        if (run.finalized) return@Runnable
        val exo = player
        if (exo != null) {
            val pos = safePosition(exo)
            if (pos > run.maxPositionMs) run.maxPositionMs = pos
            run.playbackState = exo.playbackState
            run.isBuffering = exo.playbackState == Player.STATE_BUFFERING
            run.isPlaying = exo.isPlaying
            run.playWhenReady = exo.playWhenReady
        }
        finalizeRun(run, "TIMEOUT", "timeout", finishActivity = true)
    }

    private fun emitHeartbeat(run: RunState, nowElapsed: Long, positionMs: Long) {
        val sample = ProcessMetrics.sample(this)
        run.memorySamples.add(sample)
        val exo = player
        val tracks = exo?.currentTracks
        val mediaDuration = exo?.duration?.takeIf { it != C.TIME_UNSET && it >= 0L }
        val heartbeat = JSONObject()
            .put("event", "heartbeat")
            .put("elapsed_ms", nowElapsed - run.startedAtElapsed)
            .put("position_ms", positionMs)
            .put("max_position_ms", run.maxPositionMs)
            .put("media_duration_ms", mediaDuration ?: JSONObject.NULL)
            .put("playback_state", run.playbackState)
            .put("state", stateName(run.playbackState))
            .put("is_playing", run.isPlaying)
            .put("is_buffering", run.isBuffering)
            .put("play_when_ready", run.playWhenReady)
            .put("dropped_frames", run.droppedFrames)
            .put("loops", run.loops)
            .put("load_error_count", run.loadErrorCount)
            .put("retries", run.retryStarts)
            .put("selected_tracks", selectedTracksJson(tracks))
            .put("memory", memoryObject(sample))
            .put("cpu_seconds", ProcessMetrics.round3(sample.cpuSeconds))
        evidence?.emit(heartbeat)
    }

    // ---------------------------------------------------------------------------------------------
    // Player.Listener
    // ---------------------------------------------------------------------------------------------

    override fun onPlaybackStateChanged(playbackState: Int) {
        val run = activeRun ?: return
        if (run.finalized) return
        emitStateIfChanged(run, "playback_state_changed")
        if (playbackState == Player.STATE_ENDED) {
            handleEnded(run)
        }
    }

    override fun onPlayWhenReadyChanged(playWhenReady: Boolean, reason: Int) {
        val run = activeRun ?: return
        if (run.finalized) return
        emitStateIfChanged(run, "play_when_ready_changed")
    }

    override fun onIsPlayingChanged(isPlaying: Boolean) {
        val run = activeRun ?: return
        if (run.finalized) return
        emitStateIfChanged(run, "is_playing_changed")
    }

    override fun onTracksChanged(tracks: Tracks) {
        val run = activeRun ?: return
        if (run.finalized) return
        if (tracks.groups.isEmpty()) return
        emitTracks(run, tracks)
        applyTrackPreferences(run, tracks)
    }

    @Suppress("DEPRECATION")
    override fun onVideoSizeChanged(videoSize: VideoSize) {
        val run = activeRun ?: return
        if (run.finalized) return
        val event = JSONObject()
            .put("event", "video_size")
            .put("elapsed_ms", SystemClock.elapsedRealtime() - run.startedAtElapsed)
            .put("width", videoSize.width)
            .put("height", videoSize.height)
            .put("unapplied_rotation_degrees", videoSize.unappliedRotationDegrees)
            .put("pixel_width_height_ratio", videoSize.pixelWidthHeightRatio.toDouble())
        evidence?.emit(event)
    }

    override fun onPlayerError(error: PlaybackException) {
        val run = activeRun ?: return
        if (run.finalized) return
        val now = SystemClock.elapsedRealtime()
        val exo = player
        val pos = safePosition(exo)
        if (pos > run.maxPositionMs) run.maxPositionMs = pos
        val event = buildPlayerErrorEvent(run, error, now, pos)
        run.errorInfo = errorInfo(event)
        evidence?.emit(event)
        finalizeRun(run, "ERROR", "error", finishActivity = true)
    }

    // ---------------------------------------------------------------------------------------------
    // AnalyticsListener: first frame, dropped frames, load errors, formatos de entrada
    // ---------------------------------------------------------------------------------------------

    private val analyticsListener = object : AnalyticsListener {
        override fun onRenderedFirstFrame(
            eventTime: AnalyticsListener.EventTime,
            output: Any,
            renderTimeMs: Long,
        ) {
            val run = activeRun ?: return
            if (run.finalized || run.firstFrameElapsed >= 0L) return
            val now = SystemClock.elapsedRealtime()
            val frameAt = if (renderTimeMs > 0L) renderTimeMs else now
            val startup = (frameAt - run.startedAtElapsed).coerceAtLeast(0L)
            val fromPrepare = if (run.prepareAtElapsed > 0L) {
                (frameAt - run.prepareAtElapsed).coerceAtLeast(0L)
            } else {
                null
            }
            run.firstFrameElapsed = frameAt
            run.timeToFirstFrameMs = fromPrepare
            val event = JSONObject()
                .put("event", "first_frame")
                .put("elapsed_ms", now - run.startedAtElapsed)
                .put("startup_ms", startup)
                .put("time_to_first_frame_ms", fromPrepare ?: JSONObject.NULL)
                .put("first_frame_ms", startup)
                .put("render_time_ms", renderTimeMs)
                .put("loops", run.loops)
                .put("used_first_frame", startup)
            evidence?.emit(event)
        }

        override fun onDroppedVideoFrames(
            eventTime: AnalyticsListener.EventTime,
            droppedFrames: Int,
            elapsedMs: Long,
        ) {
            val run = activeRun ?: return
            if (run.finalized || droppedFrames <= 0) return
            // Media3 1.6.1: droppedFrames = frames perdidos DESDE la última llamada; acumulamos.
            run.droppedFrames += droppedFrames
            run.droppedPending += droppedFrames
            val now = SystemClock.elapsedRealtime()
            if (now - run.lastDroppedEmitAt >= DROPPED_EMIT_MIN_INTERVAL_MS) {
                val delta = run.droppedPending
                run.droppedPending = 0
                run.lastDroppedEmitAt = now
                val event = JSONObject()
                    .put("event", "dropped_frames")
                    .put("elapsed_ms", now - run.startedAtElapsed)
                    .put("dropped_frames", run.droppedFrames)
                    .put("delta", delta)
                    .put("elapsed_ms_reported", elapsedMs)
                    .put("position_ms", safePosition(player))
                    .put("loops", run.loops)
                evidence?.emit(event)
            }
        }

        override fun onLoadStarted(
            eventTime: AnalyticsListener.EventTime,
            loadEventInfo: LoadEventInfo,
            mediaLoadData: MediaLoadData,
            retryCount: Int,
        ) {
            val run = activeRun ?: return
            if (run.finalized) return
            retryCounts[loadEventInfo.loadTaskId] = retryCount
            if (retryCount > 0) {
                run.retryStarts += 1
                if (retryCount > run.maxRetryCount) run.maxRetryCount = retryCount
            }
        }

        override fun onLoadError(
            eventTime: AnalyticsListener.EventTime,
            loadEventInfo: LoadEventInfo,
            mediaLoadData: MediaLoadData,
            error: IOException,
            wasCanceled: Boolean,
        ) {
            val run = activeRun ?: return
            if (run.finalized) return
            val now = SystemClock.elapsedRealtime()
            run.loadErrorTotal += 1
            if (wasCanceled) {
                run.loadErrorCanceledCount += 1
            } else {
                run.loadErrorCount += 1
            }
            val chain = causeChain(error)
            val retryCount = retryCounts[loadEventInfo.loadTaskId]
            val httpStatus = chain.filterIsInstance<HttpDataSource.InvalidResponseCodeException>()
                .firstOrNull()?.responseCode
            val category = classifyLoadError(error, chain)
            val uri = UrlPolicy.sanitize(loadEventInfo.uri?.toString())
            val topClass = error.javaClass.name
            val event = JSONObject()
                .put("event", "load_error")
                .put("elapsed_ms", now - run.startedAtElapsed)
                .put(
                    "elapsed_since_prepare_ms",
                    if (run.prepareAtElapsed > 0L) now - run.prepareAtElapsed else JSONObject.NULL
                )
                .put("uri", uri ?: "<url-redacted>")
                .put("data_type", mediaLoadData.dataType)
                .put("data_type_name", dataTypeName(mediaLoadData.dataType))
                .put("dataType", mediaLoadData.dataType)
                .put("track_type", mediaLoadData.trackType)
                .put("track_type_name", trackTypeName(mediaLoadData.trackType))
                .put("error_class", topClass)
                .put("error_type", error.javaClass.simpleName ?: topClass)
                .put("error_category", category)
                .put("http_status", httpStatus ?: JSONObject.NULL)
                .put("response_code", httpStatus ?: JSONObject.NULL)
                .put("message", Sanitizer.text(error.message, 300))
                .put("was_canceled", wasCanceled)
                .put("retry_count", retryCount ?: JSONObject.NULL)
                .put("retryCount", retryCount ?: JSONObject.NULL)
                .put("retry_count_source", if (retryCount != null) "onLoadStarted" else "unavailable")
                .put("load_task_id", loadEventInfo.loadTaskId)
                .put("load_duration_ms", loadEventInfo.loadDurationMs)
                .put("bytes_loaded", loadEventInfo.bytesLoaded)
                .put("load_error_count", run.loadErrorCount)
                .put("load_error_total", run.loadErrorTotal)
                .put("position_ms", safePosition(player))
            evidence?.emit(event)
        }

        override fun onAudioInputFormatChanged(
            eventTime: AnalyticsListener.EventTime,
            format: Format,
            decoderReuseEvaluation: DecoderReuseEvaluation?,
        ) {
            val run = activeRun ?: return
            if (run.finalized) return
            val event = JSONObject()
                .put("event", "audio_input_format")
                .put("elapsed_ms", SystemClock.elapsedRealtime() - run.startedAtElapsed)
                .put("format", formatJson(format, -1, null))
                .put("decoder_name", decoderReuseEvaluation?.decoderName ?: JSONObject.NULL)
                .put("loops", run.loops)
            evidence?.emit(event)
        }

        override fun onVideoInputFormatChanged(
            eventTime: AnalyticsListener.EventTime,
            format: Format,
            decoderReuseEvaluation: DecoderReuseEvaluation?,
        ) {
            val run = activeRun ?: return
            if (run.finalized) return
            val event = JSONObject()
                .put("event", "video_input_format")
                .put("elapsed_ms", SystemClock.elapsedRealtime() - run.startedAtElapsed)
                .put("format", formatJson(format, -1, null))
                .put("decoder_name", decoderReuseEvaluation?.decoderName ?: JSONObject.NULL)
                .put("loops", run.loops)
            evidence?.emit(event)
        }
    }

    // ---------------------------------------------------------------------------------------------
    // Estado, fin natural, loop y errores
    // ---------------------------------------------------------------------------------------------

    private fun emitStateIfChanged(run: RunState, reason: String) {
        val exo = player ?: return
        if (run.finalized) return
        val now = SystemClock.elapsedRealtime()
        val pos = safePosition(exo)
        if (pos > run.maxPositionMs) run.maxPositionMs = pos
        run.playbackState = exo.playbackState
        // Media3 1.6.1 no expone Player.isBuffering/onIsBufferingChanged: se deriva del estado.
        run.isBuffering = exo.playbackState == Player.STATE_BUFFERING
        run.isPlaying = exo.isPlaying
        run.playWhenReady = exo.playWhenReady
        val key = "${exo.playbackState}|${run.isBuffering}|${exo.isPlaying}|${exo.playWhenReady}|${exo.playbackSuppressionReason}"
        if (key == run.lastStateKey) return
        run.lastStateKey = key
        val event = JSONObject()
            .put("event", "state")
            .put("reason", reason)
            .put("elapsed_ms", now - run.startedAtElapsed)
            .put("playback_state", exo.playbackState)
            .put("state", stateName(exo.playbackState))
            .put("is_buffering", run.isBuffering)
            .put("is_playing", exo.isPlaying)
            .put("play_when_ready", exo.playWhenReady)
            .put("playback_suppression_reason", exo.playbackSuppressionReason)
            .put("position_ms", pos)
            .put("dropped_frames", run.droppedFrames)
            .put("loops", run.loops)
        evidence?.emit(event)
    }

    private fun handleEnded(run: RunState) {
        if (run.finalized) return
        run.playbackEnded = true
        val now = SystemClock.elapsedRealtime()
        val exo = player
        val pos = safePosition(exo)
        if (pos > run.maxPositionMs) run.maxPositionMs = pos

        if (run.config.loop) {
            run.loops += 1
            val event = JSONObject()
                .put("event", "loop_restart")
                .put("loop", run.loops)
                .put("loops", run.loops)
                .put("elapsed_ms", now - run.startedAtElapsed)
                .put("position_ms", 0)
                .put("max_position_ms", run.maxPositionMs)
                .put("dropped_frames", run.droppedFrames)
                .put("startup_ms", startupMs(run) ?: JSONObject.NULL)
            evidence?.emit(event)
            if (exo != null && !run.finalized) {
                exo.seekTo(0L)
                exo.play()
            }
            return
        }

        val event = JSONObject()
            .put("event", "ended")
            .put("elapsed_ms", now - run.startedAtElapsed)
            .put("position_ms", pos)
            .put("max_position_ms", run.maxPositionMs)
            .put("playback_state", exo?.playbackState ?: Player.STATE_ENDED)
            .put("state", stateName(exo?.playbackState ?: Player.STATE_ENDED))
            .put("playback_ended", true)
            .put("loops", run.loops)
            .put("dropped_frames", run.droppedFrames)
            .put("startup_ms", startupMs(run) ?: JSONObject.NULL)
            .put("time_to_first_frame_ms", run.timeToFirstFrameMs ?: JSONObject.NULL)
            .put("load_error_count", run.loadErrorCount)
        evidence?.emit(event)
        finalizeRun(run, "ENDED", "ended", finishActivity = true)
    }

    private fun buildPlayerErrorEvent(
        run: RunState,
        error: PlaybackException,
        nowElapsed: Long,
        positionMs: Long,
    ): JSONObject {
        val chain = causeChain(error)
        val causeArray = JSONArray()
        for (throwable in chain) {
            causeArray.put(
                JSONObject()
                    .put("class", throwable.javaClass.name)
                    .put("message", Sanitizer.text(throwable.message, 400))
            )
        }
        val httpStatus = chain.filterIsInstance<HttpDataSource.InvalidResponseCodeException>()
            .firstOrNull()?.responseCode
        val category = classifyPlayerError(error, chain)
        val event = JSONObject()
            .put("event", "error")
            .put("error_code", error.errorCode)
            .put("error_code_name", error.errorCodeName)
            .put("error_category", category)
            .put("message", Sanitizer.text(error.message, 500))
            .put("cause_chain", causeArray)
            .put("root_cause_class", chain.lastOrNull()?.javaClass?.name ?: JSONObject.NULL)
            .put("elapsed_ms", nowElapsed - run.startedAtElapsed)
            .put(
                "elapsed_since_prepare_ms",
                if (run.prepareAtElapsed > 0L) nowElapsed - run.prepareAtElapsed else JSONObject.NULL
            )
            .put("position_ms", positionMs)
            .put("max_position_ms", run.maxPositionMs)
            .put("playback_state", player?.playbackState ?: run.playbackState)
            .put("state", stateName(player?.playbackState ?: run.playbackState))
            .put("playback_ended", run.playbackEnded)
            .put("startup_ms", startupMs(run) ?: JSONObject.NULL)
            .put("dropped_frames", run.droppedFrames)
            .put("loops", run.loops)
            .put("load_error_count", run.loadErrorCount)
            .put("load_error_total", run.loadErrorTotal)
        if (httpStatus != null) event.put("http_status", httpStatus)
        return event
    }

    private fun failHarness(run: RunState, code: Int, codeName: String, message: String) {
        val event = harnessErrorEvent(run, code, codeName, message)
        run.errorInfo = errorInfo(event)
        evidence?.emit(event)
        finalizeRun(run, "ERROR", "error", finishActivity = true)
    }

    private fun harnessErrorEvent(run: RunState, code: Int, codeName: String, message: String): JSONObject {
        return JSONObject()
            .put("event", "error")
            .put("error_code", code)
            .put("error_code_name", codeName)
            .put("error_category", "harness")
            .put("message", message)
            .put("cause_chain", JSONArray())
            .put("elapsed_ms", SystemClock.elapsedRealtime() - run.startedAtElapsed)
            .put("elapsed_since_prepare_ms", JSONObject.NULL)
            .put("position_ms", 0)
            .put("max_position_ms", run.maxPositionMs)
            .put("playback_state", run.playbackState)
            .put("state", stateName(run.playbackState))
            .put("playback_ended", false)
            .put("startup_ms", startupMs(run) ?: JSONObject.NULL)
            .put("dropped_frames", run.droppedFrames)
            .put("loops", run.loops)
            .put("load_error_count", run.loadErrorCount)
            .put("load_error_total", run.loadErrorTotal)
    }

    private fun errorInfo(errorEvent: JSONObject): JSONObject {
        val info = JSONObject()
            .put("error_code", errorEvent.opt("error_code") ?: JSONObject.NULL)
            .put("code", errorEvent.opt("error_code") ?: JSONObject.NULL)
            .put("error_code_name", errorEvent.optString("error_code_name"))
            .put("name", errorEvent.optString("error_code_name"))
            .put("error_category", errorEvent.optString("error_category"))
            .put("message", errorEvent.optString("message"))
            .put("cause_chain", errorEvent.optJSONArray("cause_chain") ?: JSONArray())
        val httpStatus = errorEvent.opt("http_status")
        if (httpStatus != null && httpStatus != JSONObject.NULL) {
            info.put("http_status", httpStatus)
        }
        return info
    }

    // ---------------------------------------------------------------------------------------------
    // Finalización: summary, cierre de ficheros y release del reproductor
    // ---------------------------------------------------------------------------------------------

    private fun finalizeRun(
        run: RunState,
        result: String,
        endReason: String,
        finishActivity: Boolean,
    ) {
        if (run.finalized) return
        run.finalized = true
        mainHandler.removeCallbacksAndMessages(null)
        val nowElapsed = SystemClock.elapsedRealtime()
        val nowEpoch = System.currentTimeMillis()
        val exo = player
        var mediaDurationMs: Long? = null
        var lastPositionMs = run.maxPositionMs
        if (exo != null) {
            try {
                lastPositionMs = safePosition(exo)
                if (lastPositionMs > run.maxPositionMs) run.maxPositionMs = lastPositionMs
                run.playbackState = exo.playbackState
                run.isBuffering = exo.playbackState == Player.STATE_BUFFERING
                run.isPlaying = exo.isPlaying
                run.playWhenReady = exo.playWhenReady
                mediaDurationMs = exo.duration.takeIf { it != C.TIME_UNSET && it >= 0L }
            } catch (_: Throwable) {
                // el reproductor ya podría estar liberándose
            }
            try {
                exo.removeListener(this)
            } catch (_: Throwable) {
            }
            try {
                exo.removeAnalyticsListener(analyticsListener)
            } catch (_: Throwable) {
            }
        }
        val finalSample = ProcessMetrics.sample(this)
        run.memorySamples.add(finalSample)
        val elapsedMs = nowElapsed - run.startedAtElapsed
        val startup = startupMs(run)
        val memorySummary = summarizeMemory(run.memorySamples)
        val tracks = try {
            exo?.currentTracks
        } catch (_: Throwable) {
            null
        }

        val summary = JSONObject()
            .put("ts", nowEpoch)
            .put("event", "summary")
            .put("result", result)
            .put("end_reason", endReason)
            .put("scenario", run.config.scenario)
            .put("url", run.url ?: JSONObject.NULL)
            .put("source_type", run.sourceType)
            .put("loop", run.config.loop)
            .put("requested_duration_ms", run.config.durationMs)
            .put("duration_ms", elapsedMs)
            .put("duration_real_ms", elapsedMs)
            .put("elapsed_ms", elapsedMs)
            .put("started_at_epoch_ms", run.startedAtEpoch)
            .put("ended_at_epoch_ms", nowEpoch)
            .put("loops", run.loops)
            .put("playback_ended", run.playbackEnded)
            .put("ended_naturally", result == "ENDED")
            .put("playback_state", run.playbackState)
            .put("state", stateName(run.playbackState))
            .put("is_playing", run.isPlaying)
            .put("is_buffering", run.isBuffering)
            .put("play_when_ready", run.playWhenReady)
            .put("position_ms", lastPositionMs)
            .put("max_position_ms", run.maxPositionMs)
            .put("media_duration_ms", mediaDurationMs ?: JSONObject.NULL)
            .put("startup_ms", startup ?: JSONObject.NULL)
            .put("time_to_first_frame_ms", run.timeToFirstFrameMs ?: JSONObject.NULL)
            .put("first_frame_ms", startup ?: JSONObject.NULL)
            .put("dropped_frames", run.droppedFrames)
            .put("load_error_count", run.loadErrorCount)
            .put("load_error_canceled_count", run.loadErrorCanceledCount)
            .put("load_error_total", run.loadErrorTotal)
            .put("retries", run.retryStarts)
            .put("max_retry_count", run.maxRetryCount)
            .put("cpu_seconds", ProcessMetrics.round3(finalSample.cpuSeconds))
            .put("heartbeat_ms", run.config.heartbeatMs)
            .put("memory", memorySummary)
            .put("selected_tracks", selectedTracksJson(tracks))
            .put("audio_lang_pref", run.config.audioLang ?: JSONObject.NULL)
            .put("text_lang_pref", run.config.textLang ?: JSONObject.NULL)
            .put("text_enabled", run.config.textEnabled)
            .put("subtitle_url", UrlPolicy.sanitize(run.config.subtitleUrl) ?: JSONObject.NULL)
            .put("app_version", BuildConfig.VERSION_NAME)
            .put("version_code", BuildConfig.VERSION_CODE)
            .put("media3_version", BuildConfig.MEDIA3_VERSION)

        putFlatMemory(summary, "pss", memorySummary.optJSONObject("pss_kb"))
        putFlatMemory(summary, "rss", memorySummary.optJSONObject("rss_kb"))
        putFlatMemory(summary, "java_heap_used", memorySummary.optJSONObject("java_heap_used_bytes"))
        run.errorInfo?.let { error ->
            summary.put("error", error)
            summary.put("error_code", error.opt("error_code") ?: JSONObject.NULL)
            summary.put("error_code_name", error.optString("error_code_name"))
            summary.put("error_category", error.optString("error_category"))
            summary.put("error_message", error.optString("message"))
            val httpStatus = error.opt("http_status")
            if (httpStatus != null && httpStatus != JSONObject.NULL) summary.put("http_status", httpStatus)
        }
        if (run.config.notes != null) summary.put("notes", run.config.notes)

        val logger = evidence
        logger?.emit(summary)
        logger?.writeSummaryFile(summary)

        // El summary ya está encolado; liberar el reproductor y vaciar la cola de evidencia.
        releasePlayer()
        evidence = null
        logger?.finish()
        activeRun = null

        if (finishActivity && !isFinishing && !isDestroyed) {
            finish()
        }
    }

    private fun putFlatMemory(summary: JSONObject, prefix: String, stats: JSONObject?) {
        if (stats == null) return
        summary.put("${prefix}_min", stats.optLong("min"))
        summary.put("${prefix}_max", stats.optLong("max"))
        summary.put("${prefix}_final", stats.optLong("final"))
        if (prefix == "pss" || prefix == "rss") {
            summary.put("${prefix}_min_kb", stats.optLong("min"))
            summary.put("${prefix}_max_kb", stats.optLong("max"))
            summary.put("${prefix}_final_kb", stats.optLong("final"))
        }
    }

    private fun releasePlayer() {
        val current = player
        player = null
        trackSelector = null
        try {
            current?.removeListener(this)
        } catch (_: Throwable) {
        }
        try {
            current?.removeAnalyticsListener(analyticsListener)
        } catch (_: Throwable) {
        }
        try {
            playerView.player = null
        } catch (_: Throwable) {
        }
        try {
            current?.release()
        } catch (_: Throwable) {
        }
    }

    // ---------------------------------------------------------------------------------------------
    // Preferencias de pista (audio_lang / text_lang / text_enabled)
    // ---------------------------------------------------------------------------------------------

    private fun applyTrackPreferences(run: RunState, tracks: Tracks) {
        val selector = trackSelector ?: return
        val config = run.config

        val audioChoice: Pair<Int, Int>? = if (config.audioLang != null) {
            findLanguageTrack(tracks, C.TRACK_TYPE_AUDIO, config.audioLang)
        } else {
            null
        }
        val audioKey = when {
            config.audioLang == null -> "default"
            audioChoice != null -> "pick:${audioChoice.first}:${audioChoice.second}"
            else -> "pref:${config.audioLang}"
        }

        val textChoice: Pair<Int, Int>? = if (config.textEnabled) {
            chooseTextTrack(tracks, config.textLang)
        } else {
            null
        }
        val textKey = when {
            !config.textEnabled -> "disabled"
            textChoice != null -> "pick:${textChoice.first}:${textChoice.second}"
            else -> "none"
        }

        if (audioKey == run.appliedAudioKey && textKey == run.appliedTextKey) return

        val builder = selector.buildUponParameters()
            .clearOverridesOfType(C.TRACK_TYPE_AUDIO)
            .clearOverridesOfType(C.TRACK_TYPE_TEXT)
            .setPreferredAudioLanguage(config.audioLang)

        if (config.textEnabled && textChoice != null) {
            builder
                .setTrackTypeDisabled(C.TRACK_TYPE_TEXT, false)
                .setPreferredTextLanguage(config.textLang)
                .setSelectUndeterminedTextLanguage(true)
        } else {
            // text_enabled=false, o text_enabled=true sin pista de subtítulos autoral aplicable
            // (p. ej. solo CEA-608): no forzar texto; las pistas siguen listadas en `tracks`.
            builder
                .setTrackTypeDisabled(C.TRACK_TYPE_TEXT, true)
                .setPreferredTextLanguage(null)
                .setSelectUndeterminedTextLanguage(false)
        }
        if (audioChoice != null) {
            val group = tracks.groups[audioChoice.first]
            builder.setOverrideForType(TrackSelectionOverride(group.mediaTrackGroup, audioChoice.second))
        }
        if (textChoice != null) {
            val group = tracks.groups[textChoice.first]
            builder.setOverrideForType(TrackSelectionOverride(group.mediaTrackGroup, textChoice.second))
        }
        // Actualizar las claves antes de setParameters por si el reproductor reentra en onTracksChanged.
        run.appliedAudioKey = audioKey
        run.appliedTextKey = textKey
        selector.setParameters(builder)
    }

    /** Busca una pista soportada del tipo dado cuyo idioma coincida con la preferencia. */
    private fun findLanguageTrack(tracks: Tracks, type: Int, language: String): Pair<Int, Int>? {
        for ((groupIndex, group) in tracks.groups.withIndex()) {
            if (group.type != type) continue
            for (trackIndex in 0 until group.length) {
                if (!group.isTrackSupported(trackIndex)) continue
                val format = group.getTrackFormat(trackIndex)
                if (languageMatches(format.language, language)) return groupIndex to trackIndex
            }
        }
        return null
    }

    /**
     * Elige pista de texto:
     *  - se prefieren subtítulos autorales (WebVTT, SubRip, TTML, mov_text/tx3g...) frente a
     *    pistas de captioning CEA-608/708 (que Media3 expone en HLS/TS aunque no haya
     *    subtítulos);
     *  - si se pidió `text_lang`, se prefiere la coincidencia de idioma;
     *  - si solo hay captioning y no se pidió idioma, no se selecciona nada.
     */
    private fun chooseTextTrack(tracks: Tracks, language: String?): Pair<Int, Int>? {
        val authored = ArrayList<Pair<Int, Int>>()
        val captions = ArrayList<Pair<Int, Int>>()
        for ((groupIndex, group) in tracks.groups.withIndex()) {
            if (group.type != C.TRACK_TYPE_TEXT) continue
            for (trackIndex in 0 until group.length) {
                if (!group.isTrackSupported(trackIndex)) continue
                val format = group.getTrackFormat(trackIndex)
                if (isCaptionFormat(format)) {
                    captions.add(groupIndex to trackIndex)
                } else {
                    authored.add(groupIndex to trackIndex)
                }
            }
        }
        if (language != null) {
            authored.firstOrNull { matchesLanguageAt(tracks, it, language) }?.let { return it }
            authored.firstOrNull()?.let { return it }
            captions.firstOrNull { matchesLanguageAt(tracks, it, language) }?.let { return it }
            return null
        }
        return authored.firstOrNull()
    }

    private fun matchesLanguageAt(tracks: Tracks, position: Pair<Int, Int>, language: String): Boolean {
        val format = tracks.groups[position.first].getTrackFormat(position.second)
        return languageMatches(format.language, language)
    }

    /** CEA-608/708 u otras pistas de captioning no autorales. */
    private fun isCaptionFormat(format: Format): Boolean {
        val mime = (format.sampleMimeType ?: "").lowercase(Locale.ROOT)
        val codecs = (format.codecs ?: "").lowercase(Locale.ROOT)
        return mime.contains("cea-608") || mime.contains("cea-708") ||
            mime.contains("cea608") || mime.contains("cea708") ||
            codecs.contains("cea608") || codecs.contains("cea708") || codecs.contains("clcp")
    }

    private fun languageMatches(trackLanguage: String?, preferred: String): Boolean {
        val candidate = trackLanguage?.trim()?.lowercase(Locale.ROOT) ?: return false
        val wanted = preferred.trim().lowercase(Locale.ROOT)
        if (candidate == wanted) return true
        // Atajos habituales de idioma: es/en -> spa/eng (los fixtures usan ISO 639-2).
        if (wanted == "es" && candidate == "spa") return true
        if (wanted == "en" && candidate == "eng") return true
        if (wanted == "spa" && candidate == "es") return true
        if (wanted == "eng" && candidate == "en") return true
        return false
    }

    // ---------------------------------------------------------------------------------------------
    // Serialización de pistas / formatos
    // ---------------------------------------------------------------------------------------------

    private fun emitTracks(run: RunState, tracks: Tracks) {
        val groups = JSONArray()
        for ((groupIndex, group) in tracks.groups.withIndex()) {
            val formats = JSONArray()
            for (trackIndex in 0 until group.length) {
                formats.put(
                    formatJson(
                        group.getTrackFormat(trackIndex),
                        trackIndex,
                        group.isTrackSelected(trackIndex),
                        group.isTrackSupported(trackIndex)
                    )
                )
            }
            groups.put(
                JSONObject()
                    .put("group", groupIndex)
                    .put("type", trackTypeName(group.type))
                    .put("adaptive_supported", group.isAdaptiveSupported)
                    .put("supported", group.isSupported)
                    .put("selected", group.isSelected)
                    .put("formats", formats)
            )
        }
        val event = JSONObject()
            .put("event", "tracks")
            .put("elapsed_ms", SystemClock.elapsedRealtime() - run.startedAtElapsed)
            .put("tracks", groups)
            .put("selected", selectedTracksJson(tracks))
            .put("audio_lang_pref", run.config.audioLang ?: JSONObject.NULL)
            .put("text_lang_pref", run.config.textLang ?: JSONObject.NULL)
            .put("text_enabled", run.config.textEnabled)
        evidence?.emit(event)
    }

    /**
     * Formato compacto; index/selected/supported pueden ser null (p. ej. en audio_input_format).
     * `supported` refleja si el reproductor tiene soporte para esa pista (útil para AC-3/MP2/HEVC
     * en un emulador sin decodificador).
     */
    private fun formatJson(
        format: Format,
        index: Int,
        selected: Boolean?,
        supported: Boolean? = null,
    ): JSONObject {
        val out = JSONObject()
        if (index >= 0) out.put("index", index)
        if (selected != null) out.put("selected", selected)
        if (supported != null) out.put("supported", supported)
        format.id?.let { out.put("id", Sanitizer.text(it, 90)) }
        val mime = format.sampleMimeType ?: format.containerMimeType
        if (!mime.isNullOrEmpty()) out.put("mime", mime)
        format.codecs?.let { out.put("codecs", Sanitizer.text(it, 80)) }
        format.language?.let { out.put("language", Sanitizer.text(it, 24)) }
        format.label?.let { Sanitizer.compactLabel(it, 60)?.let { label -> out.put("label", label) } }
        if (format.width > 0) out.put("width", format.width)
        if (format.height > 0) out.put("height", format.height)
        if (format.frameRate > 0f) out.put("frame_rate", ProcessMetrics.round3(format.frameRate.toDouble()))
        if (format.channelCount > 0) out.put("channels", format.channelCount)
        if (format.sampleRate > 0) out.put("sample_rate", format.sampleRate)
        if (format.bitrate > 0) out.put("bitrate", format.bitrate)
        if (format.selectionFlags != 0) out.put("selection_flags", format.selectionFlags)
        if (format.roleFlags != 0) out.put("role_flags", format.roleFlags)
        return out
    }

    private fun selectedTracksJson(tracks: Tracks?): JSONObject {
        return JSONObject()
            .put("video", selectedFormats(tracks, C.TRACK_TYPE_VIDEO))
            .put("audio", selectedFormats(tracks, C.TRACK_TYPE_AUDIO))
            .put("text", selectedFormats(tracks, C.TRACK_TYPE_TEXT))
    }

    private fun selectedFormats(tracks: Tracks?, type: Int): JSONArray {
        val result = JSONArray()
        if (tracks == null) return result
        for (group in tracks.groups) {
            if (group.type != type) continue
            for (trackIndex in 0 until group.length) {
                if (group.isTrackSelected(trackIndex)) {
                    result.put(formatJson(group.getTrackFormat(trackIndex), trackIndex, true, group.isTrackSupported(trackIndex)))
                }
            }
        }
        return result
    }

    private fun describeSelected(tracks: Tracks?, type: Int): String {
        if (tracks == null) return "?"
        val parts = ArrayList<String>()
        for (group in tracks.groups) {
            if (group.type != type) continue
            for (trackIndex in 0 until group.length) {
                if (!group.isTrackSelected(trackIndex)) continue
                val format = group.getTrackFormat(trackIndex)
                val label = format.language
                    ?: Sanitizer.compactLabel(format.label, 24)
                    ?: format.codecs
                    ?: format.sampleMimeType
                    ?: "?"
                if (!parts.contains(label)) parts.add(label)
            }
        }
        return if (parts.isEmpty()) "none" else parts.joinToString("+")
    }

    // ---------------------------------------------------------------------------------------------
    // Overlay
    // ---------------------------------------------------------------------------------------------

    private fun updateOverlay(run: RunState, positionMs: Long, nowElapsed: Long) {
        val exo = player
        val durationMs = try {
            exo?.duration?.takeIf { it != C.TIME_UNSET && it > 0L }
        } catch (_: Throwable) {
            null
        }
        val audio = describeSelected(exo?.currentTracks, C.TRACK_TYPE_AUDIO)
        val text = if (!run.config.textEnabled) {
            "disabled"
        } else {
            describeSelected(exo?.currentTracks, C.TRACK_TYPE_TEXT)
        }
        val stateText = buildString {
            append(stateName(run.playbackState))
            if (run.isPlaying) append(" (playing)") else if (run.isBuffering) append(" (buffering)")
        }
        val textValue = buildString {
            append("TiviRust Playback Spike\n")
            append(run.config.scenario).append("  ·  run_id ").append(run.config.runId).append('\n')
            append("state ").append(stateText)
            append("  ·  pos ").append(fmtTime(positionMs))
            append(" / ").append(if (durationMs != null) fmtTime(durationMs) else "--:--")
            append("  ·  loops ").append(run.loops).append('\n')
            append("elapsed ").append(fmtTime(nowElapsed - run.startedAtElapsed))
            append(" / ").append(fmtTime(run.config.durationMs))
            append("  ·  dropped ").append(run.droppedFrames)
            append("  ·  load_errors ").append(run.loadErrorCount).append('\n')
            append("audio ").append(audio).append("  ·  text ").append(text).append('\n')
            append(run.url ?: "(sin URL)")
            val error = run.errorInfo
            if (error != null) {
                append("\nERROR ").append(error.optString("error_code_name"))
                append(" ").append(error.opt("error_code"))
                val message = error.optString("message")
                if (message.isNotEmpty()) append(" · ").append(Sanitizer.compactLabel(message, 120))
            }
        }
        if (overlayView.text.toString() != textValue) {
            overlayView.text = textValue
        }
    }

    private fun fmtTime(ms: Long): String {
        val totalSeconds = ms.coerceAtLeast(0L) / 1000.0
        val minutes = (totalSeconds / 60.0).toInt()
        val seconds = totalSeconds - minutes * 60.0
        return String.format(Locale.US, "%d:%04.1f", minutes, seconds)
    }

    // ---------------------------------------------------------------------------------------------
    // Utilidades de evidencia
    // ---------------------------------------------------------------------------------------------

    private fun safePosition(exo: ExoPlayer?): Long {
        if (exo == null) return 0L
        return try {
            exo.currentPosition.coerceAtLeast(0L)
        } catch (_: Throwable) {
            0L
        }
    }

    private fun startupMs(run: RunState): Long? {
        return if (run.firstFrameElapsed >= 0L) {
            (run.firstFrameElapsed - run.startedAtElapsed).coerceAtLeast(0L)
        } else {
            null
        }
    }

    private fun memoryObject(sample: MemorySample): JSONObject {
        return JSONObject()
            .put("pss_kb", sample.pssKb)
            .put("rss_kb", sample.rssKb)
            .put("java_heap_used_bytes", sample.javaHeapUsedBytes)
            .put("java_heap_max_bytes", sample.javaHeapMaxBytes)
            .put("native_heap_allocated_bytes", sample.nativeHeapAllocatedBytes)
    }

    private fun summarizeMemory(samples: List<MemorySample>): JSONObject {
        val summary = JSONObject()
        summary.put("samples", samples.size)
        if (samples.isEmpty()) return summary
        summary.put("pss_kb", stats(samples.map { it.pssKb }))
        summary.put("rss_kb", stats(samples.map { it.rssKb }))
        summary.put("java_heap_used_bytes", stats(samples.map { it.javaHeapUsedBytes }))
        summary.put("java_heap_max_bytes", stats(samples.map { it.javaHeapMaxBytes }))
        summary.put("native_heap_allocated_bytes", stats(samples.map { it.nativeHeapAllocatedBytes }))
        return summary
    }

    private fun stats(values: List<Long>): JSONObject {
        return JSONObject()
            .put("min", values.minOrNull() ?: 0L)
            .put("max", values.maxOrNull() ?: 0L)
            .put("final", values.lastOrNull() ?: 0L)
    }

    private fun causeChain(error: Throwable): List<Throwable> {
        val chain = ArrayList<Throwable>(8)
        var current: Throwable? = error
        var guard = 0
        while (current != null && guard < 12) {
            chain.add(current)
            val next = current.cause
            if (next === current) break
            current = next
            guard += 1
        }
        return chain
    }

    private fun classifyPlayerError(error: PlaybackException, chain: List<Throwable>): String {
        if (chain.any { it is UnknownHostException }) return "dns"
        if (chain.any { it is SocketTimeoutException }) return "timeout"
        if (chain.any { it is HttpDataSource.InvalidResponseCodeException }) return "http_status"
        if (chain.any { it is ParserException }) return "parser"
        if (chain.any {
                it.javaClass.name.contains("Decoder", ignoreCase = true) ||
                    it.javaClass.name.contains("MediaCodec", ignoreCase = true)
            }
        ) return "decoder"
        val name = error.errorCodeName
        return when {
            name.startsWith("ERROR_CODE_IO_") -> "io"
            name.startsWith("ERROR_CODE_DECODING") || name.startsWith("ERROR_CODE_DECODER") -> "decoder"
            name.startsWith("ERROR_CODE_PARSING") -> "parser"
            name.startsWith("ERROR_CODE_UNSPECIFIED") -> "unknown"
            else -> "other"
        }
    }

    private fun classifyLoadError(error: IOException, chain: List<Throwable>): String {
        if (chain.any { it is UnknownHostException }) return "dns"
        if (chain.any { it is SocketTimeoutException }) return "timeout"
        if (chain.any { it is HttpDataSource.InvalidResponseCodeException }) return "http_status"
        if (chain.any { it is ParserException }) return "parser"
        return "io"
    }

    private fun stateName(state: Int): String = when (state) {
        Player.STATE_IDLE -> "IDLE"
        Player.STATE_BUFFERING -> "BUFFERING"
        Player.STATE_READY -> "READY"
        Player.STATE_ENDED -> "ENDED"
        else -> "UNKNOWN_$state"
    }

    private fun trackTypeName(type: Int): String = when (type) {
        C.TRACK_TYPE_NONE -> "none"
        C.TRACK_TYPE_UNKNOWN -> "unknown"
        C.TRACK_TYPE_DEFAULT -> "default"
        C.TRACK_TYPE_AUDIO -> "audio"
        C.TRACK_TYPE_VIDEO -> "video"
        C.TRACK_TYPE_TEXT -> "text"
        C.TRACK_TYPE_IMAGE -> "image"
        C.TRACK_TYPE_METADATA -> "metadata"
        C.TRACK_TYPE_CAMERA_MOTION -> "camera_motion"
        else -> "other_$type"
    }

    private fun dataTypeName(dataType: Int): String = when (dataType) {
        C.DATA_TYPE_UNKNOWN -> "unknown"
        C.DATA_TYPE_MEDIA -> "media"
        C.DATA_TYPE_MEDIA_INITIALIZATION -> "media_initialization"
        C.DATA_TYPE_DRM -> "drm"
        C.DATA_TYPE_MANIFEST -> "manifest"
        C.DATA_TYPE_TIME_SYNCHRONIZATION -> "time_synchronization"
        C.DATA_TYPE_AD -> "ad"
        C.DATA_TYPE_MEDIA_PROGRESSIVE_LIVE -> "media_progressive_live"
        else -> "custom_$dataType"
    }

    private fun deviceSnapshot(activity: Activity): JSONObject {
        val resources = activity.resources
        val metrics = resources.displayMetrics
        var width = metrics.widthPixels
        var height = metrics.heightPixels
        var refreshHz = 0.0
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                val bounds = activity.windowManager.currentWindowMetrics.bounds
                width = bounds.width()
                height = bounds.height()
            }
        } catch (_: Throwable) {
        }
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                refreshHz = activity.display?.refreshRate?.toDouble() ?: 0.0
            } else {
                @Suppress("DEPRECATION")
                refreshHz = activity.windowManager.defaultDisplay.refreshRate.toDouble()
            }
        } catch (_: Throwable) {
        }
        val abis = JSONArray()
        for (abi in Build.SUPPORTED_ABIS) abis.put(abi)
        val isEmulator = Build.FINGERPRINT.startsWith("generic") ||
            Build.FINGERPRINT.contains("emulator", ignoreCase = true) ||
            Build.HARDWARE.contains("goldfish") ||
            Build.HARDWARE.contains("ranchu") ||
            Build.PRODUCT.contains("sdk")
        return JSONObject()
            .put("model", Build.MODEL)
            .put("manufacturer", Build.MANUFACTURER)
            .put("device", Build.DEVICE)
            .put("android_release", Build.VERSION.RELEASE)
            .put("sdk", Build.VERSION.SDK_INT)
            .put("abis", abis)
            .put("emulator", isEmulator)
            .put(
                "display",
                JSONObject()
                    .put("width_px", width)
                    .put("height_px", height)
                    .put("density_dpi", metrics.densityDpi)
                    .put("density", metrics.density.toDouble())
                    .put("refresh_rate_hz", if (refreshHz > 0.0) ProcessMetrics.round3(refreshHz) else JSONObject.NULL)
            )
    }

    companion object {
        private const val TICK_MS = 500L
        private const val FIRST_HEARTBEAT_DELAY_MS = 1_000L
        private const val DROPPED_EMIT_MIN_INTERVAL_MS = 250L
    }
}
