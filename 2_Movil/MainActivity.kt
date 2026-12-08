package com.example.panelpc

import android.Manifest
import android.annotation.SuppressLint
import android.app.AlertDialog
import android.app.DownloadManager
import android.net.Uri
import android.os.Environment
import android.graphics.Bitmap
import android.webkit.URLUtil
import android.webkit.ValueCallback
import android.widget.Toast
import com.google.mlkit.vision.barcode.common.Barcode
import com.google.mlkit.vision.codescanner.GmsBarcodeScanning
import com.google.mlkit.vision.codescanner.GmsBarcodeScannerOptions
import android.content.DialogInterface
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Bundle
import android.os.Build
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyPermanentlyInvalidatedException
import android.security.keystore.KeyProperties
import android.util.Base64
import androidx.biometric.BiometricManager
import androidx.biometric.BiometricPrompt
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec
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
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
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
        if (urls.isNotEmpty()) {
            enDemo = false
            webView.loadUrl(urls[0])
        }
    }

    private fun normalizar(texto: String): String? {
        val s = texto.trim().removePrefix("http://").removePrefix("https://").trimEnd('/')
        if (!Regex("^[A-Za-z0-9.-]+(:[0-9]{1,5})?$").matches(s)) return null
        return if (s.contains(":")) "http://" + s else "http://" + s + ":5000"
    }

    private fun mostrar(url: String): String = url.removePrefix("http://").removeSuffix(":5000")

    // ---- vincular con el QR que muestra el PC: hocicoos://vincular?d=100.64.1.2:5000&c=123456 ----
    private var codigoQR = ""

    private fun vincular(datos: Uri?): Boolean {
        if (datos == null || datos.scheme?.lowercase() != "hocicoos") return false
        val d = normalizar(datos.getQueryParameter("d") ?: "")
        if (d == null) {
            Toast.makeText(this, "Ese codigo QR no es de HocicoOS o no es valido", Toast.LENGTH_LONG).show()
            return false
        }
        val r = datos.getQueryParameter("r")?.let { normalizar(it) }
        codigoQR = (datos.getQueryParameter("c") ?: "").filter { it.isDigit() }.take(12)
        guardarUrls(listOfNotNull(d, if (r != null && r != d) r else null))
        return true
    }

    private fun escanearQR(volverObligatorio: Boolean) {
        try {
            val opciones = GmsBarcodeScannerOptions.Builder()
                .setBarcodeFormats(Barcode.FORMAT_QR_CODE)
                .build()
            val escaner = GmsBarcodeScanning.getClient(this, opciones)
            escaner.startScan()
                .addOnSuccessListener { codigo ->
                    val texto = codigo.rawValue ?: ""
                    val datos = try { Uri.parse(texto) } catch (e: Exception) { null }
                    if (datos != null && datos.scheme?.lowercase() == "hocicoos") {
                        vincular(datos)
                    } else {
                        Toast.makeText(this, "Ese codigo QR no es de HocicoOS", Toast.LENGTH_LONG).show()
                        if (volverObligatorio) pedirDirecciones(true)
                    }
                }
                .addOnCanceledListener {
                    if (volverObligatorio) pedirDirecciones(true)
                }
                .addOnFailureListener {
                    Toast.makeText(this, "No se pudo abrir el escaner de QR", Toast.LENGTH_LONG).show()
                    if (volverObligatorio) pedirDirecciones(true)
                }
        } catch (e: Exception) {
            Toast.makeText(this, "No se pudo abrir el escaner de QR", Toast.LENGTH_LONG).show()
            if (volverObligatorio) pedirDirecciones(true)
        }
    }

    private fun rellenarCodigoQR() {
        if (codigoQR.isEmpty()) return
        val c = codigoQR
        codigoQR = ""
        js("(function f(n){var e=document.getElementById('pin_cod');" +
                "if(e&&e.offsetParent!==null){e.value='" + c + "';return;}" +
                "if(n>0)setTimeout(function(){f(n-1)},400);})(25)")
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        vincular(intent.data)
    }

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
            .setMessage("Lo mas facil: pulsa \"Escanear QR\" y apunta al codigo que muestra HocicoOS en tu ordenador.\n\nO escribe aqui la direccion del PC (con Tailscale empieza por 100; el puerto 5000 se pone solo).")
            .setView(caja)
            .setPositiveButton("Guardar", null)
            .setNegativeButton("Escanear QR", null)
            .setCancelable(!obligatorio)
        if (obligatorio) {
            constructor.setNeutralButton("Ver modo demo") { _, _ -> entrarDemo() }
        } else {
            constructor.setNeutralButton("Cancelar", null)
        }
        val dialogo = constructor.create()
        dialogo.show()
        dialogo.getButton(DialogInterface.BUTTON_NEGATIVE).setOnClickListener {
            dialogo.dismiss()
            escanearQR(obligatorio)
        }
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
    private var cargando = false
    private val tiempoAgotado = Runnable {
        if (cargando) {
            cargando = false
            webView.stopLoading()
            mostrarSinPC()
        }
    }

    private val reintento = Runnable {
        if (!enDemo && urls.isNotEmpty()) {
            indiceUrl = (indiceUrl + 1) % urls.size
            webView.loadUrl(urls[indiceUrl])
        }
    }

    private fun mostrarSinPC() {
        val html = "<html><body style='background:#0b0b12;color:#fff;font-family:sans-serif;" +
                "text-align:center;padding-top:40vh'><h2>PC no disponible</h2>" +
                "<p style='color:#8888aa'>Reintentando...</p>" +
                "<button onclick='PanelAndroid.escanearQR()' style='margin-top:30px;padding:12px 22px;" +
                "border-radius:12px;border:1px solid #0a84ff;background:#0a84ff;color:#fff;font-size:16px'>" +
                "Escanear el QR del ordenador</button><br>" +
                "<button onclick='PanelAndroid.cambiarPC()' style='margin-top:16px;padding:12px 22px;" +
                "border-radius:12px;border:1px solid #556;background:transparent;color:#8cf;font-size:16px'>" +
                "Cambiar direccion del PC</button><br>" +
                "<button onclick='PanelAndroid.entrarDemo()' style='margin-top:16px;padding:12px 22px;" +
                "border-radius:12px;border:1px solid #6a5;background:transparent;color:#9e8;font-size:16px'>" +
                "Ver modo demo</button>" +
                "<p style='color:#666688;font-size:13px;margin-top:10px'>Para ensenar la app sin conexion, con datos simulados</p>" +
                "</body></html>"
        webView.loadDataWithBaseURL(null, html, "text/html", "utf-8", null)
        webView.removeCallbacks(reintento)
        webView.postDelayed(reintento, 4000)
    }

    // ---- modo demo: la misma pagina del panel con datos simulados, sin PC ----
    private var enDemo = false

    private fun copiaPagina(): File = File(filesDir, "panel_pagina.html")

    /** Guarda la pagina del panel cada vez que se conecta, para poder abrir la demo sin conexion. */
    private fun guardarCopiaPagina(url: String) {
        Thread {
            try {
                val u = URL(url)
                val raiz = URL(u.protocol, u.host, u.port, "/")
                val con = raiz.openConnection() as HttpURLConnection
                con.connectTimeout = 10000
                con.readTimeout = 10000
                val html = con.inputStream.bufferedReader(Charsets.UTF_8).use { it.readText() }
                con.disconnect()
                if (html.contains("==DEMO_INI==")) copiaPagina().writeText(html, Charsets.UTF_8)
            } catch (e: Exception) {
            }
        }.start()
    }

    private fun entrarDemo() {
        webView.removeCallbacks(reintento)
        webView.removeCallbacks(tiempoAgotado)
        cargando = false
        webView.stopLoading()
        var html = try { copiaPagina().readText(Charsets.UTF_8) } catch (e: Exception) { "" }
        if (html.isEmpty()) {
            html = try { assets.open("demo.html").bufferedReader(Charsets.UTF_8).use { it.readText() } } catch (e: Exception) { "" }
        }
        if (html.isEmpty()) {
            Toast.makeText(this, "No hay copia del panel para la demo. Conectate una vez a tu PC y vuelve a intentarlo.", Toast.LENGTH_LONG).show()
            return
        }
        html = html.replaceFirst("<head>", "<head><script>window.__PANEL_DEMO = true;</script>")
        enDemo = true
        webView.loadDataWithBaseURL("https://demo.panelpc.local/", html, "text/html", "utf-8", null)
    }

    private fun salirDemo() {
        enDemo = false
        if (urls.isEmpty()) {
            pedirDirecciones(true)
        } else {
            indiceUrl = 0
            webView.loadUrl(urls[0])
        }
    }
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

    // ---- huella: el codigo se guarda cifrado con una clave que solo se abre con la huella ----
    private val aliasHuella = "panelpc_huella"

    private fun huellaDisponible(): Boolean =
        BiometricManager.from(this)
            .canAuthenticate(BiometricManager.Authenticators.BIOMETRIC_STRONG) == BiometricManager.BIOMETRIC_SUCCESS

    private fun claveHuella(crear: Boolean): SecretKey? {
        val ks = KeyStore.getInstance("AndroidKeyStore")
        ks.load(null)
        val existente = ks.getKey(aliasHuella, null) as? SecretKey
        if (existente != null || !crear) return existente
        val gen = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
        val b = KeyGenParameterSpec.Builder(
            aliasHuella, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT
        )
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setKeySize(256)
            .setUserAuthenticationRequired(true)
            .setInvalidatedByBiometricEnrollment(true)
        if (Build.VERSION.SDK_INT >= 30) {
            b.setUserAuthenticationParameters(0, KeyProperties.AUTH_BIOMETRIC_STRONG)
        }
        gen.init(b.build())
        return gen.generateKey()
    }

    private fun olvidarHuella() {
        try {
            val ks = KeyStore.getInstance("AndroidKeyStore")
            ks.load(null)
            if (ks.containsAlias(aliasHuella)) ks.deleteEntry(aliasHuella)
        } catch (e: Exception) {
        }
        getSharedPreferences("panel", MODE_PRIVATE).edit().remove("hp").remove("hi").apply()
    }

    private fun huellaTiene(): Boolean {
        val p = getSharedPreferences("panel", MODE_PRIVATE)
        return p.contains("hp") && p.contains("hi")
    }

    private fun pedirHuella(
        cifrador: Cipher, titulo: String, subtitulo: String,
        alOk: (Cipher) -> Unit, alError: (String) -> Unit
    ) {
        val ejecutor = ContextCompat.getMainExecutor(this)
        val aviso = BiometricPrompt(this, ejecutor, object : BiometricPrompt.AuthenticationCallback() {
            override fun onAuthenticationSucceeded(result: BiometricPrompt.AuthenticationResult) {
                val c = result.cryptoObject?.cipher
                if (c != null) alOk(c) else alError("No se pudo usar la huella")
            }

            override fun onAuthenticationError(errorCode: Int, errString: CharSequence) {
                val callado = errorCode == BiometricPrompt.ERROR_NEGATIVE_BUTTON ||
                        errorCode == BiometricPrompt.ERROR_USER_CANCELED ||
                        errorCode == BiometricPrompt.ERROR_CANCELED
                alError(if (callado) "" else errString.toString())
            }
        })
        val info = BiometricPrompt.PromptInfo.Builder()
            .setTitle(titulo)
            .setSubtitle(subtitulo)
            .setNegativeButtonText("Usar codigo")
            .setAllowedAuthenticators(BiometricManager.Authenticators.BIOMETRIC_STRONG)
            .build()
        aviso.authenticate(info, BiometricPrompt.CryptoObject(cifrador))
    }

    private fun huellaFallo(mensaje: String, borrar: Boolean) {
        js("huellaFallo(" + comillas(mensaje) + ", " + borrar + ")")
    }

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
        fun escanearQR() {
            runOnUiThread { this@MainActivity.escanearQR(false) }
        }

        @JavascriptInterface
        fun entrarDemo() {
            runOnUiThread { this@MainActivity.entrarDemo() }
        }

        @JavascriptInterface
        fun salirDemo() {
            runOnUiThread { this@MainActivity.salirDemo() }
        }

        @JavascriptInterface
        fun huellaDisponible(): Boolean = this@MainActivity.huellaDisponible()

        @JavascriptInterface
        fun huellaTiene(): Boolean = this@MainActivity.huellaTiene()

        @JavascriptInterface
        fun huellaBorrar() {
            runOnUiThread { olvidarHuella() }
        }

        @JavascriptInterface
        fun huellaGuardar(codigo: String) {
            runOnUiThread {
                try {
                    olvidarHuella()
                    val c = Cipher.getInstance("AES/GCM/NoPadding")
                    c.init(Cipher.ENCRYPT_MODE, claveHuella(true))
                    pedirHuella(c, "Activar la huella", "Confirma con tu huella", { cc ->
                        try {
                            val cifrado = cc.doFinal(codigo.toByteArray(Charsets.UTF_8))
                            getSharedPreferences("panel", MODE_PRIVATE).edit()
                                .putString("hp", Base64.encodeToString(cifrado, Base64.NO_WRAP))
                                .putString("hi", Base64.encodeToString(cc.iv, Base64.NO_WRAP))
                                .apply()
                            js("huellaGuardadoOk()")
                        } catch (e: Exception) {
                            olvidarHuella()
                            huellaFallo("No se pudo activar la huella", false)
                        }
                    }, { mensaje ->
                        olvidarHuella()
                        huellaFallo(mensaje, false)
                    })
                } catch (e: Exception) {
                    olvidarHuella()
                    huellaFallo("No se pudo activar la huella", false)
                }
            }
        }

        @JavascriptInterface
        fun huellaEntrar() {
            runOnUiThread {
                try {
                    val prefs = getSharedPreferences("panel", MODE_PRIVATE)
                    val hp = prefs.getString("hp", null)
                    val hi = prefs.getString("hi", null)
                    val clave = claveHuella(false)
                    if (hp == null || hi == null || clave == null) {
                        olvidarHuella()
                        huellaFallo("Escribe tu codigo", true)
                        return@runOnUiThread
                    }
                    val c = Cipher.getInstance("AES/GCM/NoPadding")
                    c.init(
                        Cipher.DECRYPT_MODE, clave,
                        GCMParameterSpec(128, Base64.decode(hi, Base64.NO_WRAP))
                    )
                    pedirHuella(c, "HocicoOS", "Entra con tu huella", { cc ->
                        try {
                            val claro = String(
                                cc.doFinal(Base64.decode(hp, Base64.NO_WRAP)), Charsets.UTF_8
                            )
                            js("huellaOk(" + comillas(claro) + ")")
                        } catch (e: Exception) {
                            olvidarHuella()
                            huellaFallo("Escribe tu codigo", true)
                        }
                    }, { mensaje -> huellaFallo(mensaje, false) })
                } catch (e: KeyPermanentlyInvalidatedException) {
                    olvidarHuella()
                    huellaFallo("Tus huellas han cambiado. Escribe tu codigo", true)
                } catch (e: Exception) {
                    olvidarHuella()
                    huellaFallo("Escribe tu codigo", true)
                }
            }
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
            override fun onPageStarted(view: WebView?, url: String?, favicon: Bitmap?) {
                // si el PC esta apagado la conexion puede tardar mucho en fallar: se corta a los 10 s
                webView.removeCallbacks(tiempoAgotado)
                if (url != null && url.startsWith("http") && !url.contains("demo.panelpc.local")) {
                    cargando = true
                    webView.postDelayed(tiempoAgotado, 10000)
                }
            }

            override fun onPageFinished(view: WebView?, url: String?) {
                cargando = false
                webView.removeCallbacks(tiempoAgotado)
                if (!enDemo) rellenarCodigoQR()
                if (!enDemo && url != null && url.startsWith("http") && !url.contains("demo.panelpc.local")) {
                    guardarCopiaPagina(url)
                }
            }

            override fun onReceivedError(
                view: WebView?, request: WebResourceRequest?, error: WebResourceError?
            ) {
                if (request?.isForMainFrame == true) {
                    cargando = false
                    webView.removeCallbacks(tiempoAgotado)
                    mostrarSinPC()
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
        if (vincular(intent?.data)) {
            // ya conectado con los datos del QR
        } else if (urls.isEmpty()) {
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
