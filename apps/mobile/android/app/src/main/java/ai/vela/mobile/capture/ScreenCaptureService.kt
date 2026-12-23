package ai.vela.mobile.capture

import ai.vela.mobile.MainActivity
import ai.vela.mobile.R
import ai.vela.mobile.accessibility.VelaAccessibilityService
import android.app.Activity
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.graphics.Bitmap
import android.graphics.PixelFormat
import android.hardware.display.DisplayManager
import android.hardware.display.VirtualDisplay
import android.media.ImageReader
import android.media.projection.MediaProjection
import android.media.projection.MediaProjectionManager
import android.os.Build
import android.os.Handler
import android.os.HandlerThread
import android.os.IBinder
import androidx.core.app.NotificationCompat
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.MultipartBody
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicInteger

/**
 * Foreground service hosting Android MediaProjection screen capture.
 * Displays a persistent notification with a one-tap Stop action.
 */
class ScreenCaptureService : Service() {
    companion object {
        const val ACTION_START = "ai.vela.mobile.action.START_CAPTURE"
        const val ACTION_STOP = "ai.vela.mobile.action.STOP_CAPTURE"
        const val EXTRA_RESULT_CODE = "result_code"
        const val EXTRA_DATA_INTENT = "data_intent"
        const val EXTRA_UPLOAD_URL = "upload_url"
        const val EXTRA_ACCESS_TOKEN = "access_token"
        const val EXTRA_MAX_FPS = "max_fps"
        const val EXTRA_MAX_DIMENSION = "max_dimension"
        const val EXTRA_JPEG_QUALITY = "jpeg_quality"
        private const val CHANNEL_ID = "vela_screen_capture"
        private const val NOTIFICATION_ID = 4101

        val isRunning = AtomicBoolean(false)
        val framesCaptured = AtomicInteger(0)
    }

    private var mediaProjection: MediaProjection? = null
    private var virtualDisplay: VirtualDisplay? = null
    private var imageReader: ImageReader? = null
    private var workerThread: HandlerThread? = null
    private var workerHandler: Handler? = null
    private var processor: FrameProcessor = FrameProcessor()
    private var uploadUrl: String = ""
    private var accessToken: String = ""
    private var minIntervalMs: Long = 500L
    private var lastFrameAtMs: Long = 0L

    private val httpClient = OkHttpClient.Builder()
        .connectTimeout(10, TimeUnit.SECONDS)
        .writeTimeout(15, TimeUnit.SECONDS)
        .readTimeout(15, TimeUnit.SECONDS)
        .build()

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            ACTION_STOP -> {
                stopCaptureInternal()
                stopSelf()
                return START_NOT_STICKY
            }
            ACTION_START -> {
                val resultCode = intent.getIntExtra(EXTRA_RESULT_CODE, Activity.RESULT_CANCELED)
                val dataIntent = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                    intent.getParcelableExtra(EXTRA_DATA_INTENT, Intent::class.java)
                } else {
                    @Suppress("DEPRECATION")
                    intent.getParcelableExtra(EXTRA_DATA_INTENT)
                }
                uploadUrl = intent.getStringExtra(EXTRA_UPLOAD_URL).orEmpty()
                accessToken = intent.getStringExtra(EXTRA_ACCESS_TOKEN).orEmpty()
                val maxFps = intent.getDoubleExtra(EXTRA_MAX_FPS, 2.0).coerceIn(0.25, 4.0)
                val maxDim = intent.getIntExtra(EXTRA_MAX_DIMENSION, 1280)
                val quality = intent.getIntExtra(EXTRA_JPEG_QUALITY, 75)

                minIntervalMs = (1000.0 / maxFps).toLong()
                processor = FrameProcessor(maxDimension = maxDim, jpegQuality = quality)

