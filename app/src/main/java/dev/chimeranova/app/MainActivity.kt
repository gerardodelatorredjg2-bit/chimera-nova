package dev.chimeranova.app

import android.app.Activity
import android.media.MediaPlayer
import android.os.Bundle
import android.view.Gravity
import android.widget.*
import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.Executors

/** Cloud-only CHIMERA client. No local voice engine, WASM, or manual file loading. */
class MainActivity : Activity() {
    private val executor = Executors.newSingleThreadExecutor()
    private var player: MediaPlayer? = null
    private val baseUrl = "https://geradololiconkpol-ia-telegranm.hf.space"
    private val synthUrl = "$baseUrl/synthesize"
    private val healthUrl = "$baseUrl/health"
    private lateinit var status: TextView
    private lateinit var generate: Button
    private lateinit var play: Button
    private lateinit var textInput: EditText
    private lateinit var voice: Spinner
    private var audioFile: File? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = android.graphics.Color.rgb(12, 15, 18)
        window.navigationBarColor = android.graphics.Color.rgb(12, 15, 18)
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_HORIZONTAL
            setPadding(dp(20), dp(24), dp(20), dp(20))
            setBackgroundColor(android.graphics.Color.rgb(12, 15, 18))
        }
        fun label(value: String, size: Float) = TextView(this).apply {
            text = value; textSize = size; setTextColor(android.graphics.Color.WHITE)
        }
        root.addView(label("CHIMERA Nova", 26f))
        root.addView(label("Voz 100% online · procesamiento en servidor", 14f).apply { setPadding(0, dp(8), 0, dp(18)) })
        textInput = EditText(this).apply {
            hint = "Escribe lo que quieres que diga (máx. 300 caracteres)"
            setText("Hola, esta voz se genera en la nube.")
            minLines = 4; maxLines = 7; gravity = Gravity.TOP
            setTextColor(android.graphics.Color.WHITE); setHintTextColor(android.graphics.Color.rgb(170, 170, 170))
            setBackgroundColor(android.graphics.Color.rgb(36, 40, 45)); setPadding(dp(12), dp(12), dp(12), dp(12))
        }
        root.addView(textInput, LinearLayout.LayoutParams(-1, dp(130)))
        voice = Spinner(this).apply {
            adapter = ArrayAdapter(this@MainActivity, android.R.layout.simple_spinner_dropdown_item, listOf("female", "male", "child"))
        }
        root.addView(voice, LinearLayout.LayoutParams(-1, dp(48)))
        status = label("Conéctate al servidor para generar voz.", 14f).apply { setPadding(0, dp(12), 0, dp(12)) }
        root.addView(status)
        val check = Button(this).apply { text = "Comprobar servidor" }
        root.addView(check, LinearLayout.LayoutParams(-1, dp(48)))
        generate = Button(this).apply { text = "Generar voz online" }
        root.addView(generate, LinearLayout.LayoutParams(-1, dp(52)))
        play = Button(this).apply { text = "Reproducir audio"; isEnabled = false }
        root.addView(play, LinearLayout.LayoutParams(-1, dp(48)))
        root.addView(label("No hay carga local ni motor WASM en el teléfono.", 12f).apply { setPadding(0, dp(18), 0, 0) })
        setContentView(ScrollView(this).apply { addView(root) })
        check.setOnClickListener { checkServer(check) }
        generate.setOnClickListener { synthesize() }
        play.setOnClickListener { audioFile?.let { playAudio(it) } }
        checkServer(check)
    }

    private fun checkServer(button: Button) {
        button.isEnabled = false
        status.text = "Comprobando conexión…"
        executor.execute {
            var conn: HttpURLConnection? = null
            try {
                conn = (URL(healthUrl).openConnection() as HttpURLConnection).apply {
                    requestMethod = "GET"; connectTimeout = 15000; readTimeout = 20000
                }
                val code = conn.responseCode
                val body = (if (code in 200..299) conn.inputStream else conn.errorStream)?.bufferedReader()?.use { it.readText() } ?: ""
                if (code !in 200..299) throw IllegalStateException("HTTP $code")
                val json = JSONObject(body)
                val online = json.optString("status") == "ok"
                runOnUiThread { status.text = if (online) "Servidor online · motor: " + json.optString("engine", "CHIMERA") else "Servidor respondió, motor no listo." }
            } catch (e: Exception) {
                runOnUiThread { status.text = "Servidor no disponible. Comprueba internet o espera a que el Space despierte." }
            } finally {
                conn?.disconnect()
                runOnUiThread { button.isEnabled = true }
            }
        }
    }

    private fun synthesize() {
        val phrase = textInput.text.toString().trim()
        if (phrase.isEmpty()) { status.text = "Escribe un texto."; return }
        if (phrase.length > 300) { status.text = "Máximo 300 caracteres."; return }
        generate.isEnabled = false; play.isEnabled = false; status.text = "Generando en el servidor…"
        executor.execute {
            var conn: HttpURLConnection? = null
            try {
                conn = (URL(synthUrl).openConnection() as HttpURLConnection).apply {
                    requestMethod = "POST"; connectTimeout = 20000; readTimeout = 150000; doOutput = true
                    setRequestProperty("Content-Type", "application/json; charset=utf-8")
                }
                conn.outputStream.use { it.write(JSONObject().put("text", phrase).put("voice", voice.selectedItem.toString()).toString().toByteArray(Charsets.UTF_8)) }
                val code = conn.responseCode
                if (code !in 200..299) {
                    val error = conn.errorStream?.bufferedReader()?.use { it.readText() }?.take(300) ?: "HTTP $code"
                    throw IllegalStateException(error)
                }
                val bytes = conn.inputStream.use { it.readBytes() }
                if (bytes.size < 44 || String(bytes, 0, 4, Charsets.US_ASCII) != "RIFF" || String(bytes, 8, 4, Charsets.US_ASCII) != "WAVE") throw IllegalStateException("WAV inválido")
                val file = File(cacheDir, "chimera-cloud.wav")
                file.writeBytes(bytes); audioFile = file
                runOnUiThread { status.text = "Audio generado online (" + (bytes.size / 1024) + " KB)."; play.isEnabled = true; generate.isEnabled = true }
            } catch (e: Exception) {
                runOnUiThread { status.text = "Falló la generación: " + (e.message ?: "error de conexión"); generate.isEnabled = true }
            } finally { conn?.disconnect() }
        }
    }

    private fun playAudio(file: File) {
        try {
            player?.release()
            player = MediaPlayer().apply {
                setDataSource(file.absolutePath)
                setOnPreparedListener { it.start(); status.text = "Reproduciendo audio recibido del servidor…" }
                setOnCompletionListener { status.text = "Audio terminado."; it.release(); player = null }
                setOnErrorListener { mp, _, _ -> status.text = "Error de reproducción."; mp.release(); player = null; true }
                prepareAsync()
            }
        } catch (e: Exception) { status.text = "No se pudo reproducir: " + (e.message ?: "error") }
    }
    private fun dp(n: Int) = (n * resources.displayMetrics.density).toInt()
    override fun onPause() { player?.pause(); super.onPause() }
    override fun onDestroy() { player?.release(); player = null; executor.shutdownNow(); super.onDestroy() }
}
