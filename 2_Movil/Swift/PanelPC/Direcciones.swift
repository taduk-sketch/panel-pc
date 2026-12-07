import Foundation

// Direcciones del PC guardadas en el movil (la primera es la principal), igual que en Android.
enum Direcciones {
    private static let clave = "urls"

    static func cargar() -> [String] {
        let t = UserDefaults.standard.string(forKey: clave) ?? ""
        return t.split(separator: "\n").map { $0.trimmingCharacters(in: .whitespaces) }.filter { !$0.isEmpty }
    }

    static func guardar(_ lista: [String]) {
        UserDefaults.standard.set(lista.joined(separator: "\n"), forKey: clave)
    }

    /// "100.64.1.2" -> "http://100.64.1.2:5000". Devuelve nil si no es valida.
    static func normalizar(_ texto: String) -> String? {
        var s = texto.trimmingCharacters(in: .whitespacesAndNewlines)
        for p in ["http://", "https://"] where s.lowercased().hasPrefix(p) {
            s = String(s.dropFirst(p.count))
        }
        while s.hasSuffix("/") { s.removeLast() }
        let patron = "^[A-Za-z0-9.-]+(:[0-9]{1,5})?$"
        guard s.range(of: patron, options: .regularExpression) != nil else { return nil }
        return s.contains(":") ? "http://" + s : "http://" + s + ":5000"
    }

    static func mostrar(_ url: String) -> String {
        var s = url
        if s.hasPrefix("http://") { s = String(s.dropFirst(7)) }
        if s.hasSuffix(":5000") { s = String(s.dropLast(5)) }
        return s
    }
}
