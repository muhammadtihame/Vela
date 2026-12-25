package ai.vela.mobile.accessibility

import android.accessibilityservice.AccessibilityService
import android.content.Intent
import android.graphics.Color
import android.graphics.PixelFormat
import android.graphics.drawable.GradientDrawable
import android.net.Uri
import android.os.Handler
import android.os.Looper
import android.view.Gravity
import android.view.View
import android.view.WindowManager
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import org.json.JSONException
import org.json.JSONObject
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import java.nio.charset.StandardCharsets
import java.util.concurrent.Executors

internal class CrossAppTaskController(
    private val service: VelaAccessibilityService,
    private val sessionId: String,
    private val token: String,
    apiBaseUrl: String,
) {
    private val baseUrl = apiBaseUrl.trimEnd('/')
    private val windowManager =
        service.getSystemService(android.content.Context.WINDOW_SERVICE) as WindowManager
    private val mainHandler = Handler(Looper.getMainLooper())
    private val worker = Executors.newSingleThreadExecutor()
    private var overlay: View? = null
    private var taskInstruction: String? = null
    private var taskActive = false
    private var stopped = false
    private var stepCount = 0
    private val completedActions = mutableListOf<String>()
    private var latestStatus = "Open the target app, then tap Vela to enter a task."

    fun show() {
        mainHandler.post { showBubble() }
    }

    fun stop() {
        stopped = true
        taskActive = false
        worker.shutdownNow()
        mainHandler.post { removeOverlay() }
    }

    private fun showBubble(label: String = "V") {
        if (stopped) return
        val bubble = TextView(service).apply {
            text = label
            textSize = 17f
            setTextColor(Color.WHITE)
            gravity = Gravity.CENTER
            setPadding(16, 12, 16, 12)
            background = roundedBackground(0xFF5B5CE2.toInt(), 28f)
            elevation = 8f
            setOnClickListener { showTaskPanel() }
        }
        val params = overlayParams(
            WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL,
        ).apply {
            gravity = Gravity.TOP or Gravity.END
            x = 18
            y = 180
        }
        replaceOverlay(bubble, params)
    }

    private fun showTaskPanel() {
        val content = LinearLayout(service).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(16, 14, 16, 14)
            background = roundedBackground(0xFF20212B.toInt(), 18f)
        }
        val title = TextView(service).apply {
            text = "Vela screen actions"
            textSize = 17f
            setTextColor(Color.WHITE)
        }
        val status = TextView(service).apply {
            text = latestStatus
            textSize = 13f
            setTextColor(0xFFD4D5E0.toInt())
            setPadding(0, 8, 0, 8)
        }
        val input = EditText(service).apply {
            hint = "What should Vela do on this screen?"
            setTextColor(Color.WHITE)
            setHintTextColor(0xFFB4B5C5.toInt())
            setPadding(10, 8, 10, 8)
            minLines = 2
            maxLines = 4
            background = roundedBackground(0xFF343541.toInt(), 10f)
        }
        val buttons = LinearLayout(service).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.END
        }
        val close = Button(service).apply {
            text = "Close"
            setOnClickListener { showBubble() }
        }
        val run = Button(service).apply {
            text = "Run task"
            setOnClickListener {
                val instruction = input.text.toString().trim()
                if (instruction.isEmpty()) {
                    status.text = "Enter a task first."
                } else {
                    beginTask(instruction)
                }
            }
        }
        buttons.addView(close)
        buttons.addView(run)
        content.addView(title)
        content.addView(status)
        content.addView(input)
        content.addView(buttons)
        replaceOverlay(
            content,
            overlayParams(
                WindowManager.LayoutParams.MATCH_PARENT,
                WindowManager.LayoutParams.WRAP_CONTENT,
                WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL,
            ).apply {
                gravity = Gravity.TOP
                x = 18
                y = 90
                width = (service.resources.displayMetrics.widthPixels * 0.88f).toInt()
            },
        )
    }

    private fun beginTask(instruction: String) {
        if (taskActive) {
            latestStatus = "A task is already running."
            showBubble("…")
            return
        }
        if (service.targetApplicationRoot() == null) {
            latestStatus = "Open the target app before submitting a task."
            showTaskPanel()
            return
        }
        taskInstruction = instruction
        taskActive = true
        stepCount = 0
        completedActions.clear()
        latestStatus = "Working…"
        showBubble("…")
        planNextStep()
    }

    private fun planNextStep() {
        if (stopped || !taskActive) return
        if (stepCount >= MAX_ACTIONS) {
            finishTask("Stopped after $MAX_ACTIONS actions. Submit another task to continue.")
            return
        }

        val root = service.targetApplicationRoot()
        if (root == null) {
            finishTask("No target app is available. Reopen the target app and try again.")
            return
        }
        val uiTree = NodeTreeInspector.snapshotJson(root)
        val progress = completedActions.joinToString("\n")
        val body = try {
            JSONObject()
                .put("session_id", sessionId)
                .put("instruction", taskInstruction)
                .put("platform", "android")
                .put("screen_context", progress)
                .put("ui_tree", uiTree)
                .toString()
        } catch (error: JSONException) {
            finishTask("Could not prepare the screen state: ${error.message}")
            return
        }
        latestStatus = "Planning the next action…"
        worker.execute {
            try {
                val response = postJson("$baseUrl/agent/execute", body)
                mainHandler.post { handlePlan(response) }
            } catch (error: IOException) {
                mainHandler.post { finishTask("Agent request failed: ${error.message}") }
            } catch (error: JSONException) {
                mainHandler.post { finishTask("Agent returned an invalid response: ${error.message}") }
            }
        }
    }

    private fun handlePlan(response: JSONObject) {
        if (stopped || !taskActive) return
        val action = response.optJSONObject("next_action")
        if (action == null) {
            finishTask(response.optString("message", "Task finished."))
            return
        }
        val hasInjectionWarnings =
            (response.optJSONArray("prompt_injection_warnings")?.length() ?: 0) > 0
        if (response.optBoolean("requires_confirmation") || hasInjectionWarnings) {
            showConfirmation(
                action,
                if (hasInjectionWarnings) {
                    "Screen text contained untrusted instructions. Review this action before continuing."
                } else {
                    response.optString("message", "This action needs your approval.")
                },
            )
        } else {
            executeApprovedAction(action)
        }
    }

    private fun showConfirmation(action: JSONObject, reason: String) {
        val content = LinearLayout(service).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(16, 14, 16, 14)
            background = roundedBackground(0xFF20212B.toInt(), 18f)
        }
        val title = TextView(service).apply {
            text = "Confirm action"
            textSize = 17f
            setTextColor(Color.WHITE)
        }
        val details = TextView(service).apply {
            text = "${action.optString("type")} ${action.optString("target")}\n$reason"
            textSize = 13f
            setTextColor(0xFFD4D5E0.toInt())
            setPadding(0, 10, 0, 10)
        }
        val buttons = LinearLayout(service).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.END
        }
        val deny = Button(service).apply {
            text = "Deny"
            setOnClickListener { rejectAction(action) }
        }
        val approve = Button(service).apply {
            text = "Approve"
            setOnClickListener { executeApprovedAction(action) }
        }
        buttons.addView(deny)
        buttons.addView(approve)
        content.addView(title)
        content.addView(details)
        content.addView(buttons)
        latestStatus = "Waiting for your approval."
        replaceOverlay(
            content,
            overlayParams(
                WindowManager.LayoutParams.MATCH_PARENT,
                WindowManager.LayoutParams.WRAP_CONTENT,
                WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL,
            ).apply {
                gravity = Gravity.TOP
                x = 18
                y = 90
                width = (service.resources.displayMetrics.widthPixels * 0.88f).toInt()
            },
        )
    }

    private fun rejectAction(action: JSONObject) {
        val body = confirmationBody(action, approved = false, clientResult = null)
        worker.execute {
            try {
                postJson("$baseUrl/agent/confirm", body)
                mainHandler.post { finishTask("Action denied. The task was stopped.") }
            } catch (error: IOException) {
                mainHandler.post { finishTask("Could not record the denial: ${error.message}") }
            } catch (error: JSONException) {
                mainHandler.post { finishTask("Could not record the denial: ${error.message}") }
            }
        }
    }

    private fun executeApprovedAction(action: JSONObject) {
        if (stopped || !taskActive) return
        replaceOverlay(null, null)
        mainHandler.post {
            val result = executeAction(action)
            worker.execute {
                try {
                    postJson(
                        "$baseUrl/agent/confirm",
                        confirmationBody(action, approved = true, clientResult = result),
                    )
                    if (!result.optBoolean("success")) {
                        mainHandler.post {
                            finishTask(result.optString("message", "Action failed."))
                        }
                        return@execute
                    }
                    stepCount += 1
                    completedActions.add(
                        "${action.optString("type")} ${action.optString("target")} succeeded."
                    )
                    Thread.sleep(ACTION_SETTLE_MS)
                    mainHandler.post { planNextStep() }
                } catch (error: IOException) {
                    mainHandler.post { finishTask("Action result could not be saved: ${error.message}") }
                } catch (error: JSONException) {
                    mainHandler.post { finishTask("Action result could not be saved: ${error.message}") }
                } catch (_: InterruptedException) {
                    Thread.currentThread().interrupt()
                }
            }
        }
    }

    private fun executeAction(action: JSONObject): JSONObject {
        val actionId = action.optString("id")
        val type = action.optString("type")
        val target = action.optString("target").takeIf { it.isNotBlank() }
        val payload = action.optJSONObject("payload") ?: JSONObject()
        val success = when (type) {
            "tap" -> {
                val coordinates = payload.optJSONObject("coordinates")
                service.performTap(
                    target,
                    coordinates?.optDouble("x")?.toFloat(),
                    coordinates?.optDouble("y")?.toFloat(),
                )
            }
            "long_press" -> {
                val coordinates = payload.optJSONObject("coordinates")
                service.performLongPress(
                    target,
                    coordinates?.optDouble("x")?.toFloat(),
                    coordinates?.optDouble("y")?.toFloat(),
                )
            }
            "scroll" -> service.performScroll(payload.optString("direction", "down"))
            "type" -> service.performTypeText(target, payload.optString("value"))
            "navigate" -> {
                val globalAction = when (target?.lowercase()) {
                    "home" -> AccessibilityService.GLOBAL_ACTION_HOME
                    "recents" -> AccessibilityService.GLOBAL_ACTION_RECENTS
                    else -> AccessibilityService.GLOBAL_ACTION_BACK
                }
                service.performGlobalAction(globalAction)
            }
            "open_url" -> openUrl(target.orEmpty())
            else -> false
        }
        val message = if (success) "$type executed." else "$type could not be executed."
        return JSONObject()
            .put("action_id", actionId)
            .put("success", success)
            .put("verified", success)
            .put("message", message)
            .put("platform", "android")
            .put("unsupported_on_platform", false)
            .put("error_code", if (success) JSONObject.NULL else "ACTION_FAILED")
            .put("post_state_summary", JSONObject.NULL)
    }

    private fun openUrl(rawUrl: String): Boolean {
        val uri = Uri.parse(rawUrl)
        if (uri.scheme != "https" && uri.scheme != "http") return false
        return try {
            service.startActivity(
                Intent(Intent.ACTION_VIEW, uri).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            )
            true
        } catch (_: android.content.ActivityNotFoundException) {
            false
        } catch (_: SecurityException) {
            false
        }
    }

    private fun confirmationBody(
        action: JSONObject,
        approved: Boolean,
        clientResult: JSONObject?,
    ): String = JSONObject()
        .put("session_id", sessionId)
        .put("action_id", action.optString("id"))
        .put("approved", approved)
        .put("platform", "android")
        .put("client_result", clientResult ?: JSONObject.NULL)
        .toString()

    @Throws(IOException::class, JSONException::class)
    private fun postJson(url: String, body: String): JSONObject {
        val connection = URL(url).openConnection() as HttpURLConnection
        try {
            connection.requestMethod = "POST"
            connection.connectTimeout = CONNECT_TIMEOUT_MS
            connection.readTimeout = READ_TIMEOUT_MS
            connection.setRequestProperty("Authorization", "Bearer $token")
            connection.setRequestProperty("Content-Type", "application/json")
            connection.doOutput = true
            connection.outputStream.use { stream ->
                stream.write(body.toByteArray(StandardCharsets.UTF_8))
            }
            val statusCode = connection.responseCode
            val responseStream = if (statusCode in 200..299) {
                connection.inputStream
            } else {
                connection.errorStream
            }
            val responseText = responseStream?.bufferedReader(StandardCharsets.UTF_8)?.use {
                it.readText()
            }.orEmpty()
            if (statusCode !in 200..299) {
                throw IOException("HTTP $statusCode: $responseText")
            }
            return JSONObject(responseText)
        } finally {
            connection.disconnect()
        }
    }

    private fun finishTask(message: String) {
        taskActive = false
        latestStatus = message
        showBubble(if (message.contains("failed", ignoreCase = true)) "!" else "V")
    }

    private fun replaceOverlay(view: View?, params: WindowManager.LayoutParams?) {
        overlay?.let {
            try {
                windowManager.removeView(it)
            } catch (_: IllegalArgumentException) {
                // The system can detach an overlay while its permission screen is open.
            }
        }
        overlay = view
        if (view != null && params != null && !stopped) {
            try {
                windowManager.addView(view, params)
            } catch (_: WindowManager.BadTokenException) {
                overlay = null
                latestStatus = "Overlay permission is no longer available. Re-enable it in Android settings."
                Toast.makeText(service, latestStatus, Toast.LENGTH_LONG).show()
            } catch (_: SecurityException) {
                overlay = null
                latestStatus = "Android denied the floating control. Check Vela's overlay permission."
                Toast.makeText(service, latestStatus, Toast.LENGTH_LONG).show()
            }
        }
    }

    private fun removeOverlay() {
        replaceOverlay(null, null)
    }

    private fun overlayParams(width: Int, height: Int, flags: Int) =
        WindowManager.LayoutParams(
            width,
            height,
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
            flags or WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
            PixelFormat.TRANSLUCENT,
        )

    private fun roundedBackground(color: Int, radius: Float) = GradientDrawable().apply {
        setColor(color)
        cornerRadius = radius
    }

    companion object {
        private const val MAX_ACTIONS = 8
        private const val CONNECT_TIMEOUT_MS = 15_000
        private const val READ_TIMEOUT_MS = 45_000
        private const val ACTION_SETTLE_MS = 900L
    }
}