                startForegroundWithNotification()
                if (resultCode == Activity.RESULT_OK && dataIntent != null) {
                    beginProjection(resultCode, dataIntent)
                } else {
                    stopSelf()
                }
            }
        }
        return START_NOT_STICKY
    }

    private fun startForegroundWithNotification() {
        val nm = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        val channel = NotificationChannel(
            CHANNEL_ID,
            getString(R.string.capture_notification_channel),
            NotificationManager.IMPORTANCE_LOW,
        )
        nm.createNotificationChannel(channel)

        val stopIntent = Intent(this, ScreenCaptureService::class.java).apply {
            action = ACTION_STOP
        }
        val stopPending = PendingIntent.getService(
            this,
            0,
            stopIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )

        val openIntent = Intent(this, MainActivity::class.java)
        val openPending = PendingIntent.getActivity(
            this,
            1,
            openIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )

        val notification: Notification = NotificationCompat.Builder(this, CHANNEL_ID)
            .setSmallIcon(android.R.drawable.ic_menu_view)
            .setContentTitle(getString(R.string.capture_notification_title))
            .setContentText(getString(R.string.capture_notification_text))
            .setOngoing(true)
            .setContentIntent(openPending)
            .addAction(android.R.drawable.ic_menu_close_clear_cancel, "Stop", stopPending)
            .build()

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            startForeground(
                NOTIFICATION_ID,
                notification,
                ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION,
            )
        } else {
            startForeground(NOTIFICATION_ID, notification)
        }
    }

    private fun beginProjection(resultCode: Int, dataIntent: Intent) {
        val manager = getSystemService(Context.MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
        val projection = manager.getMediaProjection(resultCode, dataIntent) ?: run {
            stopSelf()
            return
        }
        mediaProjection = projection
        projection.registerCallback(object : MediaProjection.Callback() {
            override fun onStop() {
                stopCaptureInternal()
                stopSelf()
            }
        }, null)

        val metrics = resources.displayMetrics
        val width = metrics.widthPixels
        val height = metrics.heightPixels
        val dpi = metrics.densityDpi

        workerThread = HandlerThread("VelaFrameWorker").apply { start() }
        workerHandler = Handler(workerThread!!.looper)

        imageReader = ImageReader.newInstance(width, height, PixelFormat.RGBA_8888, 2).also { reader ->
            reader.setOnImageAvailableListener({ ir ->
                val image = ir.acquireLatestImage() ?: return@setOnImageAvailableListener
                try {
                    val now = System.currentTimeMillis()
                    if (now - lastFrameAtMs < minIntervalMs) return@setOnImageAvailableListener
                    lastFrameAtMs = now

                    // Skip uploading frame when password/sensitive field is focused
                    if (VelaAccessibilityService.isSensitiveInputFocused()) {
                        return@setOnImageAvailableListener
                    }

                    val plane = image.planes[0]
                    val rowPadding = plane.rowStride - plane.pixelStride * width
                    val bmp = Bitmap.createBitmap(
                        width + rowPadding / plane.pixelStride,
                        height,
                        Bitmap.Config.ARGB_8888,
                    )
                    bmp.copyPixelsFromBuffer(plane.buffer)
                    val cropped = if (rowPadding > 0) Bitmap.createBitmap(bmp, 0, 0, width, height) else bmp
                    val result = processor.process(cropped)
                    if (cropped !== bmp) cropped.recycle()
                    bmp.recycle()

                    if (result != null && uploadUrl.isNotBlank()) {
                        val seq = framesCaptured.incrementAndGet()
                        uploadFrame(seq, result.jpegBytes)
                    }
                } finally {
                    image.close()
                }
            }, workerHandler)
        }

        virtualDisplay = projection.createVirtualDisplay(
            "VelaScreenCapture",
            width,
            height,
            dpi,
            DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR,
            imageReader!!.surface,
            null,
            workerHandler,
        )
        isRunning.set(true)
    }

    private fun uploadFrame(sequence: Int, jpegBytes: ByteArray) {
        val body = MultipartBody.Builder()
            .setType(MultipartBody.FORM)
            .addFormDataPart("sequence", sequence.toString())
            .addFormDataPart(
                "frame",
                "frame_$sequence.jpg",
                jpegBytes.toRequestBody("image/jpeg".toMediaType()),
            )
            .build()

        val reqBuilder = Request.Builder().url(uploadUrl).post(body)
        if (accessToken.isNotBlank()) {
            reqBuilder.header("Authorization", "Bearer $accessToken")
        }
        try {
            httpClient.newCall(reqBuilder.build()).execute().close()
        } catch (_: Exception) {
            // Transient network failures are tolerated; next frame retries naturally.
        }
    }

    private fun stopCaptureInternal() {
        isRunning.set(false)
        processor.reset()
        virtualDisplay?.release()
        virtualDisplay = null
        imageReader?.close()
        imageReader = null
        mediaProjection?.stop()
        mediaProjection = null
        workerThread?.quitSafely()
        workerThread = null
        workerHandler = null
        stopForeground(STOP_FOREGROUND_REMOVE)
    }

    override fun onDestroy() {
        stopCaptureInternal()
        super.onDestroy()
    }
}
