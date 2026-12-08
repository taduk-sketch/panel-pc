import UIKit
import WebKit
import AVFoundation

// La app es una ventana al panel que funciona en el PC (igual que la de Android).
// La pagina usa el objeto PanelAndroid para la voz, la biometria, la vibracion y cambiar de PC;
// aqui se crea uno equivalente que pasa las ordenes a Swift.
final class PanelViewController: UIViewController, WKNavigationDelegate, WKUIDelegate,
                                 WKScriptMessageHandler, WKDownloadDelegate {

    private var web: WKWebView!
    private var urls: [String] = []
    private var indice = 0
    private var cargando = false
    private var tiempoAgotado: DispatchWorkItem?
    private var reintento: DispatchWorkItem?
    private let voz = Voz()
    private var descargas: [WKDownload: URL] = [:]
    private var enDemo = false
    private var codigoQR = ""

    override var preferredStatusBarStyle: UIStatusBarStyle { .lightContent }

    // MARK: arranque
    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = UIColor(red: 0.043, green: 0.043, blue: 0.07, alpha: 1)

        let ajustes = WKWebViewConfiguration()
        let controlador = WKUserContentController()
        controlador.add(PuenteDebil(self), name: "panel")
        controlador.addUserScript(WKUserScript(source: PanelViewController.puenteJS(hd: Biometria.disponible(), ht: Biometria.tiene()),
                                               injectionTime: .atDocumentStart, forMainFrameOnly: true))
        ajustes.userContentController = controlador
        ajustes.allowsInlineMediaPlayback = true
        ajustes.websiteDataStore = .default()

        web = WKWebView(frame: .zero, configuration: ajustes)
        web.navigationDelegate = self
        web.uiDelegate = self
        web.isOpaque = false
        web.backgroundColor = view.backgroundColor
        web.scrollView.backgroundColor = view.backgroundColor
        web.allowsBackForwardNavigationGestures = true
        web.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(web)
        NSLayoutConstraint.activate([
            web.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor),
            web.bottomAnchor.constraint(equalTo: view.safeAreaLayoutGuide.bottomAnchor),
            web.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            web.trailingAnchor.constraint(equalTo: view.trailingAnchor),
        ])

        voz.js = { [weak self] codigo in self?.js(codigo) }
        urls = Direcciones.cargar()
    }

    override func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        if urls.isEmpty {
            pedirDirecciones(obligatorio: true)
        } else if web.url == nil {
            cargar(urls[0])
        }
    }

    func alSalir() {
        voz.parar()
        voz.callar()
    }

    private func cargar(_ url: String) {
        guard let u = URL(string: url) else { return }
        enDemo = false
        web.load(URLRequest(url: u))
    }

    // MARK: modo demo (sin PC): la misma pagina con datos simulados
    private static var copiaPagina: URL {
        FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0].appendingPathComponent("panel_pagina.html")
    }

    /// Guarda la pagina del panel cada vez que se conecta, para poder abrir la demo sin conexion.
    private func guardarCopiaPagina(_ url: URL) {
        guard var c = URLComponents(url: url, resolvingAgainstBaseURL: false) else { return }
        c.path = "/"
        c.query = nil
        guard let raiz = c.url else { return }
        var peticion = URLRequest(url: raiz)
        peticion.timeoutInterval = 10
        URLSession.shared.dataTask(with: peticion) { datos, _, _ in
            guard let d = datos, let html = String(data: d, encoding: .utf8), html.contains("==DEMO_INI==") else { return }
            try? html.write(to: PanelViewController.copiaPagina, atomically: true, encoding: .utf8)
        }.resume()
    }

    private func entrarDemo() {
        reintento?.cancel()
        tiempoAgotado?.cancel()
        cargando = false
        web.stopLoading()
        var html = (try? String(contentsOf: PanelViewController.copiaPagina, encoding: .utf8)) ?? ""
        if html.isEmpty, let u = Bundle.main.url(forResource: "demo", withExtension: "html") {
            html = (try? String(contentsOf: u, encoding: .utf8)) ?? ""
        }
        guard !html.isEmpty else {
            avisar("No hay copia del panel para la demo. Conectate una vez a tu PC y vuelve a intentarlo.")
            return
        }
        html = html.replacingOccurrences(of: "<head>", with: "<head><script>window.__PANEL_DEMO = true;</script>", options: [], range: html.range(of: "<head>"))
        enDemo = true
        web.loadHTMLString(html, baseURL: URL(string: "https://demo.panelpc.local/"))
    }

    private func salirDemo() {
        enDemo = false
        if urls.isEmpty {
            pedirDirecciones(obligatorio: true)
        } else {
            indice = 0
            cargar(urls[0])
        }
    }

    // MARK: vincular con el QR que muestra el PC
    /// hocicoos://vincular?d=100.64.1.2:5000&c=123456  (d = direccion del PC, c = codigo de emparejamiento)
    func vincular(_ url: URL) {
        guard url.scheme?.lowercased() == "hocicoos",
              let comp = URLComponents(url: url, resolvingAgainstBaseURL: false) else { return }
        var q: [String: String] = [:]
        for i in comp.queryItems ?? [] { q[i.name] = i.value ?? "" }
        guard let d = q["d"], let p = Direcciones.normalizar(d) else {
            if web != nil { avisar("Ese codigo QR no es de HocicoOS o no es valido.") }
            return
        }
        var lista = [p]
        if let r = q["r"], let pr = Direcciones.normalizar(r), pr != p { lista.append(pr) }
        codigoQR = String((q["c"] ?? "").filter { $0.isNumber }.prefix(12))
        Direcciones.guardar(lista)
        urls = lista
        indice = 0
        guard web != nil else { return }        // al arrancar, viewDidAppear ya carga la direccion
        presentedViewController?.dismiss(animated: false)
        cargar(lista[0])
    }

    /// Escribe el codigo de emparejamiento del QR en la pantalla de crear el PIN.
    private func rellenarCodigoQR() {
        guard !codigoQR.isEmpty else { return }
        let c = codigoQR
        codigoQR = ""
        js("""
        (function f(n) { var e = document.getElementById('pin_cod');
          if (e && e.offsetParent !== null) { e.value = '\(c)'; return; }
          if (n > 0) setTimeout(function () { f(n - 1); }, 400); })(25);
        """)
    }

    private func js(_ codigo: String) {
        web.evaluateJavaScript(codigo, completionHandler: nil)
    }

    // MARK: direcciones del PC
    private func pedirDirecciones(obligatorio: Bool) {
        let a = UIAlertController(
            title: "Conectar con tu PC",
            message: "Lo mas facil: pulsa \"Escanear QR\" y apunta al codigo que muestra HocicoOS en tu ordenador.\n\nO escribe aqui la direccion del PC (con Tailscale empieza por 100; el puerto 5000 se pone solo).",
            preferredStyle: .alert)
        a.addTextField { t in
            t.placeholder = "Direccion de tu PC (ej. 100.64.1.2)"
            t.text = self.urls.first.map(Direcciones.mostrar)
            t.keyboardType = .URL
            t.autocapitalizationType = .none
            t.autocorrectionType = .no
        }
        a.addTextField { t in
            t.placeholder = "Direccion de reserva (opcional)"
            t.text = self.urls.count > 1 ? Direcciones.mostrar(self.urls[1]) : ""
            t.keyboardType = .URL
            t.autocapitalizationType = .none
            t.autocorrectionType = .no
        }
        if !obligatorio {
            a.addAction(UIAlertAction(title: "Cancelar", style: .cancel))
        }
        a.addAction(UIAlertAction(title: "Escanear QR", style: .default) { _ in self.escanearQR(volver: obligatorio) })
        a.addAction(UIAlertAction(title: "Ver modo demo", style: .default) { _ in self.entrarDemo() })
        a.addAction(UIAlertAction(title: "Guardar", style: .default) { _ in
            let t1 = a.textFields?[0].text ?? ""
            let t2 = (a.textFields?[1].text ?? "").trimmingCharacters(in: .whitespaces)
            guard let p = Direcciones.normalizar(t1) else {
                self.avisar("La direccion no es valida") { self.pedirDirecciones(obligatorio: obligatorio) }
                return
            }
            var lista = [p]
            if !t2.isEmpty {
                guard let r = Direcciones.normalizar(t2) else {
                    self.avisar("La direccion de reserva no es valida") { self.pedirDirecciones(obligatorio: obligatorio) }
                    return
                }
                lista.append(r)
            }
            Direcciones.guardar(lista)
            self.urls = lista
            self.indice = 0
            self.cargar(lista[0])
        })
        present(a, animated: true)
    }

    // MARK: escanear el QR con la camara, dentro de la app
    private func escanearQR(volver obligatorio: Bool) {
        let abrir = {
            let e = EscanerQR()
            e.modalPresentationStyle = .fullScreen
            e.alLeer = { [weak self] texto in
                guard let self = self else { return }
                if let u = URL(string: texto), u.scheme?.lowercased() == "hocicoos" {
                    self.vincular(u)
                } else {
                    self.avisar("Ese codigo QR no es de HocicoOS.") { if obligatorio { self.pedirDirecciones(obligatorio: true) } }
                }
            }
            e.alCancelar = { [weak self] in if obligatorio { self?.pedirDirecciones(obligatorio: true) } }
            self.present(e, animated: true)
        }
        switch AVCaptureDevice.authorizationStatus(for: .video) {
        case .authorized: abrir()
        case .notDetermined:
            AVCaptureDevice.requestAccess(for: .video) { ok in
                DispatchQueue.main.async {
                    if ok { abrir() } else { self.avisar("Sin permiso de camara no se puede leer el QR.") { if obligatorio { self.pedirDirecciones(obligatorio: true) } } }
                }
            }
        default:
            avisar("HocicoOS no tiene permiso para usar la camara. Activalo en Ajustes > HocicoOS > Camara, o escribe la direccion a mano.") {
                if obligatorio { self.pedirDirecciones(obligatorio: true) }
            }
        }
    }

    private func avisar(_ texto: String, luego: (() -> Void)? = nil) {
        let a = UIAlertController(title: nil, message: texto, preferredStyle: .alert)
        a.addAction(UIAlertAction(title: "OK", style: .default) { _ in luego?() })
        present(a, animated: true)
    }

    // MARK: PC no disponible
    private func mostrarSinPC() {
        tiempoAgotado?.cancel()
        let html = """
        <html><head><meta name='viewport' content='width=device-width, initial-scale=1'></head>
        <body style='background:#0b0b12;color:#fff;font-family:-apple-system,sans-serif;text-align:center;padding-top:40vh'>
        <h2>PC no disponible</h2><p style='color:#8888aa'>Reintentando...</p>
        <button onclick='PanelAndroid.escanearQR()' style='margin-top:30px;padding:12px 22px;border-radius:12px;
        border:1px solid #0a84ff;background:#0a84ff;color:#fff;font-size:16px'>Escanear el QR del ordenador</button><br>
        <button onclick='PanelAndroid.cambiarPC()' style='margin-top:16px;padding:12px 22px;border-radius:12px;
        border:1px solid #556;background:transparent;color:#8cf;font-size:16px'>Cambiar direccion del PC</button><br>
        <button onclick='PanelAndroid.entrarDemo()' style='margin-top:16px;padding:12px 22px;border-radius:12px;
        border:1px solid #6a5;background:transparent;color:#9e8;font-size:16px'>Ver modo demo</button>
        <p style='color:#666688;font-size:13px;margin-top:10px'>Para ensenar la app sin conexion, con datos simulados</p>
        </body></html>
        """
        web.loadHTMLString(html, baseURL: nil)
        reintento?.cancel()
        let r = DispatchWorkItem { [weak self] in
            guard let s = self, !s.enDemo, !s.urls.isEmpty else { return }
            s.indice = (s.indice + 1) % s.urls.count
            s.cargar(s.urls[s.indice])
        }
        reintento = r
        DispatchQueue.main.asyncAfter(deadline: .now() + 4, execute: r)
    }

    func webView(_ webView: WKWebView, didStartProvisionalNavigation navigation: WKNavigation!) {
        tiempoAgotado?.cancel()
        guard let u = webView.url, u.scheme?.hasPrefix("http") == true else { return }
        cargando = true
        // si el PC esta apagado la conexion puede tardar mucho en fallar: se corta a los 10 s
        let t = DispatchWorkItem { [weak self] in
            guard let s = self, s.cargando else { return }
            s.cargando = false
            s.web.stopLoading()
            s.mostrarSinPC()
        }
        tiempoAgotado = t
        DispatchQueue.main.asyncAfter(deadline: .now() + 10, execute: t)
    }

    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        cargando = false
        tiempoAgotado?.cancel()
        actualizarBiometria()
        if !enDemo { rellenarCodigoQR() }
        if !enDemo, let u = webView.url, u.scheme?.hasPrefix("http") == true, u.host != "demo.panelpc.local" {
            guardarCopiaPagina(u)
        }
    }

    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        fallo(error)
    }

    func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
        fallo(error)
    }

    private func fallo(_ error: Error) {
        let e = error as NSError
        if e.domain == NSURLErrorDomain && e.code == NSURLErrorCancelled { return }
        if e.domain == "WebKitErrorDomain" && e.code == 102 { return }   // se convirtio en descarga
        cargando = false
        mostrarSinPC()
    }

    // MARK: descargas de archivos del PC
    func webView(_ webView: WKWebView, decidePolicyFor navigationResponse: WKNavigationResponse,
                 decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void) {
        var adjunto = false
        if let r = navigationResponse.response as? HTTPURLResponse,
           let cd = r.value(forHTTPHeaderField: "Content-Disposition") {
            adjunto = cd.lowercased().contains("attachment")
        }
        decisionHandler(adjunto || !navigationResponse.canShowMIMEType ? .download : .allow)
    }

    func webView(_ webView: WKWebView, navigationResponse: WKNavigationResponse, didBecome download: WKDownload) {
        download.delegate = self
    }

    func webView(_ webView: WKWebView, navigationAction: WKNavigationAction, didBecome download: WKDownload) {
        download.delegate = self
    }

    func download(_ download: WKDownload, decideDestinationUsing response: URLResponse,
                  suggestedFilename: String, completionHandler: @escaping (URL?) -> Void) {
        let carpeta = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try? FileManager.default.createDirectory(at: carpeta, withIntermediateDirectories: true)
        let destino = carpeta.appendingPathComponent(suggestedFilename)
        descargas[download] = destino
        completionHandler(destino)
    }

    func downloadDidFinish(_ download: WKDownload) {
        guard let archivo = descargas.removeValue(forKey: download) else { return }
        // se ofrece guardar o compartir el archivo (Archivos, Fotos, etc.)
        let hoja = UIActivityViewController(activityItems: [archivo], applicationActivities: nil)
        hoja.popoverPresentationController?.sourceView = view
        present(hoja, animated: true)
    }

    func download(_ download: WKDownload, didFailWithError error: Error, resumeData: Data?) {
        descargas.removeValue(forKey: download)
        avisar("No se pudo descargar el archivo")
    }

    // MARK: alert / confirm / prompt de la pagina
    func webView(_ webView: WKWebView, runJavaScriptAlertPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping () -> Void) {
        let a = UIAlertController(title: nil, message: message, preferredStyle: .alert)
        a.addAction(UIAlertAction(title: "OK", style: .default) { _ in completionHandler() })
        present(a, animated: true)
    }

    func webView(_ webView: WKWebView, runJavaScriptConfirmPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (Bool) -> Void) {
        let a = UIAlertController(title: nil, message: message, preferredStyle: .alert)
        a.addAction(UIAlertAction(title: "Cancelar", style: .cancel) { _ in completionHandler(false) })
        a.addAction(UIAlertAction(title: "OK", style: .default) { _ in completionHandler(true) })
        present(a, animated: true)
    }

    func webView(_ webView: WKWebView, runJavaScriptTextInputPanelWithPrompt prompt: String,
                 defaultText: String?, initiatedByFrame frame: WKFrameInfo,
                 completionHandler: @escaping (String?) -> Void) {
        let a = UIAlertController(title: nil, message: prompt, preferredStyle: .alert)
        a.addTextField { t in
            t.text = defaultText
            // los codigos de seguridad se escriben con teclado numerico y sin mostrarse
            let p = prompt.lowercased()
            if p.contains("codigo") || p.contains("código") || p.contains("pin") {
                t.keyboardType = .numberPad
                t.isSecureTextEntry = true
            }
        }
        a.addAction(UIAlertAction(title: "Cancelar", style: .cancel) { _ in completionHandler(nil) })
        a.addAction(UIAlertAction(title: "OK", style: .default) { _ in completionHandler(a.textFields?.first?.text) })
        present(a, animated: true)
    }

    // MARK: ordenes que llegan de la pagina
    func userContentController(_ userContentController: WKUserContentController, didReceive message: WKScriptMessage) {
        guard let d = message.body as? [String: Any], let accion = d["a"] as? String else { return }
        let dato = d["d"]
        switch accion {
        case "hablar": voz.hablar()
        case "parar": voz.parar()
        case "decir": voz.decir(dato as? String ?? "")
        case "callar": voz.callar()
        case "cambiarPC": pedirDirecciones(obligatorio: false)
        case "escanearQR": escanearQR(volver: false)
        case "entrarDemo": entrarDemo()
        case "salirDemo": salirDemo()
        case "vibrar": vibrar((dato as? NSNumber)?.intValue ?? 30)
        case "huellaBorrar":
            Biometria.borrar()
            actualizarBiometria()
        case "huellaGuardar":
            Biometria.guardar(dato as? String ?? "") { error in
                self.actualizarBiometria()
                if let e = error {
                    self.js("huellaFallo(" + Voz.comillas(e) + ", false)")
                } else {
                    self.js("huellaGuardadoOk()")
                }
            }
        case "huellaEntrar":
            Biometria.leer { r in
                self.actualizarBiometria()
                switch r {
                case .ok(let codigo): self.js("huellaOk(" + Voz.comillas(codigo) + ")")
                case .cancelado: self.js("huellaFallo('', false)")
                case .invalido(let m): self.js("huellaFallo(" + Voz.comillas(m) + ", true)")
                }
            }
        default:
            break
        }
    }

    /// La pagina pregunta de forma inmediata si hay biometria; se le deja el dato preparado.
    private func actualizarBiometria() {
        js("window.__panelEstado && __panelEstado(\(Biometria.disponible()), \(Biometria.tiene()))")
    }

    private func vibrar(_ ms: Int) {
        if ms >= 300 {
            UINotificationFeedbackGenerator().notificationOccurred(.warning)
            return
        }
        let estilo: UIImpactFeedbackGenerator.FeedbackStyle = ms < 20 ? .light : (ms < 60 ? .medium : .heavy)
        UIImpactFeedbackGenerator(style: estilo).impactOccurred()
    }

    // Objeto PanelAndroid para la pagina. Las funciones que devuelven algo usan el ultimo
    // dato que envio la app; las demas mandan la orden a Swift.
    private static func puenteJS(hd: Bool, ht: Bool) -> String {
        return """
    (function () {
      var est = { hd: \(hd), ht: \(ht) };
      function m(a, d) {
        try { window.webkit.messageHandlers.panel.postMessage({ a: a, d: (d === undefined ? null : d) }); } catch (e) {}
      }
      window.PanelAndroid = {
        hablar: function () { m('hablar'); },
        parar: function () { m('parar'); },
        decir: function (t) { m('decir', String(t)); },
        callar: function () { m('callar'); },
        cambiarPC: function () { m('cambiarPC'); },
        escanearQR: function () { m('escanearQR'); },
        entrarDemo: function () { m('entrarDemo'); },
        salirDemo: function () { m('salirDemo'); },
        huellaDisponible: function () { return est.hd; },
        huellaTiene: function () { return est.ht; },
        huellaBorrar: function () { est.ht = false; m('huellaBorrar'); },
        huellaGuardar: function (c) { m('huellaGuardar', String(c)); },
        huellaEntrar: function () { m('huellaEntrar'); },
        vibrar: function (ms) { m('vibrar', ms | 0); }
      };
      window.__panelEstado = function (hd, ht) { est.hd = !!hd; est.ht = !!ht; };
    })();
    """
    }
}

