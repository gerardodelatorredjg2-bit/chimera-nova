package dev.chimeranova.app

import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioTrack
import kotlin.math.PI
import kotlin.math.sin

/**
 * Small UI smoke-test player. This is deliberately not presented as a speech
 * or singing synthesizer; it only produces a short harmonic reference tone.
 */
class TonePlayer {
    @Volatile
    private var activeTrack: AudioTrack? = null

    @Synchronized
    fun play(frequencyHz: Int, volume: Float) {
        stop()

        val sampleRate = 44_100
        val frameCount = sampleRate * 2 / 3
        val safeFrequency = frequencyHz.coerceIn(80, 800).toDouble()
        val safeVolume = volume.coerceIn(0f, 1f).toDouble()
        val samples = ShortArray(frameCount) { index ->
            val time = index.toDouble() / sampleRate
            val fundamental = sin(2.0 * PI * safeFrequency * time)
            val secondHarmonic = 0.28 * sin(2.0 * PI * safeFrequency * 2.0 * time)
            val thirdHarmonic = 0.10 * sin(2.0 * PI * safeFrequency * 3.0 * time)
            val envelope = minOf(1.0, index / 240.0, (frameCount - index) / 240.0)
            ((fundamental + secondHarmonic + thirdHarmonic) * envelope *
                safeVolume * Short.MAX_VALUE * 0.70).toInt().toShort()
        }

        val track = AudioTrack.Builder()
            .setAudioAttributes(
                AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC)
                    .build()
            )
            .setAudioFormat(
                AudioFormat.Builder()
                    .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                    .setSampleRate(sampleRate)
                    .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
                    .build()
            )
            .setBufferSizeInBytes(samples.size * 2)
            .setTransferMode(AudioTrack.MODE_STATIC)
            .build()

        val written = track.write(samples, 0, samples.size, AudioTrack.WRITE_BLOCKING)
        if (written <= 0) {
            track.release()
            return
        }

        activeTrack = track
        track.play()

        Thread {
            try {
                Thread.sleep(700)
            } catch (_: InterruptedException) {
                Thread.currentThread().interrupt()
            }
            synchronized(this) {
                if (activeTrack === track) {
                    runCatching { track.stop() }
                    track.release()
                    activeTrack = null
                }
            }
        }.start()
    }

    @Synchronized
    fun stop() {
        val track = activeTrack ?: return
        activeTrack = null
        runCatching { track.pause() }
        runCatching { track.flush() }
        runCatching { track.stop() }
        track.release()
    }
}
