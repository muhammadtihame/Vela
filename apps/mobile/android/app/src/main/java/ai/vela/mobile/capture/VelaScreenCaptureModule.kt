package ai.vela.mobile.capture

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.media.projection.MediaProjectionManager
import com.facebook.react.bridge.ActivityEventListener
import com.facebook.react.bridge.Arguments
import com.facebook.react.bridge.Promise
import com.facebook.react.bridge.ReactApplicationContext
import com.facebook.react.bridge.ReactContextBaseJavaModule
import com.facebook.react.bridge.ReactMethod
import com.facebook.react.bridge.ReadableMap

class VelaScreenCaptureModule(private val reactContext: ReactApplicationContext) :
    ReactContextBaseJavaModule(reactContext), ActivityEventListener {

    companion object {
        private const val REQUEST_CODE_CAPTURE = 9102
    }

    private var pendingPromise: Promise? = null
    private var projectionResultCode: Int = Activity.RESULT_CANCELED
    private var projectionData: Intent? = null

    init {
        reactContext.addActivityEventListener(this)
    }

    override fun getName(): String = "VelaScreenCapture"

    @ReactMethod
    fun requestPermission(promise: Promise) {
        val activity = currentActivity ?: run {
            promise.reject("NO_ACTIVITY", "Current activity is null")
            return
        }
        val manager = activity.getSystemService(Context.MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
        pendingPromise = promise
        activity.startActivityForResult(manager.createScreenCaptureIntent(), REQUEST_CODE_CAPTURE)
    }

    @ReactMethod
    fun startCapture(config: ReadableMap, promise: Promise) {
        val data = projectionData
        if (projectionResultCode != Activity.RESULT_OK || data == null) {
            promise.reject("PERMISSION_REQUIRED", "Call requestPermission() and obtain user approval first.")
            return
        }
        val intent = Intent(reactContext, ScreenCaptureService::class.java).apply {
            action = ScreenCaptureService.ACTION_START
            putExtra(ScreenCaptureService.EXTRA_RESULT_CODE, projectionResultCode)
            putExtra(ScreenCaptureService.EXTRA_DATA_INTENT, data)
            putExtra(ScreenCaptureService.EXTRA_UPLOAD_URL, config.getString("uploadUrl") ?: "")
            putExtra(ScreenCaptureService.EXTRA_ACCESS_TOKEN, config.getString("accessToken") ?: "")
            putExtra(ScreenCaptureService.EXTRA_MAX_FPS, if (config.hasKey("maxFps")) config.getDouble("maxFps") else 2.0)
            putExtra(ScreenCaptureService.EXTRA_MAX_DIMENSION, if (config.hasKey("maxDimension")) config.getInt("maxDimension") else 1280)
            putExtra(ScreenCaptureService.EXTRA_JPEG_QUALITY, if (config.hasKey("jpegQuality")) config.getInt("jpegQuality") else 75)
        }
        reactContext.startForegroundService(intent)
        promise.resolve(true)
    }

    @ReactMethod
    fun stopCapture(promise: Promise) {
        val intent = Intent(reactContext, ScreenCaptureService::class.java).apply {
            action = ScreenCaptureService.ACTION_STOP
        }
        reactContext.startService(intent)
        projectionData = null
        projectionResultCode = Activity.RESULT_CANCELED
        promise.resolve(true)
    }

    @ReactMethod
    fun getStatus(promise: Promise) {
        val map = Arguments.createMap().apply {
            putBoolean("active", ScreenCaptureService.isRunning.get())
            putBoolean("permissionGranted", projectionResultCode == Activity.RESULT_OK)
            putString("source", "android_media_projection")
            putInt("framesCaptured", ScreenCaptureService.framesCaptured.get())
        }
        promise.resolve(map)
    }

    override fun onActivityResult(activity: Activity?, requestCode: Int, resultCode: Int, data: Intent?) {
        if (requestCode != REQUEST_CODE_CAPTURE) return
        val promise = pendingPromise ?: return
        pendingPromise = null
        if (resultCode == Activity.RESULT_OK && data != null) {
            projectionResultCode = resultCode
            projectionData = data
            promise.resolve(true)
        } else {
            projectionResultCode = Activity.RESULT_CANCELED
            projectionData = null
            promise.resolve(false)
        }
    }

    override fun onNewIntent(intent: Intent?) = Unit
}