/// Evita que la pagina mantenga viva la pantalla para siempre (WKUserContentController la retiene).
private final class PuenteDebil: NSObject, WKScriptMessageHandler {
    weak var destino: WKScriptMessageHandler?
    init(_ d: WKScriptMessageHandler) { destino = d }
    func userContentController(_ c: WKUserContentController, didReceive m: WKScriptMessage) {
        destino?.userContentController(c, didReceive: m)
    }
}

/// Pantalla de camara que lee un codigo QR y lo devuelve.
final class EscanerQR: UIViewController, AVCaptureMetadataOutputObjectsDelegate {
    var alLeer: ((String) -> Void)?
    var alCancelar: (() -> Void)?
    private let sesion = AVCaptureSession()
    private var capa: AVCaptureVideoPreviewLayer?
    private var leido = false

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .black
        if let disp = AVCaptureDevice.default(for: .video),
           let entrada = try? AVCaptureDeviceInput(device: disp), sesion.canAddInput(entrada) {
            sesion.addInput(entrada)
            let salida = AVCaptureMetadataOutput()
            if sesion.canAddOutput(salida) {
                sesion.addOutput(salida)
                salida.setMetadataObjectsDelegate(self, queue: .main)
                if salida.availableMetadataObjectTypes.contains(.qr) { salida.metadataObjectTypes = [.qr] }
            }
            let c = AVCaptureVideoPreviewLayer(session: sesion)
            c.videoGravity = .resizeAspectFill
            view.layer.addSublayer(c)
            capa = c
        }
        let marco = UIView()
        marco.layer.borderColor = UIColor.white.withAlphaComponent(0.9).cgColor
        marco.layer.borderWidth = 3
        marco.layer.cornerRadius = 22
        marco.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(marco)
        let texto = UILabel()
        texto.text = "Apunta al codigo QR que muestra HocicoOS en tu ordenador"
        texto.textColor = .white
        texto.font = .systemFont(ofSize: 17, weight: .semibold)
        texto.numberOfLines = 0
        texto.textAlignment = .center
        texto.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(texto)
        let cancelar = UIButton(type: .system)
        cancelar.setTitle("Cancelar", for: .normal)
        cancelar.titleLabel?.font = .systemFont(ofSize: 18, weight: .semibold)
        cancelar.setTitleColor(.white, for: .normal)
        cancelar.backgroundColor = UIColor.white.withAlphaComponent(0.18)
        cancelar.layer.cornerRadius = 14
        cancelar.addTarget(self, action: #selector(cerrar), for: .touchUpInside)
        cancelar.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(cancelar)
        NSLayoutConstraint.activate([
            marco.centerXAnchor.constraint(equalTo: view.centerXAnchor),
            marco.centerYAnchor.constraint(equalTo: view.centerYAnchor),
            marco.widthAnchor.constraint(equalToConstant: 250),
            marco.heightAnchor.constraint(equalToConstant: 250),
            texto.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 30),
            texto.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -30),
            texto.bottomAnchor.constraint(equalTo: marco.topAnchor, constant: -28),
            cancelar.centerXAnchor.constraint(equalTo: view.centerXAnchor),
            cancelar.bottomAnchor.constraint(equalTo: view.safeAreaLayoutGuide.bottomAnchor, constant: -24),
            cancelar.widthAnchor.constraint(equalToConstant: 180),
            cancelar.heightAnchor.constraint(equalToConstant: 50),
        ])
    }

    override func viewDidLayoutSubviews() {
        super.viewDidLayoutSubviews()
        capa?.frame = view.bounds
    }

    override func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        let s = sesion
        DispatchQueue.global(qos: .userInitiated).async { if !s.isRunning { s.startRunning() } }
    }

    override func viewWillDisappear(_ animated: Bool) {
        super.viewWillDisappear(animated)
        let s = sesion
        DispatchQueue.global(qos: .userInitiated).async { if s.isRunning { s.stopRunning() } }
    }

    func metadataOutput(_ output: AVCaptureMetadataOutput, didOutput objetos: [AVMetadataObject], from connection: AVCaptureConnection) {
        guard !leido, let o = objetos.first as? AVMetadataMachineReadableCodeObject, let t = o.stringValue else { return }
        leido = true
        UINotificationFeedbackGenerator().notificationOccurred(.success)
        dismiss(animated: true) { [alLeer] in alLeer?(t) }
    }

    @objc private func cerrar() {
        dismiss(animated: true) { [alCancelar] in alCancelar?() }
    }
}
