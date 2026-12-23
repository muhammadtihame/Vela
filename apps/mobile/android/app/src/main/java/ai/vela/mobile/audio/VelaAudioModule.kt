package ai.vela.mobile.audio

import android.Manifest
import android.content.pm.PackageManager
import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.AudioTrack
import android.media.MediaRecorder
import android.media.audiofx.AcousticEchoCanceler
import android.media.audiofx.NoiseSuppressor
import android.util.Base64
import androidx.core.content.ContextCompat
import com.facebook.react.bridge.Arguments
import com.facebook.react.bridge.Promise
import com.facebook.react.bridge.ReactApplicationContext
import com.facebook.react.bridge.ReactContextBaseJavaModule
import com.facebook.react.bridge.ReactMethod
import com.facebook.react.bridge.ReadableMap
import com.facebook.react.modules.core.DeviceEventManagerModule
import java.util.concurrent.atomic.AtomicBoolean
import kotlin.concurrent.thread

/**
 * Low-latency streaming PCM16 audio module with hardware AEC, Noise Suppression,
 * and instant barge-in playback interruption.
 */
class VelaAudioModule(private val reactContext: ReactApplicationContext) :
    ReactContextBaseJavaModule(reactContext) {

    private var audioRecord: AudioRecord? = null
    private var audioTrack: AudioTrack? = null
    private var aec: AcousticEchoCanceler? = null
    private var ns: NoiseSuppressor? = null
    private val recording = AtomicBoolean(false)
    private val muted = AtomicBoolean(false)

    override fun getName(): String = "VelaAudio"

    @ReactMethod
    fun requestMicrophonePermission(promise: Promise) {
        val granted = ContextCompat.checkSelfPermission(
            reactContext,
            Manifest.permission.RECORD_AUDIO,
        ) == PackageManager.PERMISSION_GRANTED
        promise.resolve(granted)
    }

    @ReactMethod
    fun startRecording(config: ReadableMap, promise: Promise) {
        if (ContextCompat.checkSelfPermission(reactContext, Manifest.permission.RECORD_AUDIO)
            != PackageManager.PERMISSION_GRANTED
        ) {
            promise.reject("PERMISSION_DENIED", "RECORD_AUDIO permission not granted.")
            return
        }

        val sampleRate = if (config.hasKey("sampleRate")) config.getInt("sampleRate") else 16000
        val minBuf = AudioRecord.getMinBufferSize(
            sampleRate,
            AudioFormat.CHANNEL_IN_MONO,
            AudioFormat.ENCODING_PCM_16BIT,
        )
        val record = AudioRecord(
            MediaRecorder.AudioSource.VOICE_COMMUNICATION,
            sampleRate,
            AudioFormat.CHANNEL_IN_MONO,
            AudioFormat.ENCODING_PCM_16BIT,
            minBuf * 2,
        )
        if (config.hasKey("echoCancellation") && config.getBoolean("echoCancellation") &&
            AcousticEchoCanceler.isAvailable()
        ) {
            aec = AcousticEchoCanceler.create(record.audioSessionId)?.apply { enabled = true }
        }
        if (config.hasKey("noiseSuppression") && config.getBoolean("noiseSuppression") &&
            NoiseSuppressor.isAvailable()
        ) {
            ns = NoiseSuppressor.create(record.audioSessionId)?.apply { enabled = true }
        }

        audioRecord = record
        recording.set(true)
        record.startRecording()

        thread(name = "VelaAudioCapture") {
            val buf = ByteArray(minBuf)
            val emitter = reactContext.getJSModule(DeviceEventManagerModule.RCTDeviceEventEmitter::class.java)
            while (recording.get()) {
                val read = record.read(buf, 0, buf.size)
                if (read > 0 && !muted.get()) {
                    val b64 = Base64.encodeToString(buf, 0, read, Base64.NO_WRAP)
                    val map = Arguments.createMap().apply {
                        putString("data", b64)
                        putInt("sampleRate", sampleRate)
                    }
                    emitter.emit("VelaAudioChunk", map)
                }
            }
        }
        promise.resolve(true)
    }

    @ReactMethod
    fun stopRecording(promise: Promise) {
        recording.set(false)
        audioRecord?.apply {
            try { stop() } catch (_: Exception) {}
            release()
        }
        audioRecord = null
        aec?.release(); aec = null
        ns?.release(); ns = null
        promise.resolve(null)
    }

    @ReactMethod
    fun setMuted(isMuted: Boolean, promise: Promise) {
        muted.set(isMuted)
        promise.resolve(null)
    }

    @ReactMethod
    fun enqueuePlaybackChunk(base64Pcm16: String, sampleRate: Int, promise: Promise) {
        val bytes = Base64.decode(base64Pcm16, Base64.DEFAULT)
        if (audioTrack == null) {
            val minOut = AudioTrack.getMinBufferSize(
                sampleRate,
                AudioFormat.CHANNEL_OUT_MONO,
                AudioFormat.ENCODING_PCM_16BIT,
            )
            audioTrack = AudioTrack.Builder()
                .setAudioAttributes(
                    AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_VOICE_COMMUNICATION)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                        .build()
                )
                .setAudioFormat(
                    AudioFormat.Builder()
                        .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                        .setSampleRate(sampleRate)
                        .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
                        .build()
                )
                .setBufferSizeInBytes(minOut * 2)
                .setTransferMode(AudioTrack.MODE_STREAM)
                .build()
                .apply { play() }
        }
        audioTrack?.write(bytes, 0, bytes.size)
        promise.resolve(null)
    }

    @ReactMethod
    fun interruptPlayback(promise: Promise) {
        audioTrack?.apply {
            pause()
            flush()
            play()
        }
        promise.resolve(null)
    }
}
