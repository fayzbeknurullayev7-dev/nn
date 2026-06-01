package com.aether.ai.ui.components

import android.content.Context
import android.speech.tts.TextToSpeech
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.remember
import androidx.compose.ui.platform.LocalContext
import java.util.Locale

/** Wraps Android TextToSpeech for reading assistant replies aloud. */
class TextToSpeechManager(context: Context) {
    private var ready = false
    private val tts = TextToSpeech(context) { status ->
        ready = status == TextToSpeech.SUCCESS
        if (ready) tts.language = Locale.getDefault()
    }

    fun speak(text: String) {
        if (ready && text.isNotBlank()) {
            tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "aether-utterance")
        }
    }

    fun stop() = tts.stop()
    fun shutdown() = tts.shutdown()
}

/** Composable lifecycle-aware factory for [TextToSpeechManager]. */
@Composable
fun rememberTextToSpeech(): TextToSpeechManager {
    val context = LocalContext.current
    val manager = remember { TextToSpeechManager(context.applicationContext) }
    DisposableEffect(Unit) {
        onDispose { manager.shutdown() }
    }
    return manager
}
