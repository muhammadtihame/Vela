package ai.vela.mobile.accessibility

import android.graphics.Rect
import android.view.accessibility.AccessibilityNodeInfo
import com.facebook.react.bridge.Arguments
import com.facebook.react.bridge.WritableArray
import com.facebook.react.bridge.WritableMap
import org.json.JSONArray
import org.json.JSONObject

/**
 * Converts AccessibilityNodeInfo trees into sanitized snapshots for agent inspection.
 * Password and editable-field contents are never exposed.
 */
object NodeTreeInspector {
    private const val MAX_DEPTH = 10
    private const val MAX_NODES = 120

    fun snapshot(root: AccessibilityNodeInfo?): WritableArray {
        val list = Arguments.createArray()
        if (root == null) return list
        var count = 0

        fun visit(node: AccessibilityNodeInfo?, depth: Int, inheritedSensitive: Boolean = false) {
            if (node == null || depth > MAX_DEPTH || count >= MAX_NODES) return
            val isSensitive = inheritedSensitive || node.isPassword || node.isEditable
            val text = when {
                node.isPassword -> "[REDACTED_PASSWORD]"
                isSensitive -> ""
                else -> node.text?.toString()
            }
            val desc = if (isSensitive) "" else node.contentDescription?.toString()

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
                    putBoolean("sensitive", isSensitive)
                    putMap(
                        "bounds",
                        Arguments.createMap().apply {
                            putInt("left", bounds.left)
                            putInt("top", bounds.top)
                            putInt("right", bounds.right)
                            putInt("bottom", bounds.bottom)
                        },
                    )
                }
                list.pushMap(map)
                count += 1
            }

            for (i in 0 until node.childCount) {
                visit(node.getChild(i), depth + 1, isSensitive)
            }
        }

        visit(root, 0)
        return list
    }

    fun snapshotJson(root: AccessibilityNodeInfo?): JSONArray {
        val list = JSONArray()
        if (root == null) return list
        var count = 0

        fun visit(node: AccessibilityNodeInfo?, depth: Int, inheritedSensitive: Boolean = false) {
            if (node == null || depth > MAX_DEPTH || count >= MAX_NODES) return
            val isSensitive = inheritedSensitive || node.isPassword || node.isEditable
            val text = if (isSensitive) "" else node.text?.toString()
            val desc = if (isSensitive) "" else node.contentDescription?.toString()

            if (!text.isNullOrBlank() || !desc.isNullOrBlank() || node.isClickable || node.isEditable || node.isScrollable) {
                val bounds = Rect()
                node.getBoundsInScreen(bounds)
                list.put(
                    JSONObject()
                        .put("id", "node_$count")
                        .put("className", node.className?.toString() ?: "")
                        .put("text", text ?: "")
                        .put("contentDescription", desc ?: "")
                        .put("resourceId", node.viewIdResourceName ?: "")
                        .put("clickable", node.isClickable)
                        .put("editable", node.isEditable)
                        .put("scrollable", node.isScrollable)
                        .put("sensitive", isSensitive)
                        .put(
                            "bounds",
                            JSONObject()
                                .put("left", bounds.left)
                                .put("top", bounds.top)
                                .put("right", bounds.right)
                                .put("bottom", bounds.bottom),
                        ),
                )
                count += 1
            }

            for (i in 0 until node.childCount) {
                visit(node.getChild(i), depth + 1, isSensitive)
            }
        }

        visit(root, 0)
        return list
    }

    fun findNodeByQuery(root: AccessibilityNodeInfo?, query: String): AccessibilityNodeInfo? {
        if (root == null || query.isBlank()) return null
        val lower = query.lowercase()
        val stack = ArrayDeque<Pair<AccessibilityNodeInfo, Boolean>>()
        stack.add(root to false)
        while (stack.isNotEmpty()) {
            val (node, inheritedSensitive) = stack.removeFirst()
            val isSensitive = inheritedSensitive || node.isPassword || node.isEditable
            val text = if (isSensitive) "" else node.text?.toString()?.lowercase().orEmpty()
            val desc = if (isSensitive) "" else node.contentDescription?.toString()?.lowercase().orEmpty()
            val id = node.viewIdResourceName?.lowercase().orEmpty()
            if (text.contains(lower) || desc.contains(lower) || id.contains(lower)) {
                return node
            }
            for (i in 0 until node.childCount) {
                node.getChild(i)?.let { stack.addLast(it to isSensitive) }
            }
        }
        return null
    }
}
