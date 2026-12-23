package ai.vela.mobile

import ai.vela.mobile.accessibility.VelaAccessibilityModule
import ai.vela.mobile.audio.VelaAudioModule
import ai.vela.mobile.capture.VelaScreenCaptureModule
import ai.vela.mobile.intents.VelaIntentsModule
import com.facebook.react.ReactPackage
import com.facebook.react.bridge.NativeModule
import com.facebook.react.bridge.ReactApplicationContext
import com.facebook.react.uimanager.ViewManager

class VelaNativePackage : ReactPackage {
    override fun createNativeModules(reactContext: ReactApplicationContext): List<NativeModule> {
        return listOf(
            VelaScreenCaptureModule(reactContext),
            VelaAccessibilityModule(reactContext),
            VelaAudioModule(reactContext),
            VelaIntentsModule(reactContext),
        )
    }

    override fun createViewManagers(reactContext: ReactApplicationContext): List<ViewManager<*, *>> {
        return emptyList()
    }
}
