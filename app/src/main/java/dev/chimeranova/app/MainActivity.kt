package dev.chimeranova.app

import android.app.Activity
import android.app.AlertDialog
import android.media.MediaPlayer
import android.os.Bundle
import android.view.Gravity
import android.view.ViewGroup
import android.webkit.WebView
import android.widget.*
import androidx.webkit.WebViewAssetLoader
import androidx.webkit.WebViewClientCompat
import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.Executors

/** Original CHIMERA WebView plus remote Cloud Voice panel. */
class MainActivity : Activity() {
    private lateinit var webView: WebView
    private lateinit var assetLoader: WebViewAssetLoader
    private val executor = Executors.newSingleThreadExecutor()
    private var player: MediaPlayer? = null
    private val endpoint = "https://geradololiconkpol-ia-telegranm.hf.space/synthesize"

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = android.graphics.Color.rgb(12, 15, 18)
        window.navigationBarColor = android.graphics.Color.rgb(12, 15, 18)
        assetLoader = WebViewAssetLoader.Builder().addPathHandler("/", WebViewAssetLoader.AssetsPathHandler(this)).build()
        webView = WebView(this).apply {
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.mediaPlaybackRequiresUserGesture = false
            settings.allowFileAccess = false
            settings.allowContentAccess = false
            settings.setSupportZoom(false)
            settings.builtInZoomControls = false
            settings.displayZoomControls = false
            settings.useWideViewPort = true
            settings.loadWithOverviewMode = true
            webViewClient = object : WebViewClientCompat() {
                override fun shouldInterceptRequest(view: WebView, request: android.webkit.WebResourceRequest) =
                    assetLoader.shouldInterceptRequest(request.url)
                override fun shouldOverrideUrlLoading(view: WebView, request: android.webkit.WebResourceRequest): Boolean {
                    val u = request.url
                    return u.scheme != "https" || u.host != "appassets.androidplatform.net"
                }
            }
        }
        val root = FrameLayout(this)
        root.addView(webView, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        val cloud = Button(this).apply {
            text = "☁ Voz Cloud"
            setTextColor(-1)
            setBackgroundColor(android.graphics.Color.rgb(18, 105, 145))
            setOnClickListener { showCloudDialog() }
        }
        root.addView(cloud, FrameLayout.LayoutParams(dp(126), dp(48), Gravity.TOP or Gravity.END).apply {
            topMargin = dp(10); marginEnd = dp(10)
        })
        WebView.setWebContentsDebuggingEnabled(false)
        setContentView(root)
        webView.loadUrl("https://appassets.androidplatform.net/index.html")
    }

    private fun showCloudDialog() {
        val box = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(dp(18), dp(8), dp(18), dp(4)) }
        val input = EditText(this).apply {
            hint = "Texto (máximo 300 caracteres)"
            minLines = 3; maxLines = 6; gravity = Gravity.TOP
            setText("Hola, esta voz se genera en Hugging Face.")
        }
        val voices = Spinner(this).apply {
            adapter = ArrayAdapter(this@MainActivity, android.R.layout.simple_spinner_dropdown_item, listOf("female", "male", "child"))
        }
        val status = TextView(this).apply { text = "La voz se genera en el servidor."; setPadding(0, dp(8), 0, dp(8)) }
        val generate = Button(this).apply { text = "Generar voz cloud" }
        val play = Button(this).apply { text = "Reproducir WAV recibido"; isEnabled = false }
        box.addView(input); box.addView(voices); box.addView(status); box.addView(generate); box.addView(play)
        val dialog = AlertDialog.Builder(this).setTitle("CHIMERA · Cloud Voice").setView(box).setNegativeButton("Cerrar", null).create()
        generate.setOnClickListener {
            val phrase = input.text.toString().trim()
            val voice = voices.selectedItem.toString()
            if (phrase.isBlank()) { status.text = "Escribe texto primero."; return@setOnClickListener }
            if (phrase.length > 300) { status.text = "Máximo 300 caracteres."; return@setOnClickListener }
            generate.isEnabled = false; play.isEnabled = false; status.text = "Conectando… el Space puede estar despertando."
            executor.execute {
                var connection: HttpURLConnection? = null
                try {
                    connection = (URL(endpoint).openConnection() as HttpURLConnection).apply {
                        requestMethod = "POST"; connectTimeout = 20000; readTimeout = 120000; doOutput = true
                        setRequestProperty("Content-Type", "application/json; charset=utf-8")
                    }
                    connection.outputStream.use {
                        it.write(JSONObject().put("text", phrase).put("voice", voice).toString().toByteArray(Charsets.UTF_8))
                    }
                    val code = connection.responseCode
                    if (code !in 200..299) {
                        val detail = connection.errorStream?.bufferedReader()?.use { it.readText() }?.take(400) ?: "HTTP " + code
                        throw IllegalStateException(detail)
                    }
                    val audio = connection.inputStream.use { it.readBytes() }
                    if (audio.size < 44 || String(audio, 0, 4, Charsets.US_ASCII) != "RIFF" ||
                        String(audio, 8, 4, Charsets.US_ASCII) != "WAVE") throw IllegalStateException("Respuesta WAV inválida")
                    val file = File(cacheDir, "chimera-cloud.wav")
                    file.writeBytes(audio)
                    runOnUiThread {
                        status.text = "Audio recibido (" + (audio.size / 1024) + " KB)."
                        generate.isEnabled = true; play.isEnabled = true
                        play.setOnClickListener { playWav(file, status) }
                    }
                } catch (e: Exception) {
                    runOnUiThread { status.text = "Error: " + (e.message ?: "conexión") + ". Revisa el Space."; generate.isEnabled = true }
                } finally { connection?.disconnect() }
            }
        }
        dialog.show()
    }

    private fun playWav(file: File, status: TextView) {
        try {
            player?.release()
            player = MediaPlayer().apply {
                setDataSource(file.absolutePath)
                setOnPreparedListener { it.start(); status.text = "Reproduciendo voz cloud…" }
                setOnCompletionListener { status.text = "Audio terminado."; it.release(); player = null }
                setOnErrorListener { mp, _, _ -> status.text = "Error de reproducción."; mp.release(); player = null; true }
                prepareAsync()
            }
        } catch (e: Exception) { status.text = "No se pudo reproducir: " + e.message }
    }
    private fun dp(n: Int) = (n * resources.displayMetrics.density).toInt()
    override fun onResume() { super.onResume(); if (::webView.isInitialized) webView.onResume() }
    override fun onPause() { if (::webView.isInitialized) webView.onPause(); player?.pause(); super.onPause() }
    override fun onDestroy() {
        if (::webView.isInitialized) { webView.stopLoading(); webView.loadUrl("about:blank"); webView.destroy() }
        player?.release(); player = null; executor.shutdownNow(); super.onDestroy()
    }
}