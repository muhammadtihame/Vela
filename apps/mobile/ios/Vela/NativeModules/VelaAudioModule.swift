import AVFoundation
import Foundation

@objc(VelaAudio)
final class VelaAudioModule: RCTEventEmitter {
    private let audioEngine = AVAudioEngine()
    private let playerNode = AVAudioPlayerNode()
    private var isMuted = false
    private var isRecording = false

    override static func requiresMainQueueSetup() -> Bool { false }
    override func supportedEvents() -> [String]! { ["VelaAudioChunk"] }

    @objc func requestMicrophonePermission(
        _ resolve: @escaping RCTPromiseResolveBlock,
        rejecter reject: @escaping RCTPromiseRejectBlock
    ) {
        AVAudioSession.sharedInstance().requestRecordPermission { granted in
            resolve(granted)
        }
    }

    @objc func startRecording(
        _ config: NSDictionary,
        resolver resolve: @escaping RCTPromiseResolveBlock,
        rejecter reject: @escaping RCTPromiseRejectBlock
    ) {
        do {
            let session = AVAudioSession.sharedInstance()
            try session.setCategory(
                .playAndRecord,
                mode: .voiceChat,
                options: [.defaultToSpeaker, .allowBluetooth]
            )
            try session.setActive(true)

            let input = audioEngine.inputNode
            try input.setVoiceProcessingEnabled(true) // Hardware AEC + Noise Suppression
            let format = input.outputFormat(forBus: 0)

            audioEngine.attach(playerNode)
            audioEngine.connect(playerNode, to: audioEngine.mainMixerNode, format: format)

            input.installTap(onBus: 0, bufferSize: 1024, format: format) { [weak self] buffer, _ in
                guard let self, self.isRecording, !self.isMuted else { return }
                guard let channelData = buffer.floatChannelData?[0] else { return }
                let frameCount = Int(buffer.frameLength)
                var pcm16 = [Int16](repeating: 0, count: frameCount)
                for i in 0..<frameCount {
                    let clamped = max(-1.0, min(1.0, channelData[i]))
                    pcm16[i] = Int16(clamped * Float(Int16.max))
                }
                let data = pcm16.withUnsafeBufferPointer { Data(buffer: $0) }
                self.sendEvent(withName: "VelaAudioChunk", body: [
                    "data": data.base64EncodedString(),
                    "sampleRate": Int(format.sampleRate),
                ])
            }

            audioEngine.prepare()
            try audioEngine.start()
            playerNode.play()
            isRecording = true
            resolve(true)
        } catch {
            reject("AUDIO_START_FAILED", error.localizedDescription, error)
        }
    }

    @objc func stopRecording(
        _ resolve: @escaping RCTPromiseResolveBlock,
        rejecter reject: @escaping RCTPromiseRejectBlock
    ) {
        isRecording = false
        audioEngine.inputNode.removeTap(onBus: 0)
        playerNode.stop()
        audioEngine.stop()
        try? AVAudioSession.sharedInstance().setActive(false)
        resolve(nil)
    }

    @objc func setMuted(
        _ muted: Bool,
        resolver resolve: @escaping RCTPromiseResolveBlock,
        rejecter reject: @escaping RCTPromiseRejectBlock
    ) {
        isMuted = muted
        resolve(nil)
    }

    @objc func enqueuePlaybackChunk(
        _ base64Pcm16: String,
        sampleRate: NSNumber,
        resolver resolve: @escaping RCTPromiseResolveBlock,
        rejecter reject: @escaping RCTPromiseRejectBlock
    ) {
        guard let rawData = Data(base64Encoded: base64Pcm16) else {
            resolve(nil)
            return
        }
        let rate = sampleRate.doubleValue
        guard let format = AVAudioFormat(
            commonFormat: .pcmFormatFloat32,
            sampleRate: rate,
            channels: 1,
            interleaved: false
        ) else {
            resolve(nil)
            return
        }
        let frameCount = rawData.count / MemoryLayout<Int16>.size
        guard let buffer = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(frameCount)) else {
            resolve(nil)
            return
        }
        buffer.frameLength = AVAudioFrameCount(frameCount)
        rawData.withUnsafeBytes { ptr in
            let int16Ptr = ptr.bindMemory(to: Int16.self)
            if let out = buffer.floatChannelData?[0] {
                for i in 0..<frameCount {
                    out[i] = Float(int16Ptr[i]) / Float(Int16.max)
                }
            }
        }
        if !playerNode.isPlaying { playerNode.play() }
        playerNode.scheduleBuffer(buffer)
        resolve(nil)
    }

    @objc func interruptPlayback(
        _ resolve: @escaping RCTPromiseResolveBlock,
        rejecter reject: @escaping RCTPromiseRejectBlock
    ) {
        playerNode.stop()
        playerNode.play()
        resolve(nil)
    }
}
