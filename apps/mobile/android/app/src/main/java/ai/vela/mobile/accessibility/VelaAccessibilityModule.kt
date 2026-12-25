package ai.vela.mobile.accessibility

import android.accessibilityservice.AccessibilityService
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.provider.Settings
import com.facebook.react.bridge.Arguments
import com.facebook.react.bridge.Promise
import com.facebook.react.bridge.ReactApplicationContext
import com.facebook.react.bridge.ReactContextBaseJavaModule
import com.facebook.react.bridge.ReactMethod

class VelaAccessibilityModule(private val reactContext: ReactApplicationContext) :
    ReactContextBaseJavaModule(reactContext) {

    override fun getName(): String = "VelaAccessibility"

    private fun resultMap(success: Boolean, message: String, errorCode: String? = null) =
        Arguments.createMap().apply {
            putString("actionId", "")
            putBoolean("success", success)
            putBoolean("verified", success)
            putString("platform", "android")
            putString("message", message)
            if (errorCode != null) putString("errorCode", errorCode)
        }

    @ReactMethod
    fun isServiceEnabled(promise: Promise) {
        promise.resolve(VelaAccessibilityService.instance != null)
    }

    @ReactMethod
    fun openAccessibilitySettings(promise: Promise) {
        val intent = Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS).apply {
            flags = Intent.FLAG_ACTIVITY_NEW_TASK
        }
        reactContext.startActivity(intent)
        promise.resolve(null)
    }

    @ReactMethod
    fun canDrawOverlays(promise: Promise) {
        promise.resolve(Build.VERSION.SDK_INT < Build.VERSION_CODES.M || Settings.canDrawOverlays(reactContext))
    }

    @ReactMethod
    fun openOverlaySettings(promise: Promise) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            val intent = Intent(
                Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                Uri.parse("package:${reactContext.packageName}")
            ).apply {
                flags = Intent.FLAG_ACTIVITY_NEW_TASK
            }
            reactContext.startActivity(intent)
        }
        promise.resolve(null)
    }

    @ReactMethod
    fun startTaskControl(sessionId: String, token: String, apiBaseUrl: String, promise: Promise) {
        val service = VelaAccessibilityService.instance
        if (service == null) {
            promise.reject("ACCESSIBILITY_DISABLED", "Enable Vela Accessibility in Android settings first.")
            return
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M && !Settings.canDrawOverlays(reactContext)) {
            promise.reject("OVERLAY_PERMISSION", "Allow Vela to display over other apps first.")
            return
        }
        service.startTaskControl(sessionId, token, apiBaseUrl)
        promise.resolve(null)
    }

    @ReactMethod
    fun stopTaskControl(promise: Promise) {
        VelaAccessibilityService.instance?.stopTaskControl()
        promise.resolve(null)
    }

    @ReactMethod
    fun getUiTree(promise: Promise) {
        val svc = VelaAccessibilityService.instance
        if (svc == null) {
            promise.resolve(Arguments.createArray())
            return
        }
        promise.resolve(svc.getUiTree())
    }

    @ReactMethod
    fun tap(target: String?, x: Double?, y: Double?, promise: Promise) {
        val svc = VelaAccessibilityService.instance ?: run {
            promise.resolve(resultMap(false, "Accessibility service is not enabled.", "SERVICE_DISABLED"))
            return
        }
        val ok = svc.performTap(target, x?.toFloat(), y?.toFloat())
        promise.resolve(resultMap(ok, if (ok) "Tap executed." else "Could not find target element."))
    }

    @ReactMethod
    fun longPress(target: String?, x: Double?, y: Double?, promise: Promise) {
        val svc = VelaAccessibilityService.instance ?: run {
            promise.resolve(resultMap(false, "Accessibility service is not enabled.", "SERVICE_DISABLED"))
            return
        }
        val ok = svc.performLongPress(target, x?.toFloat(), y?.toFloat())
        promise.resolve(resultMap(ok, if (ok) "Long press executed." else "Long press failed."))
    }

    @ReactMethod
    fun scroll(direction: String, promise: Promise) {
        val svc = VelaAccessibilityService.instance ?: run {
            promise.resolve(resultMap(false, "Accessibility service is not enabled.", "SERVICE_DISABLED"))
            return
        }
        val ok = svc.performScroll(direction)
        promise.resolve(resultMap(ok, if (ok) "Scrolled $direction." else "Scroll failed."))
    }

    @ReactMethod
    fun typeText(target: String?, text: String, promise: Promise) {
        val svc = VelaAccessibilityService.instance ?: run {
            promise.resolve(resultMap(false, "Accessibility service is not enabled.", "SERVICE_DISABLED"))
            return
        }
        val ok = svc.performTypeText(target, text)
        promise.resolve(resultMap(ok, if (ok) "Text entered." else "Could not enter text in target field."))
    }

    @ReactMethod
    fun navigateGlobal(action: String, promise: Promise) {
        val svc = VelaAccessibilityService.instance ?: run {
            promise.resolve(resultMap(false, "Accessibility service is not enabled.", "SERVICE_DISABLED"))
            return
        }
        val code = when (action.lowercase()) {
            "home" -> AccessibilityService.GLOBAL_ACTION_HOME
            "recents" -> AccessibilityService.GLOBAL_ACTION_RECENTS
            else -> AccessibilityService.GLOBAL_ACTION_BACK
        }
        val ok = svc.performGlobalAction(code)
        promise.resolve(resultMap(ok, if (ok) "Executed $action." else "Global action failed."))
    }
}
