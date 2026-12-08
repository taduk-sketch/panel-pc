# Ventana de escritorio de HocicoOS para Mac: el panel con el mismo aspecto que en el movil,
# en una ventana propia. Arrastra archivos encima para mandarlos al ordenador, y lo que
# bajes se guarda en Descargas. Sirve para este Mac o para cualquier otro ordenador con
# HocicoOS (por ejemplo tu PC con Windows a traves de Tailscale).
import json
import os
import re
import threading
import urllib.parse
import urllib.request

import objc
from AppKit import (NSAlert, NSApplication, NSApplicationActivationPolicyRegular, NSBackingStoreBuffered,
                    NSMakeRect, NSMenu, NSMenuItem, NSOpenPanel, NSTextField, NSWindow, NSWorkspace,
                    NSWindowStyleMaskClosable, NSWindowStyleMaskMiniaturizable, NSWindowStyleMaskResizable,
                    NSWindowStyleMaskTitled)
from Foundation import NSURL, NSObject, NSURLRequest, NSMakeSize
from WebKit import WKUserContentController, WKUserScript, WKWebView, WKWebViewConfiguration

CONF = os.path.expanduser("~/panel/cliente.json")
DESCARGAS = os.path.expanduser("~/Downloads")
PUENTE = "hocicoEscritorio"


