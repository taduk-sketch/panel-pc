package com.example.panelpc

import android.Manifest
import android.annotation.SuppressLint
import android.app.AlertDialog
import android.app.DownloadManager
import android.net.Uri
import android.os.Environment
import android.webkit.URLUtil
import android.webkit.ValueCallback
import android.widget.Toast
import android.content.DialogInterface
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Bundle
import android.os.Build
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.text.InputType
import android.view.View
import android.view.WindowManager
import android.webkit.JavascriptInterface
import android.webkit.JsPromptResult
import android.webkit.JsResult
import android.webkit.WebChromeClient
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.EditText
import android.widget.LinearLayout
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import org.json.JSONObject
import java.util.Locale

class MainActivity : AppCompatActivity() {

    // direcciones del PC, guardadas en el movil (la primera es la principal)
    private var urls: List<String> = emptyList()
    private var indiceUrl = 0

    private fun cargarUrls() {
        val guardado = getSharedPreferences("panel", MODE_PRIVATE).getString("urls", "") ?: ""
        urls = guardado.split("\n").map { it.trim() }.filter { it.isNotEmpty() }
    }

    private fun guardarUrls(lista: List<String>) {
        getSharedPreferences("panel", MODE_PRIVATE).edit().putString("urls", lista.joinToString("\n")).apply()
        cargarUrls()
        indiceUrl = 0
        if (urls.isNotEmpty()) webView.loadUrl(urls[0])
    }

    private fun normalizar(texto: String): String? {
        val s = texto.trim().removePrefix("http://").removePrefix("https://").trimEnd('/')
        if (!Regex("^[A-Za-z0-9.-]+(:[0-9]{1,5})?$").matches(s)) return null
        return if (s.contains(":")) "http://" + s else "http://" + s + ":5000"
    }

    private fun mostrar(url: String): String = url.removePrefix("http://").removeSuffix(":5000")

    private fun pedirDirecciones(obligatorio: Boolean) {
        val m = (16 * resources.displayMetrics.density).toInt()
        val caja = LinearLayout(this)
        caja.orientation = LinearLayout.VERTICAL
        caja.setPadding(m, m / 2, m, 0)
        val c1 = EditText(this)
        c1.hint = "Direccion de tu PC (ej. 100.64.1.2)"
        c1.inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_URI
        c1.setSingleLine()
        c1.setText(if (urls.isNotEmpty()) mostrar(urls[0]) else "")
        val c2 = EditText(this)
        c2.hint = "Direccion de reserva (opcional)"
        c2.inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_URI
        c2.setSingleLine()
        c2.setText(if (urls.size > 1) mostrar(urls[1]) else "")
        caja.addView(c1)
        caja.addView(c2)
        val constructor = AlertDialog.Builder(this)
            .setTitle("Conectar con tu PC")
            .setMessage("Escribe la direccion del PC donde funciona el panel. Con Tailscale es la que empieza por 100. El puerto 5000 se pone solo.")
            .setView(caja)
            .setPositiveButton("Guardar", null)
            .setCancelable(!obligatorio)
        if (!obligatorio) constructor.setNegativeButton("Cancelar", null)
        val dialogo = constructor.create()
        dialogo.show()
        dialogo.getButton(DialogInterface.BUTTON_POSITIVE).setOnClickListener {
            val a = normalizar(c1.text.toString())
            val t2 = c2.text.toString().trim()
            val b = if (t2.isEmpty()) null else normalizar(t2)
            if (a == null) {
                Toast.makeText(this, "La direccion no es valida", Toast.LENGTH_LONG).show()
            } else if (t2.isNotEmpty() && b == null) {
                Toast.makeText(this, "La direccion de reserva no es valida", Toast.LENGTH_LONG).show()
            } else {
                guardarUrls(listOfNotNull(a, b))
                dialogo.dismiss()
            }
        }
    }

    private lateinit var webView: WebView
    private var tts: TextToSpeech? = null
    private var ttsListo = false
    private var recognizer: SpeechRecognizer? = null
    private var escuchando = false
    private var pendienteHablar = false
    private var callbackArchivos: ValueCallback<Array<Uri>>? = null

    private val selectorArchivos =
        registerForActivityResult(ActivityResultContracts.GetMultipleContents()) { uris ->
            callbackArchivos?.onReceiveValue(if (uris.isNullOrEmpty()) null else uris.toTypedArray())
            callbackArchivos = null
        }

    private val permisoMic =
        registerForActivityResult(ActivityResultContracts.RequestPermission()) { ok ->
            if (ok && pendienteHablar) {
                iniciarEscucha()
            } else if (!ok) {
                js("vozError('Sin permiso de micrófono')")
            }
            pendienteHablar = false
        }

