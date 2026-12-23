package ai.vela.mobile.accessibility

import android.accessibilityservice.AccessibilityService
import android.accessibilityservice.GestureDescription
import android.graphics.Path
import android.os.Bundle
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo
import java.util.concurrent.atomic.AtomicBoolean

/**
 * User-enabled AccessibilityService enabling semantic UI inspection and permitted actions.
 * Sensitive password inputs are always flagged and never exposed to the model.
 */
class VelaAccessibilityService : AccessibilityService() {
    companion object {
        @Volatile
        var instance: VelaAccessibilityService? = null
            private set

        private val sensitiveFocused = AtomicBoolean(false)

        fun isSensitiveInputFocused(): Boolean = sensitiveFocused.get()
    }

    override fun onServiceConnected() {
        super.onServiceConnected()
        instance = this
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        val source = event?.source
        if (source != null) {
            sensitiveFocused.set(source.isPassword)
        }
    }

    override fun onInterrupt() = Unit

    override fun onDestroy() {
        instance = null
        sensitiveFocused.set(false)
        super.onDestroy()
    }

    fun performTap(target: String?, x: Float?, y: Float?): Boolean {
        if (!target.isNullOrBlank()) {
            val node = NodeTreeInspector.findNodeByQuery(rootInActiveWindow, target)
            if (node != null && node.performAction(AccessibilityNodeInfo.ACTION_CLICK)) {
                return true
            }
        }
        if (x != null && y != null) {
            val path = Path().apply { moveTo(x, y) }
            val stroke = GestureDescription.StrokeDescription(path, 0, 80)
            return dispatchGesture(GestureDescription.Builder().addStroke(stroke).build(), null, null)
        }
        return false
    }

    fun performLongPress(target: String?, x: Float?, y: Float?): Boolean {
        if (!target.isNullOrBlank()) {
            val node = NodeTreeInspector.findNodeByQuery(rootInActiveWindow, target)
            if (node != null && node.performAction(AccessibilityNodeInfo.ACTION_LONG_CLICK)) {
                return true
            }
        }
        if (x != null && y != null) {
            val path = Path().apply { moveTo(x, y) }
            val stroke = GestureDescription.StrokeDescription(path, 0, 650)
            return dispatchGesture(GestureDescription.Builder().addStroke(stroke).build(), null, null)
        }
        return false
    }

    fun performScroll(direction: String): Boolean {
        val dm = resources.displayMetrics
        val cx = dm.widthPixels / 2f
        val cy = dm.heightPixels / 2f
        val deltaY = dm.heightPixels * 0.28f
        val deltaX = dm.widthPixels * 0.30f

        val path = Path()
        when (direction.lowercase()) {
            "up" -> { path.moveTo(cx, cy - deltaY); path.lineTo(cx, cy + deltaY) }
            "left" -> { path.moveTo(cx - deltaX, cy); path.lineTo(cx + deltaX, cy) }
            "right" -> { path.moveTo(cx + deltaX, cy); path.lineTo(cx - deltaX, cy) }
            else -> { path.moveTo(cx, cy + deltaY); path.lineTo(cx, cy - deltaY) }
        }
        val stroke = GestureDescription.StrokeDescription(path, 0, 260)
        return dispatchGesture(GestureDescription.Builder().addStroke(stroke).build(), null, null)
    }

    fun performTypeText(target: String?, text: String): Boolean {
        val root = rootInActiveWindow ?: return false
        val node = if (!target.isNullOrBlank()) {
            NodeTreeInspector.findNodeByQuery(root, target)
        } else {
            root.findFocus(AccessibilityNodeInfo.FOCUS_INPUT)
        } ?: return false

        if (node.isPassword) return false
        val args = Bundle().apply {
            putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, text)
        }
        return node.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, args)
    }
}
