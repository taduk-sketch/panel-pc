import AVFoundation
import Speech

// Ordenes por voz (reconocimiento en espanol) y respuestas habladas, como en Android.
final class Voz: NSObject {
    /// Llama a las funciones de la pagina: vozListo(), vozParcial(t), vozResultado(t), vozError(m)
    var js: ((String) -> Void)?

    private let reconocedor = SFSpeechRecognizer(locale: Locale(identifier: "es-ES"))
    private let motor = AVAudioEngine()
    private var peticion: SFSpeechAudioBufferRecognitionRequest?
    private var tarea: SFSpeechRecognitionTask?
    private var ultimo = ""
    private var silencio: Timer?
    private(set) var escuchando = false

    private let sintetizador = AVSpeechSynthesizer()

    // MARK: escuchar
    func hablar() {
        callar()
        SFSpeechRecognizer.requestAuthorization { estado in
            DispatchQueue.main.async {
                guard estado == .authorized else {
                    self.js?("vozError('Sin permiso de reconocimiento de voz')")
                    return
                }
                AVAudioSession.sharedInstance().requestRecordPermission { ok in
                    DispatchQueue.main.async {
                        if ok {
                            self.empezar()
                        } else {
                            self.js?("vozError('Sin permiso de micrófono')")
                        }
                    }
                }
            }
        }
    }

    private func empezar() {
        parar()
        guard let rec = reconocedor, rec.isAvailable else {
            js?("vozError('Este móvil no tiene reconocimiento de voz')")
            return
        }
        do {
            let sesion = AVAudioSession.sharedInstance()
            try sesion.setCategory(.playAndRecord, mode: .measurement, options: [.defaultToSpeaker, .duckOthers])
            try sesion.setActive(true, options: .notifyOthersOnDeactivation)

            let p = SFSpeechAudioBufferRecognitionRequest()
            p.shouldReportPartialResults = true
            peticion = p
            ultimo = ""

            let entrada = motor.inputNode
            let formato = entrada.outputFormat(forBus: 0)
            entrada.removeTap(onBus: 0)
            entrada.installTap(onBus: 0, bufferSize: 1024, format: formato) { buffer, _ in
                self.peticion?.append(buffer)
            }
            motor.prepare()
            try motor.start()
            escuchando = true
            js?("vozListo()")

            tarea = rec.recognitionTask(with: p) { resultado, error in
                DispatchQueue.main.async {
                    guard self.escuchando else { return }
                    if let r = resultado {
                        let t = r.bestTranscription.formattedString
                        if !t.isEmpty && t != self.ultimo {
                            self.ultimo = t
                            self.js?("vozParcial(" + Voz.comillas(t) + ")")
                            self.esperarSilencio()
                        }
                        if r.isFinal { self.terminar() }
                    } else if error != nil {
                        self.terminar()
                    }
                }
            }
        } catch {
            parar()
            js?("vozError('Error del micrófono')")
        }
    }

    /// Cuando dejas de hablar 1,5 s se da la frase por terminada.
    private func esperarSilencio() {
        silencio?.invalidate()
        silencio = Timer.scheduledTimer(withTimeInterval: 1.5, repeats: false) { _ in
            self.terminar()
        }
    }

    private func terminar() {
        guard escuchando else { return }
        let t = ultimo
        parar()
        if t.isEmpty {
            js?("vozError('No te he entendido')")
        } else {
            js?("vozResultado(" + Voz.comillas(t) + ")")
        }
    }

    func parar() {
        escuchando = false
        silencio?.invalidate()
        silencio = nil
        if motor.isRunning { motor.stop() }
        motor.inputNode.removeTap(onBus: 0)
        peticion?.endAudio()
        tarea?.cancel()
        peticion = nil
        tarea = nil
        try? AVAudioSession.sharedInstance().setActive(false, options: .notifyOthersOnDeactivation)
    }

    // MARK: hablar
    func decir(_ texto: String) {
        do {
            let sesion = AVAudioSession.sharedInstance()
            try sesion.setCategory(.playback, mode: .spokenAudio, options: [.duckOthers])
            try sesion.setActive(true)
        } catch {}
        sintetizador.stopSpeaking(at: .immediate)
        let u = AVSpeechUtterance(string: texto)
        u.voice = AVSpeechSynthesisVoice(language: "es-ES")
        sintetizador.speak(u)
    }

    func callar() {
        sintetizador.stopSpeaking(at: .immediate)
    }

    static func comillas(_ t: String) -> String {
        if let d = try? JSONSerialization.data(withJSONObject: [t]),
           let s = String(data: d, encoding: .utf8) {
            return String(s.dropFirst().dropLast())   // ["texto"] -> "texto"
        }
        return "\"\""
    }
}