    private fun js(codigo: String) {
        runOnUiThread { webView.evaluateJavascript(codigo, null) }
    }

    private fun comillas(t: String): String = JSONObject.quote(t)

    inner class PuenteAndroid {
        @JavascriptInterface
        fun hablar() {
            runOnUiThread {
                if (ContextCompat.checkSelfPermission(
                        this@MainActivity, Manifest.permission.RECORD_AUDIO
                    ) == PackageManager.PERMISSION_GRANTED
                ) {
                    iniciarEscucha()
                } else {
                    pendienteHablar = true
                    permisoMic.launch(Manifest.permission.RECORD_AUDIO)
                }
            }
        }

        @JavascriptInterface
        fun parar() {
            runOnUiThread { detenerEscucha() }
        }

        @JavascriptInterface
        fun decir(texto: String) {
            runOnUiThread {
                if (ttsListo) tts?.speak(texto, TextToSpeech.QUEUE_FLUSH, null, "panel")
            }
        }

        @JavascriptInterface
        fun callar() {
            runOnUiThread { tts?.stop() }
        }

        @JavascriptInterface
        fun cambiarPC() {
            runOnUiThread { pedirDirecciones(false) }
        }

        @JavascriptInterface
        fun vibrar(ms: Int) {
            runOnUiThread {
                try {
                    val vib: Vibrator = if (Build.VERSION.SDK_INT >= 31) {
                        (getSystemService(VIBRATOR_MANAGER_SERVICE) as VibratorManager).defaultVibrator
                    } else {
                        @Suppress("DEPRECATION")
                        getSystemService(VIBRATOR_SERVICE) as Vibrator
                    }
                    if (Build.VERSION.SDK_INT >= 26) {
                        vib.vibrate(VibrationEffect.createOneShot(ms.toLong(), VibrationEffect.DEFAULT_AMPLITUDE))
                    } else {
                        @Suppress("DEPRECATION")
                        vib.vibrate(ms.toLong())
                    }
                } catch (e: Exception) {
                }
            }
        }
    }

