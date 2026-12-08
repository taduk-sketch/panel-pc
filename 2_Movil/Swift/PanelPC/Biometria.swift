import Foundation
import LocalAuthentication
import Security

// Entrar con la cara o la huella del telefono: el codigo se guarda en el llavero, protegido
// para que solo se pueda leer despues de reconocer al dueno (y se invalida si cambian sus datos).
enum Biometria {
    private static let servicio = "panelpc.codigo"
    private static let cuenta = "panel"
    private static let marca = "hp"

    static func disponible() -> Bool {
        let ctx = LAContext()
        var error: NSError?
        return ctx.canEvaluatePolicy(.deviceOwnerAuthenticationWithBiometrics, error: &error)
    }

    static func nombre() -> String {
        let ctx = LAContext()
        _ = ctx.canEvaluatePolicy(.deviceOwnerAuthenticationWithBiometrics, error: nil)
        switch ctx.biometryType {
        case .faceID: return "Face ID"
        case .touchID: return "Touch ID"
        default: return "la biometria"
        }
    }

    static func tiene() -> Bool {
        return UserDefaults.standard.bool(forKey: marca)
    }

    static func borrar() {
        let q: [String: Any] = [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: servicio,
            kSecAttrAccount as String: cuenta,
        ]
        SecItemDelete(q as CFDictionary)
        UserDefaults.standard.removeObject(forKey: marca)
    }

    /// Pide la cara o la huella y guarda el codigo. alTerminar(nil) si todo va bien, o el mensaje de error.
    static func guardar(_ codigo: String, alTerminar: @escaping (String?) -> Void) {
        borrar()
        let ctx = LAContext()
        ctx.localizedCancelTitle = "Usar codigo"
        ctx.evaluatePolicy(.deviceOwnerAuthenticationWithBiometrics,
                           localizedReason: "Activar la entrada con \(nombre())") { ok, error in
            DispatchQueue.main.async {
                guard ok else {
                    alTerminar(mensaje(error))
                    return
                }
                guard let control = SecAccessControlCreateWithFlags(
                    nil, kSecAttrAccessibleWhenPasscodeSetThisDeviceOnly, .biometryCurrentSet, nil),
                      let datos = codigo.data(using: .utf8) else {
                    alTerminar("No se pudo activar")
                    return
                }
                let q: [String: Any] = [
                    kSecClass as String: kSecClassGenericPassword,
                    kSecAttrService as String: servicio,
                    kSecAttrAccount as String: cuenta,
                    kSecAttrAccessControl as String: control,
                    kSecValueData as String: datos,
                ]
                if SecItemAdd(q as CFDictionary, nil) == errSecSuccess {
                    UserDefaults.standard.set(true, forKey: marca)
                    alTerminar(nil)
                } else {
                    borrar()
                    alTerminar("No se pudo activar")
                }
            }
        }
    }

    enum Resultado {
        case ok(String)
        case cancelado
        case invalido(String)   // hay que volver a escribir el codigo y olvidar lo guardado
    }

    /// Pide la cara o la huella y devuelve el codigo guardado.
    static func leer(alTerminar: @escaping (Resultado) -> Void) {
        let ctx = LAContext()
        ctx.localizedCancelTitle = "Usar codigo"
        ctx.localizedReason = "Entrar en HocicoOS"
        let q: [String: Any] = [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: servicio,
            kSecAttrAccount as String: cuenta,
            kSecReturnData as String: true,
            kSecMatchLimit as String: kSecMatchLimitOne,
            kSecUseAuthenticationContext as String: ctx,
        ]
        DispatchQueue.global(qos: .userInitiated).async {
            var dato: CFTypeRef?
            let r = SecItemCopyMatching(q as CFDictionary, &dato)
            DispatchQueue.main.async {
                switch r {
                case errSecSuccess:
                    if let d = dato as? Data, let t = String(data: d, encoding: .utf8) {
                        alTerminar(.ok(t))
                    } else {
                        borrar()
                        alTerminar(.invalido("Escribe tu codigo"))
                    }
                case errSecUserCanceled:
                    alTerminar(.cancelado)
                case errSecItemNotFound:
                    // si cambian las caras o huellas guardadas en el telefono, el codigo se borra solo
                    borrar()
                    alTerminar(.invalido("Escribe tu codigo"))
                default:
                    alTerminar(.cancelado)
                }
            }
        }
    }

    private static func mensaje(_ error: Error?) -> String {
        guard let e = error as? LAError else { return "No se pudo usar \(nombre())" }
        switch e.code {
        case .userCancel, .appCancel, .systemCancel, .userFallback:
            return ""
        case .biometryNotEnrolled:
            return "Configura \(nombre()) en los ajustes del telefono"
        case .biometryLockout:
            return "\(nombre()) esta bloqueado. Usa tu codigo"
        default:
            return "No se pudo usar \(nombre())"
        }
    }
}
