package ai.vela.mobile.accessibility

import android.graphics.Rect
import android.view.accessibility.AccessibilityNodeInfo
import com.facebook.react.bridge.Arguments
import com.facebook.react.bridge.WritableArray
import com.facebook.react.bridge.WritableMap

/**
 * Converts AccessibilityNodeInfo trees into sanitized snapshots for agent inspection.
 * Password fields always have their text redacted.
 */
object NodeTreeInspector {
    private const val MAX_DEPTH = 10
    private const val MAX_NODES = 120

    fun snapshot(root: AccessibilityNodeInfo?): WritableArray {
        val list = Arguments.createArray()
        if (root == null) return list
        var count = 0

        fun visit(node: AccessibilityNodeInfo?, depth: Int) {
            if (node == null || depth > MAX_DEPTH || count >= MAX_NODES) return
            val isPassword = node.isPassword
            val text = if (isPassword) "[REDACTED_PASSWORD]" else node.text?.toString()
            val desc = node.contentDescription?.toString()

            if (!text.isNullOrBlank() || !desc.isNullOrBlank() || node.isClickable || node.isEditable || node.isScrollable) {
                val bounds = Rect()
                node.getBoundsInScreen(bounds)
                val map: WritableMap = Arguments.createMap().apply {
                    putString("id", "node_$count")
                    putString("className", node.className?.toString() ?: "")
                    putString("text", text ?: "")
                    putString("contentDescription", desc ?: "")
                    putString("resourceId", node.viewIdResourceName ?: "")
                    putBoolean("clickable", node.isClickable)
                    putBoolean("editable", node.isEditable)
                    putBoolean("scrollable", node.isScrollable)
                    putBoolean("sensitive", isPassword)
                    putMap("bounds", Arguments.createMap().apply {
                        putInt("left", bounds.left)
                        putInt("top", bounds.top)
                        putInt("right", bounds.right)
                        putInt("bottom", bounds.bottom)
                    })
                }
                list.pushMap(map)
                count += 1
            }

            for (i in 0 until node.childCount) {
                visit(node.getChild(i), depth + 1)
            }
        }

        visit(root, 0)
        return list
    }

    fun findNodeByQuery(root: AccessibilityNodeInfo?, query: String): AccessibilityNodeInfo? {
        if (root == null || query.isBlank()) return null
        val lower = query.lowercase()
        val stack = ArrayDeque<AccessibilityNodeInfo>()
        stack.add(root)
        while (stack.isNotEmpty()) {
            val node = stack.removeFirst()
            val text = node.text?.toString()?.lowercase().orEmpty()
            val desc = node.contentDescription?.toString()?.lowercase().orEmpty()
            val id = node.viewIdResourceName?.lowercase().orEmpty()
            if (text.contains(lower) || desc.contains(lower) || id.contains(lower)) {
                return node
            }
            for (i in 0 until node.childCount) {
                node.getChild(i)?.let(stack::addLast)
            }
        }
        return null
    }
}
