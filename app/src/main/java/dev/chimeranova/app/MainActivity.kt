package dev.chimeranova.app

import android.graphics.Color
import android.os.Bundle
import android.view.Gravity
import android.view.ViewGroup
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.SeekBar
import android.widget.TextView
import androidx.activity.ComponentActivity

class MainActivity : ComponentActivity() {
    private val background = Color.rgb(16, 16, 24)
    private val panel = Color.rgb(29, 29, 43)
    private val accent = Color.rgb(124, 92, 252)
    private val primaryText = Color.rgb(245, 245, 250)
    private val secondaryText = Color.rgb(174, 174, 194)

    private val tonePlayer = TonePlayer()
    private var frequencyHz = 220
    private var volume = 0.55f
    private lateinit var pitchValue: TextView
    private lateinit var volumeValue: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = background
        window.navigationBarColor = background

        val content = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(22), dp(28), dp(22), dp(28))
            setBackgroundColor(background)
        }
        val scroll = ScrollView(this).apply {
            addView(
                content,
                ScrollView.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.WRAP_CONTENT
                )
            )
        }

        content.addView(label("CHIMERA NOVA", 13f, accent, true))
        content.addView(space(10))
        content.addView(label("Laboratorio vocal", 30f, primaryText, true))
        content.addView(space(8))
        content.addView(
            label(
                "Primera versión de desarrollo. Ajusta el tono y prueba el generador de audio.",
                15f,
                secondaryText
            )
        )
        content.addView(space(24))

        val statusPanel = panel()
        statusPanel.addView(label("ESTADO DEL MOTOR", 12f, accent, true))
        statusPanel.addView(space(8))
        statusPanel.addView(label("Prototipo de audio activo", 18f, primaryText, true))
        statusPanel.addView(space(5))
        statusPanel.addView(
            label(
                "El sonido actual es una señal armónica de prueba. La voz hablada y el canto todavía están en desarrollo.",
                13f,
                secondaryText
            )
        )
        content.addView(statusPanel)
        content.addView(space(22))

        content.addView(label("Frecuencia / tono", 18f, primaryText, true))
        pitchValue = label("$frequencyHz Hz", 14f, secondaryText)
        content.addView(pitchValue)
        val pitchSlider = SeekBar(this).apply {
            max = 720
            progress = frequencyHz - 80
            progressTintList = android.content.res.ColorStateList.valueOf(accent)
            thumbTintList = android.content.res.ColorStateList.valueOf(accent)
        }
        pitchSlider.setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
            override fun onProgressChanged(seekBar: SeekBar?, progress: Int, fromUser: Boolean) {
                frequencyHz = 80 + progress
                pitchValue.text = "$frequencyHz Hz"
            }
            override fun onStartTrackingTouch(seekBar: SeekBar?) = Unit
            override fun onStopTrackingTouch(seekBar: SeekBar?) = Unit
        })
        content.addView(pitchSlider)
        content.addView(space(18))

        content.addView(label("Volumen", 18f, primaryText, true))
        volumeValue = label("55%", 14f, secondaryText)
        content.addView(volumeValue)
        val volumeSlider = SeekBar(this).apply {
            max = 100
            progress = 55
            progressTintList = android.content.res.ColorStateList.valueOf(accent)
            thumbTintList = android.content.res.ColorStateList.valueOf(accent)
        }
        volumeSlider.setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
            override fun onProgressChanged(seekBar: SeekBar?, progress: Int, fromUser: Boolean) {
                volume = progress / 100f
                volumeValue.text = "$progress%"
            }
            override fun onStartTrackingTouch(seekBar: SeekBar?) = Unit
            override fun onStopTrackingTouch(seekBar: SeekBar?) = Unit
        })
        content.addView(volumeSlider)
        content.addView(space(22))

        val playButton = Button(this).apply {
            text = "Probar tono"
            setTextColor(Color.WHITE)
            backgroundTintList = android.content.res.ColorStateList.valueOf(accent)
            setOnClickListener { tonePlayer.play(frequencyHz, volume) }
        }
        val stopButton = Button(this).apply {
            text = "Detener audio"
            setTextColor(primaryText)
            backgroundTintList = android.content.res.ColorStateList.valueOf(panel)
            setOnClickListener { tonePlayer.stop() }
        }
        content.addView(playButton, matchWidth())
        content.addView(space(8))
        content.addView(stopButton, matchWidth())
        content.addView(space(26))

        content.addView(label("Próximas funciones", 18f, primaryText, true))
        content.addView(space(8))
        content.addView(label("• Motor vocal Rust + integración JNI", 14f, secondaryText))
        content.addView(label("• Síntesis de vocales y pronunciación en español", 14f, secondaryText))
        content.addView(label("• Editor de canciones y letras MIDI", 14f, secondaryText))
        content.addView(label("• Vibrato, timbre, tono y varias voces", 14f, secondaryText))

        setContentView(scroll)
    }

    private fun panel(): LinearLayout = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        setPadding(dp(18), dp(18), dp(18), dp(18))
        setBackgroundColor(panel)
    }

    private fun label(
        text: String,
        size: Float,
        color: Int,
        bold: Boolean = false
    ): TextView = TextView(this).apply {
        this.text = text
        textSize = size
        setTextColor(color)
        if (bold) setTypeface(typeface, android.graphics.Typeface.BOLD)
    }

    private fun space(heightDp: Int) = android.view.View(this).apply {
        layoutParams = LinearLayout.LayoutParams(1, dp(heightDp))
    }

    private fun matchWidth() = LinearLayout.LayoutParams(
        ViewGroup.LayoutParams.MATCH_PARENT,
        ViewGroup.LayoutParams.WRAP_CONTENT
    )

    private fun dp(value: Int): Int =
        (value * resources.displayMetrics.density).toInt()

    override fun onDestroy() {
        tonePlayer.stop()
        super.onDestroy()
    }
}