    private fun iniciarEscucha() {
        if (!SpeechRecognizer.isRecognitionAvailable(this)) {
            js("vozError('Este móvil no tiene reconocimiento de voz')")
            return
        }
        tts?.stop()
        detenerEscucha()
        escuchando = true
        recognizer = SpeechRecognizer.createSpeechRecognizer(this).apply {
            setRecognitionListener(object : RecognitionListener {
                override fun onReadyForSpeech(params: Bundle?) {
                    js("vozListo()")
                }

                override fun onBeginningOfSpeech() {}
                override fun onRmsChanged(rmsdB: Float) {}
                override fun onBufferReceived(buffer: ByteArray?) {}
                override fun onEndOfSpeech() {}
                override fun onEvent(eventType: Int, params: Bundle?) {}

                override fun onPartialResults(partialResults: Bundle?) {
                    val l = partialResults?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                    if (!l.isNullOrEmpty()) js("vozParcial(" + comillas(l[0]) + ")")
                }

                override fun onResults(results: Bundle?) {
                    val l = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                    escuchando = false
                    liberar()
                    if (!l.isNullOrEmpty()) {
                        js("vozResultado(" + comillas(l[0]) + ")")
                    } else {
                        js("vozError('No te he entendido')")
                    }
                }

                override fun onError(error: Int) {
                    if (!escuchando) return
                    when (error) {
                        SpeechRecognizer.ERROR_NO_MATCH,
                        SpeechRecognizer.ERROR_SPEECH_TIMEOUT -> {
                            // sigue escuchando hasta que pulses otra vez
                            liberar()
                            runOnUiThread { if (escuchando) iniciarEscucha() }
                        }
                        SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS -> {
                            escuchando = false
                            liberar()
                            js("vozError('Sin permiso de micrófono')")
                        }
                        else -> {
                            escuchando = false
                            liberar()
                            js("vozError('Error del micrófono (" + error + ")')")
                        }
                    }
                }
            })
            val i = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                putExtra(RecognizerIntent.EXTRA_LANGUAGE, "es-ES")
                putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true)
                putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1)
            }
            startListening(i)
        }
    }

    private fun liberar() {
        try {
            recognizer?.destroy()
        } catch (e: Exception) {
        }
        recognizer = null
    }

    private fun detenerEscucha() {
        escuchando = false
        liberar()
    }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)

        WindowCompat.setDecorFitsSystemWindows(window, false)
        val ctrl = WindowInsetsControllerCompat(window, window.decorView)
        ctrl.hide(WindowInsetsCompat.Type.systemBars())
        ctrl.systemBarsBehavior = WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE

        tts = TextToSpeech(this) { estado ->
            if (estado == TextToSpeech.SUCCESS) {
                tts?.language = Locale("es", "ES")
                ttsListo = true
            }
        }

        webView = WebView(this)
        setContentView(webView)
        webView.settings.javaScriptEnabled = true
        webView.settings.domStorageEnabled = true
        webView.addJavascriptInterface(PuenteAndroid(), "PanelAndroid")

        webView.webViewClient = object : WebViewClient() {
            override fun onReceivedError(
                view: WebView?, request: WebResourceRequest?, error: WebResourceError?
            ) {
                if (request?.isForMainFrame == true) {
                    val html = "<html><body style='background:#0b0b12;color:#fff;font-family:sans-serif;" +
                            "text-align:center;padding-top:40vh'><h2>PC no disponible</h2>" +
                            "<p style='color:#8888aa'>Reintentando...</p>" +
                            "<button onclick='PanelAndroid.cambiarPC()' style='margin-top:30px;padding:12px 22px;" +
                            "border-radius:12px;border:1px solid #556;background:transparent;color:#8cf;font-size:16px'>" +
                            "Cambiar direccion del PC</button></body></html>"
                    view?.loadDataWithBaseURL(null, html, "text/html", "utf-8", null)
                    view?.postDelayed({
                        if (urls.isNotEmpty()) {
                            indiceUrl = (indiceUrl + 1) % urls.size
                            view.loadUrl(urls[indiceUrl])
                        }
                    }, 4000)
                }
            }
        }

        webView.setDownloadListener { url, _, contentDisposition, mimetype, _ ->
            try {
                val nombre = URLUtil.guessFileName(url, contentDisposition, mimetype)
                val peticion = DownloadManager.Request(Uri.parse(url))
                    .setTitle(nombre)
                    .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
                    .setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, nombre)
                (getSystemService(DOWNLOAD_SERVICE) as DownloadManager).enqueue(peticion)
                Toast.makeText(this, "Descargando " + nombre, Toast.LENGTH_SHORT).show()
            } catch (e: Exception) {
                Toast.makeText(this, "No se pudo descargar", Toast.LENGTH_LONG).show()
            }
        }

        webView.webChromeClient = object : WebChromeClient() {
            override fun onShowFileChooser(
                view: WebView?, callback: ValueCallback<Array<Uri>>?,
                params: FileChooserParams?
            ): Boolean {
                callbackArchivos?.onReceiveValue(null)
                callbackArchivos = callback
                selectorArchivos.launch("*/*")
                return true
            }

            override fun onJsAlert(view: WebView?, url: String?, message: String?, result: JsResult?): Boolean {
                AlertDialog.Builder(this@MainActivity)
                    .setMessage(message)
                    .setPositiveButton("OK") { _, _ -> result?.confirm() }
                    .setOnCancelListener { result?.confirm() }
                    .show()
                return true
            }

            override fun onJsConfirm(view: WebView?, url: String?, message: String?, result: JsResult?): Boolean {
                AlertDialog.Builder(this@MainActivity)
                    .setMessage(message)
                    .setPositiveButton("Sí") { _, _ -> result?.confirm() }
                    .setNegativeButton("No") { _, _ -> result?.cancel() }
                    .setOnCancelListener { result?.cancel() }
                    .show()
                return true
            }

            override fun onJsPrompt(
                view: WebView?, url: String?, message: String?, defaultValue: String?, result: JsPromptResult?
            ): Boolean {
                val campo = EditText(this@MainActivity)
                campo.inputType = InputType.TYPE_CLASS_NUMBER or InputType.TYPE_NUMBER_VARIATION_PASSWORD
                AlertDialog.Builder(this@MainActivity)
                    .setMessage(message)
                    .setView(campo)
                    .setPositiveButton("OK") { _, _ -> result?.confirm(campo.text.toString()) }
                    .setNegativeButton("Cancelar") { _, _ -> result?.cancel() }
                    .setOnCancelListener { result?.cancel() }
                    .show()
                return true
            }
        }

        cargarUrls()
        if (urls.isEmpty()) {
            pedirDirecciones(true)
        } else {
            webView.loadUrl(urls[0])
        }
    }

    override fun onPause() {
        super.onPause()
        detenerEscucha()
        tts?.stop()
    }

    override fun onDestroy() {
        detenerEscucha()
        tts?.shutdown()
        super.onDestroy()
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        if (webView.canGoBack()) webView.goBack() else super.onBackPressed()
    }
}
