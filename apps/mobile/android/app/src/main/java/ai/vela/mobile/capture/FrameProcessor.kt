package ai.vela.mobile.capture

import android.graphics.Bitmap
import android.graphics.Color
import java.io.ByteArrayOutputStream
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.roundToInt

/**
 * Resizes, JPEG-compresses, and deduplicates screen frames on-device
 * before uploading to the Vela backend gateway.
 */
class FrameProcessor(
    private val maxDimension: Int = 1280,
    private val jpegQuality: Int = 75,
    private val diffThreshold: Double = 0.04,
) {
    private var previousSample: IntArray? = null

    data class Result(val jpegBytes: ByteArray, val changeScore: Double)

    fun process(bitmap: Bitmap): Result? {
        val scaled = scaleIfNeeded(bitmap)
        val sample = sampleGrid(scaled, gridSize = 16)
        val changeScore = computeMeanDiff(previousSample, sample)

        if (previousSample != null && changeScore < diffThreshold) {
            if (scaled !== bitmap) scaled.recycle()
            return null
        }

        val out = ByteArrayOutputStream()
        scaled.compress(Bitmap.CompressFormat.JPEG, jpegQuality.coerceIn(30, 95), out)
        previousSample = sample
        if (scaled !== bitmap) scaled.recycle()
        return Result(out.toByteArray(), changeScore)
    }

    fun reset() {
        previousSample = null
    }

    private fun scaleIfNeeded(bitmap: Bitmap): Bitmap {
        val maxSide = max(bitmap.width, bitmap.height)
        if (maxSide <= maxDimension) return bitmap
        val ratio = maxDimension.toFloat() / maxSide.toFloat()
        val targetW = max(1, (bitmap.width * ratio).roundToInt())
        val targetH = max(1, (bitmap.height * ratio).roundToInt())
        return Bitmap.createScaledBitmap(bitmap, targetW, targetH, true)
    }

    private fun sampleGrid(bitmap: Bitmap, gridSize: Int): IntArray {
        val tiny = Bitmap.createScaledBitmap(bitmap, gridSize, gridSize, true)
        val pixels = IntArray(gridSize * gridSize)
        tiny.getPixels(pixels, 0, gridSize, 0, 0, gridSize, gridSize)
        val luma = IntArray(pixels.size) { i ->
            val p = pixels[i]
            (0.299 * Color.red(p) + 0.587 * Color.green(p) + 0.114 * Color.blue(p)).roundToInt()
        }
        tiny.recycle()
        return luma
    }

    private fun computeMeanDiff(prev: IntArray?, curr: IntArray): Double {
        if (prev == null || prev.size != curr.size) return 1.0
        var total = 0L
        for (i in curr.indices) {
            total += abs(curr[i] - prev[i])
        }
        return total.toDouble() / (curr.size * 255.0)
    }
}