def _leer_conf():
    try:
        with open(CONF, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _guardar_conf(d):
    try:
        os.makedirs(os.path.dirname(CONF), exist_ok=True)
        with open(CONF, "w", encoding="utf-8") as f:
            json.dump(d, f)
    except Exception:
        pass


def _normalizar(direccion, puerto_local):
    d = (direccion or "").strip()
    if not d:
        return "http://127.0.0.1:%d" % puerto_local
    if not re.match(r"^https?://", d):
        d = "http://" + d
    p = urllib.parse.urlsplit(d)
    if not p.hostname:
        return None
    if not p.port:
        d = "%s://%s:5000" % (p.scheme, p.hostname)
    return d.rstrip("/")


def _nombre_libre(carpeta, nombre):
    nombre = os.path.basename(nombre.replace("\\", "/")) or "archivo"
    base, ext = os.path.splitext(nombre)
    ruta, i = os.path.join(carpeta, nombre), 1
    while os.path.exists(ruta):
        ruta = os.path.join(carpeta, "%s (%d)%s" % (base, i, ext))
        i += 1
    return ruta


_PROTOCOLOS = []
for _n in ("WKUIDelegate", "WKNavigationDelegate", "WKScriptMessageHandler", "NSWindowDelegate",
           "NSApplicationDelegate"):
    try:
        _PROTOCOLOS.append(objc.protocolNamed(_n))
    except Exception:
        pass


class Controlador(NSObject, protocols=_PROTOCOLOS):
    def initConPuerto_(self, puerto):
        self = objc.super(Controlador, self).init()
        if self is None:
            return None
        self.puerto = int(puerto)
        self.web = None
        self.ventana = None
        return self

    # ---------------------------------------------------------- arranque
    def applicationDidFinishLaunching_(self, _n):
        self.crearMenu()
        conf = WKWebViewConfiguration.alloc().init()
        conf.setApplicationNameForUserAgent_("HocicoOSEscritorio/1.0")
        ucc = WKUserContentController.alloc().init()
        ucc.addScriptMessageHandler_name_(self, PUENTE)
        js = "window.__HOCICO_ESCRITORIO = true;"
        ucc.addUserScript_(WKUserScript.alloc().initWithSource_injectionTime_forMainFrameOnly_(js, 0, True))
        conf.setUserContentController_(ucc)
        estilo = (NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskMiniaturizable |
                  NSWindowStyleMaskResizable)
        g = _leer_conf().get("ventana") or [200, 120, 440, 900]
        self.ventana = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            NSMakeRect(*g), estilo, NSBackingStoreBuffered, False)
        self.ventana.setTitle_("HocicoOS")
        self.ventana.setMinSize_(NSMakeSize(360, 560))
        self.ventana.setReleasedWhenClosed_(False)
        self.ventana.setDelegate_(self)
        self.web = WKWebView.alloc().initWithFrame_configuration_(self.ventana.contentView().bounds(), conf)
        self.web.setAutoresizingMask_(18)  # ancho y alto flexibles
        self.web.setUIDelegate_(self)
        self.web.setNavigationDelegate_(self)
        self.ventana.setContentView_(self.web)
        if not _leer_conf().get("ventana"):
            self.ventana.center()
        self.ventana.makeKeyAndOrderFront_(None)
        NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
        self.cargar_(None)

    def cargar_(self, _s):
        url = _normalizar(_leer_conf().get("direccion"), self.puerto)
        self.ventana.setTitle_("HocicoOS" + ("" if "127.0.0.1" in url else " — " + urllib.parse.urlsplit(url).hostname))
        self.web.loadRequest_(NSURLRequest.requestWithURL_(NSURL.URLWithString_(url)))

    def recargar_(self, _s):
        self.web.reload()

    def crearMenu(self):
        barra = NSMenu.alloc().init()

        def menu(titulo, elementos):
            item = NSMenuItem.alloc().init()
            sub = NSMenu.alloc().initWithTitle_(titulo)
            for t, accion, tecla in elementos:
                if t is None:
                    sub.addItem_(NSMenuItem.separatorItem())
                    continue
                e = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(t, accion, tecla)
                if accion and not accion.startswith(("cut:", "copy:", "paste:", "selectAll:", "undo:", "redo:",
                                                     "terminate:", "performMiniaturize:", "hide:")):
                    e.setTarget_(self)
                sub.addItem_(e)
            item.setSubmenu_(sub)
            barra.addItem_(item)

        menu("HocicoOS", [("Conectar a otro ordenador…", "pedirDireccion:", "k"),
                          ("Este Mac", "usarLocal:", "l"), (None, None, None),
                          ("Ocultar HocicoOS", "hide:", "h"), ("Salir de HocicoOS", "terminate:", "q")])
        menu("Edición", [("Deshacer", "undo:", "z"), ("Rehacer", "redo:", "Z"), (None, None, None),
                         ("Cortar", "cut:", "x"), ("Copiar", "copy:", "c"), ("Pegar", "paste:", "v"),
                         ("Seleccionar todo", "selectAll:", "a")])
        menu("Ver", [("Recargar", "recargar:", "r"), ("Abrir Descargas", "abrirDescargas:", "d")])
        menu("Ventana", [("Minimizar", "performMiniaturize:", "m")])
        NSApplication.sharedApplication().setMainMenu_(barra)

    def applicationShouldTerminateAfterLastWindowClosed_(self, _a):
        return True

    def windowWillClose_(self, _n):
        f = self.ventana.frame()
        conf = _leer_conf()
        conf["ventana"] = [f.origin.x, f.origin.y, f.size.width, f.size.height]
        _guardar_conf(conf)

    # ---------------------------------------------------------- direccion
    def pedirDireccion_(self, _s):
        a = NSAlert.alloc().init()
        a.setMessageText_("Conectar a otro ordenador")
        a.setInformativeText_("Escribe la direccion del ordenador con HocicoOS (la de Tailscale, por ejemplo "
                              "100.64.0.7:5000). Dejalo vacio para usar este Mac.")
        campo = NSTextField.alloc().initWithFrame_(NSMakeRect(0, 0, 280, 24))
        actual = _leer_conf().get("direccion") or ""
        campo.setStringValue_(actual)
        a.setAccessoryView_(campo)
        a.addButtonWithTitle_("Conectar")
        a.addButtonWithTitle_("Cancelar")
        a.window().setInitialFirstResponder_(campo)
        if a.runModal() != 1000:
            return
        texto = str(campo.stringValue() or "").strip()
        if texto and _normalizar(texto, self.puerto) is None:
            self.alerta("Direccion no valida.")
            return
        conf = _leer_conf()
        conf["direccion"] = texto
        _guardar_conf(conf)
        self.cargar_(None)

    def usarLocal_(self, _s):
        conf = _leer_conf()
        conf["direccion"] = ""
        _guardar_conf(conf)
        self.cargar_(None)

    def abrirDescargas_(self, _s):
        NSWorkspace.sharedWorkspace().openURL_(NSURL.fileURLWithPath_(DESCARGAS))

    def alerta(self, texto):
        a = NSAlert.alloc().init()
        a.setMessageText_("HocicoOS")
        a.setInformativeText_(texto)
        a.runModal()

    # ---------------------------------------------------------- dialogos de la pagina
    def webView_runJavaScriptAlertPanelWithMessage_initiatedByFrame_completionHandler_(self, w, msg, fr, listo):
        self.alerta(str(msg))
        listo()

    def webView_runJavaScriptConfirmPanelWithMessage_initiatedByFrame_completionHandler_(self, w, msg, fr, listo):
        a = NSAlert.alloc().init()
        a.setMessageText_("HocicoOS")
        a.setInformativeText_(str(msg))
        a.addButtonWithTitle_("Aceptar")
        a.addButtonWithTitle_("Cancelar")
        listo(a.runModal() == 1000)

    def webView_runJavaScriptTextInputPanelWithPrompt_defaultText_initiatedByFrame_completionHandler_(
            self, w, msg, defecto, fr, listo):
        a = NSAlert.alloc().init()
        a.setMessageText_("HocicoOS")
        a.setInformativeText_(str(msg))
        campo = NSTextField.alloc().initWithFrame_(NSMakeRect(0, 0, 260, 24))
        campo.setStringValue_(defecto or "")
        a.setAccessoryView_(campo)
        a.addButtonWithTitle_("Aceptar")
        a.addButtonWithTitle_("Cancelar")
        a.window().setInitialFirstResponder_(campo)
        listo(str(campo.stringValue()) if a.runModal() == 1000 else None)

    def webView_runOpenPanelWithParameters_initiatedByFrame_completionHandler_(self, w, params, fr, listo):
        p = NSOpenPanel.openPanel()
        p.setCanChooseFiles_(True)
        p.setCanChooseDirectories_(False)
        p.setAllowsMultipleSelection_(bool(params.allowsMultipleSelection()))
        listo(p.URLs() if p.runModal() == 1 else None)

    def webView_createWebViewWithConfiguration_forNavigationAction_windowFeatures_(self, w, c, accion, f):
        # Enlaces que abren ventana nueva: al navegador del Mac.
        url = accion.request().URL()
        if url is not None:
            NSWorkspace.sharedWorkspace().openURL_(url)
        return None

    # ---------------------------------------------------------- puente con la pagina
    def userContentController_didReceiveScriptMessage_(self, ucc, mensaje):
        try:
            datos = dict(mensaje.body())
        except Exception:
            return
        if datos.get("accion") == "descargar":
            url, nombre = str(datos.get("url") or ""), str(datos.get("nombre") or "archivo")
            base = _normalizar(_leer_conf().get("direccion"), self.puerto)
            if not url.startswith(base + "/api/descargar?"):
                return
            threading.Thread(target=self._bajar, args=(url, nombre), daemon=True).start()

    def _bajar(self, url, nombre):
        try:
            os.makedirs(DESCARGAS, exist_ok=True)
            destino = _nombre_libre(DESCARGAS, nombre)
            with urllib.request.urlopen(url, timeout=30) as r, open(destino + ".descargando", "wb") as f:
                while True:
                    trozo = r.read(1 << 20)
                    if not trozo:
                        break
                    f.write(trozo)
            os.replace(destino + ".descargando", destino)
            texto = "Guardado en Descargas: " + os.path.basename(destino)
        except Exception:
            texto = "No se pudo bajar el archivo"
        js = "window.aviso && aviso(%s)" % json.dumps(texto)
        self.performSelectorOnMainThread_withObject_waitUntilDone_("ejecutarJS:", js, False)

    def ejecutarJS_(self, js):
        self.web.evaluateJavaScript_completionHandler_(js, None)


def abrir(puerto=5000):
    app = NSApplication.sharedApplication()
    app.setActivationPolicy_(NSApplicationActivationPolicyRegular)
    ctl = Controlador.alloc().initConPuerto_(puerto)
    app.setDelegate_(ctl)
    app.run()
    return 0
