package dev.chimeranova.app

import android.app.Activity
import android.os.Bundle
import android.view.ViewGroup
import android.util.Log
import android.webkit.ConsoleMessage
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebView
import androidx.webkit.WebViewAssetLoader
import androidx.webkit.WebViewClientCompat

/**
 * Offline Android shell for the upstream CHIMERA application.
 *
 * The complete React UI, Rust/WebAssembly engine, phonetics and dictionaries are bundled
 * in app/src/main/assets by the Android workflow. WebViewAssetLoader serves those files from
 * a local HTTPS origin so WebAssembly and AudioWorklet work without an Internet connection.
 */
class MainActivity : Activity() {
    private lateinit var webView: WebView
    private lateinit var assetLoader: WebViewAssetLoader

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        window.statusBarColor = android.graphics.Color.rgb(12, 15, 18)
        window.navigationBarColor = android.graphics.Color.rgb(12, 15, 18)

        assetLoader = WebViewAssetLoader.Builder()
            .addPathHandler("/", WebViewAssetLoader.AssetsPathHandler(this))
            .build()

        webView = WebView(this).apply {
            layoutParams = ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
            )
            settings.apply {
                javaScriptEnabled = true
                domStorageEnabled = true
                mediaPlaybackRequiresUserGesture = false
                allowFileAccess = false
                allowContentAccess = false
                databaseEnabled = true
                setSupportZoom(false)
                builtInZoomControls = false
                displayZoomControls = false
                useWideViewPort = true
                loadWithOverviewMode = true
                cacheMode = android.webkit.WebSettings.LOAD_DEFAULT
            }
            webChromeClient = object : WebChromeClient() {
                override fun onConsoleMessage(message: ConsoleMessage): Boolean {
                    if ((this@MainActivity.applicationInfo.flags and android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE) != 0) {
                        Log.i("ChimeraWeb", "JS ${message.lineNumber()}: ${message.message()}")
                    }
                    return true
                }
            }
            webViewClient = object : WebViewClientCompat() {
                override fun shouldInterceptRequest(
                    view: WebView,
                    request: WebResourceRequest
                ) = assetLoader.shouldInterceptRequest(request.url)

                override fun onPageFinished(view: WebView, url: String) {
                    super.onPageFinished(view, url)
                    if ((this@MainActivity.applicationInfo.flags and android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE) != 0) {
                        view.evaluateJavascript(
                            """
                            (() => {
                              if (window.__chimeraProbeInstalled) return;
                              window.__chimeraProbeInstalled = true;
                              const probe = window.__chimeraProbe = { context: null, worklets: 0, pointerDowns: 0, analysers: [] };
                              const AC = window.AudioContext;
                              if (AC && AC.prototype.createAnalyser) {
                                const originalAnalyser = AC.prototype.createAnalyser;
                                AC.prototype.createAnalyser = function(...args) {
                                  const analyser = originalAnalyser.apply(this, args);
                                  probe.analysers.push(analyser);
                                  return analyser;
                                };
                              }
                              if (AC) window.AudioContext = new Proxy(AC, {
                                construct(Target, args) {
                                  const ctx = new Target(...args);
                                  probe.context = ctx;
                                  ctx.addEventListener("statechange", () => console.info("CHIMERA_AUDIO_STATE " + ctx.state));
                                  console.info("CHIMERA_AUDIO_CREATED rate=" + ctx.sampleRate);
                                  return ctx;
                                }
                              });
                              const AWN = window.AudioWorkletNode;
                              if (AWN) window.AudioWorkletNode = new Proxy(AWN, {
                                construct(Target, args) {
                                  const node = new Target(...args);
                                  probe.worklets++;
                                  node.addEventListener("processorerror", () => console.error("CHIMERA_WORKLET_PROCESSOR_ERROR"));
                                  console.info("CHIMERA_WORKLET_CREATED count=" + probe.worklets);
                                  return node;
                                }
                              });
                              const attach = () => document.querySelectorAll(".anatomy canvas").forEach(c => {
                                if (c.dataset.chimeraProbe) return;
                                c.dataset.chimeraProbe = "1";
                                c.addEventListener("pointerdown", () => { probe.pointerDowns++; console.info("CHIMERA_POINTER_DOWN " + probe.pointerDowns); }, true);
                              });
                              const report = () => {
                                attach();
                                const root = document.querySelector("#root");
                                const canvas = document.querySelector(".anatomy canvas");
                                const analyser = probe.analysers.find(a => a.fftSize === 2048);
                                let audioRms = null;
                                if (analyser) {
                                  const samples = new Float32Array(analyser.fftSize);
                                  analyser.getFloatTimeDomainData(samples);
                                  let sum = 0;
                                  for (const sample of samples) sum += sample * sample;
                                  audioRms = Math.sqrt(sum / samples.length);
                                }
                                console.info("CHIMERA_TEST " + JSON.stringify({
                                  appReady: !!root && !!root.firstElementChild,
                                  anatomyCanvas: !!canvas,
                                  breatheButton: Array.from(document.querySelectorAll("button")).some(b => b.innerText.toLowerCase().includes("breathe")),
                                  audioState: probe.context ? probe.context.state : "not-created",
                                  workletNodes: probe.worklets,
                                  audioRms: audioRms,
                                  pointerDowns: probe.pointerDowns,
                                  touchAction: canvas ? getComputedStyle(canvas).touchAction : "missing"
                                }));
                              };
                              new MutationObserver(report).observe(document.documentElement, {childList:true,subtree:true});
                              setInterval(report, 2000);
                              setTimeout(report, 1000);
                            })();
                            """.trimIndent(),
                            null
                        )
                    }
                }

                override fun shouldOverrideUrlLoading(
                    view: WebView,
                    request: WebResourceRequest
                ): Boolean {
                    // Keep navigation inside the bundled offline application.
                    val uri = request.url
                    return uri.scheme != "https" || uri.host != "appassets.androidplatform.net"
                }
            }
        }

        WebView.setWebContentsDebuggingEnabled(
            (applicationInfo.flags and android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE) != 0
        )
        setContentView(webView)
        webView.loadUrl("https://appassets.androidplatform.net/index.html")
    }

    override fun onResume() {
        super.onResume()
        if (::webView.isInitialized) webView.onResume()
    }

    override fun onPause() {
        if (::webView.isInitialized) webView.onPause()
        super.onPause()
    }

    override fun onDestroy() {
        if (::webView.isInitialized) {
            webView.stopLoading()
            webView.loadUrl("about:blank")
            webView.destroy()
        }
        super.onDestroy()
    }
}
