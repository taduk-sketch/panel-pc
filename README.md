# HocicoOS

Monitoriza y controla tu **PC con Windows o tu Mac desde el móvil (Android o iPhone)**: temperaturas, procesos, volumen, apagado programado, ratón y teclado remotos, archivos, portapapeles y control por voz. Gratis, sin nubes de terceros y sin servicios de pago: todo corre en tu propio ordenador.

> Proyecto personal y de código abierto. No está afiliado a ninguna empresa.

## Qué hace

- **Monitor**: CPU, GPU (NVIDIA; en Mac se oculta), RAM, VRAM, disco y red, con gráficas e historial guardado en el PC. En Mac muestra también batería, temperatura y vatios cuando el equipo los expone. Alertas por temperatura y uso.
- **Procesos**: lista con buscador y colores por consumo; cerrar procesos con PIN.
- **Control**: volumen real, música, abrir programas, bloquear/suspender/reiniciar/apagar (con PIN y cuenta atrás), **apagado programado**, botones propios (secuencias de acciones).
- **Remoto**: ver la pantalla, ratón, teclado, atajos.
- **Modo mando**: pantallas grandes para manejar las apps sin mirar el ordenador. **YouTube** con buscador (tocas un vídeo y se pone en el PC a pantalla completa), **Netflix**, **Spotify** (lo que suena, con portada), **Discord** (micrófono y sonido), **Steam** (tus juegos con portada) y **vista de app** para ver solo la ventana de WhatsApp, Tidal o cualquier programa. Arriba salen *Tus apps*, las que más usas.
- **Herramientas**: portapapeles compartido y transferencia de archivos móvil ⇄ PC. Arrastra archivos sobre el panel (o pégalos con Ctrl/Cmd+V) para mandarlos al PC.
- **Refrigeración**: control de ventiladores, **Turbo enfriar** y guardián térmico. En Mac, activa una vez el control desde *HocicoOS → Más opciones → Activar control de ventiladores*. En Windows usa LibreHardwareMonitor y el modo de energía del sistema.
- **Iluminación RGB**: color, brillo, efectos y perfiles de OpenRGB para las luces del PC; apágalas o haz que sigan la temperatura de la CPU. Por voz: "pon las luces en rojo", "apaga las luces", "luces arcoíris" o "luces según la temperatura".
- **Modo demo**: prueba la app con datos inventados, sin tocar ningún PC (también sin conexión desde el móvil).
- **Voz**: "sube el volumen", "abre Steam", "apaga el PC en 30 minutos"… Las acciones peligrosas piden confirmación y PIN.
- **Seguridad**: PIN cifrado, bloqueo tras 5 fallos, **pantalla de bloqueo con PIN** (bloqueo automático configurable), **huella dactilar** en el móvil (con el PIN como respaldo), todas las rutas exigen sesión, **código de emparejamiento** para crear el primer PIN, el servidor rechaza conexiones que no vengan de este PC, Tailscale o la red local, y **registro de actividad**.
- **Temas**: 13 temas, entre ellos dos pensados para pantallas OLED (negro absoluto y antracita) y varios de estilo gaming con formas y bordes propios. En iPhone/iPad hay además dos temas nativos (claro y oscuro) con el estilo de Ajustes.
- **Personalización**: nombre del panel, color de acento, tamaño del texto, vibración al tocar con intensidad ajustable, velocidad de actualización y ahorro de batería (no consulta datos con la pantalla apagada).
- **Idiomas**: español, lituano, inglés, chino, polaco, ucraniano, turco, alemán, francés y rumano. Se elige al iniciar y puede cambiarse desde el menú.
- **Panel de escritorio**: una ventana con el mismo aspecto que en el móvil. En Mac, *Abrir panel*; en Windows, los accesos *Panel de escritorio HocicoOS* y *HocicoOS en otro ordenador*. Lo que descargues se guarda en el ordenador y no hace falta tener el móvil conectado.

## Cómo funciona

```
 Móvil (app Android o iPhone = WebView)  ──Tailscale (cifrado)──►  PC con Windows o Mac (servidor Python/Flask, puerto 5000)
```

El PC ejecuta un pequeño servidor (`app.py`). La app del móvil es una ventana a ese servidor. La conexión va por [Tailscale](https://tailscale.com) (VPN privada gratuita), de modo que **nada se abre a Internet**.

## Instalación en el PC (un clic)

Requisitos: Windows 10/11 y conexión a Internet. (¿Tienes un Mac? Mira la sección siguiente.)

1. Ve a [**Releases**](https://github.com/taduk-sketch/panel-pc/releases/latest) y descarga **`PanelPC_Instalador.exe`** (y el `.apk` para el móvil).
2. Doble clic en `PanelPC_Instalador.exe`. Si Windows muestra "Windows protegió su PC", pulsa *Más información* → *Ejecutar de todos modos* (el programa no está firmado digitalmente; el código completo está en este repositorio).
3. Acepta el aviso de administrador cuando salga (una sola vez: sirve para instalar Tailscale y abrir el cortafuegos solo para Tailscale).
4. Abre Tailscale (icono junto al reloj) e inicia sesión. Al terminar verás la comprobación de todo, la **dirección** del PC (empieza por `100.`) y el **código de emparejamiento**.

No hace falta Python ni nada más. El instalador copia el programa, crea accesos directos y te ofrece arrancar con Windows. Usa *Panel de escritorio HocicoOS* para abrir el panel en su propia ventana, con el aspecto del móvil.

**Desinstalar con un clic:** menú Inicio → *Desinstalar HocicoOS* (o Configuración → Aplicaciones, o volver a abrir el instalador y elegir *No*). Quita el programa, los accesos, el arranque automático, las reglas del cortafuegos y tu configuración; Tailscale solo si lo pides. Los archivos recibidos (`PanelPC_Archivos`) no se tocan.

### Otras formas de instalar (opcional)

- **Con Python (sin el .exe):** descarga el repositorio (*Code → Download ZIP*), descomprímelo y haz doble clic en `INSTALAR_PANEL_PC.bat` (sin administrador). Para actualizar: `1_PC/Instalar_o_Actualizar_Panel.bat`.
- **Crear tú mismo el instalador** (si modificas el código): `1_PC/Crear_INSTALADOR.bat` (necesita Python una sola vez) genera `PanelPC_Instalador.exe` en la carpeta `Paquete_Usuario`.

Notas:
- Los datos se guardan en `%USERPROFILE%\panel`, la misma carpeta con cualquiera de los métodos, así que no pierdes tu PIN ni tus botones al cambiar de uno a otro.
- `PanelPC.exe` (el programa instalado) arranca el panel si no está encendido y, si ya lo está, lo comprueba. Opciones: `--abrir`, `--parar`, `--autoinicio`, `--sin-autoinicio`, `--desinstalar`.
- Al no estar firmado, tu antivirus puede avisar de "editor desconocido". Es normal en programas pequeños y gratuitos.

## Instalación en un Mac (un clic)

Requisitos: macOS 11 o más nuevo y conexión a Internet. Probado en un Mac con Intel; en los Mac con chip de Apple (M1, M2…) funciona con Rosetta, que macOS instala solo si hace falta.

1. Ve a [**Releases**](https://github.com/taduk-sketch/panel-pc/releases/latest) y descarga **`PanelPC_Mac.dmg`** (y el `.apk` para el móvil).
2. Abre el `.dmg` y haz doble clic en **HocicoOS**.
3. La app está firmada con un certificado de desarrollo, pero no está notarizada por Apple. Si macOS no puede comprobarla, ve a **Ajustes del Sistema → Privacidad y seguridad**, baja hasta el final y pulsa **Abrir igualmente**. Vuelve a abrir HocicoOS. Solo pasa la primera vez.
4. Sigue los pasos. La app:
   - se copia sola a **Aplicaciones**;
   - deja el panel funcionando en segundo plano (y te ofrece arrancarlo al encender el Mac);
   - te lleva a los ajustes para activar **Accesibilidad** y **Grabación de pantalla** (ratón, teclado y ver la pantalla);
   - si el puerto 5000 está ocupado por el **Receptor AirPlay**, te dice cómo desactivarlo;
   - si falta **Tailscale**, abre la App Store para instalarlo;
   - al final muestra la comprobación de todo, la **dirección** (empieza por `100.`) y el **código de emparejamiento**.

**Ver el estado, abrir el panel o desinstalar con un clic:** abre *HocicoOS* desde Aplicaciones. Elige *Abrir panel* para mostrar el dashboard en el navegador de este Mac. Con *Desinstalar…* se quita la app, el arranque automático y tu configuración (`~/panel`). Tailscale no se toca. Los archivos recibidos (`PanelPC_Archivos`) tampoco.

Notas para Mac:
- Por seguridad, en Mac el panel **solo acepta conexiones de Tailscale** y del propio Mac (en Windows lo hace el cortafuegos).
- Sin NVIDIA no hay datos de GPU, y macOS no deja leer la temperatura de la CPU sin permisos de administrador: esas tarjetas se ocultan. La batería, la temperatura y los vatios se muestran cuando el Mac los expone.
- Para mover los ventiladores del Mac, activa una vez el control desde *HocicoOS → Más opciones → Activar control de ventiladores* (pide la contraseña del Mac).
- Si actualizas a una versión nueva, puede que macOS vuelva a pedir los permisos de Accesibilidad y Grabación de pantalla.
- **Para desarrolladores:** `1_PC/Iniciar_Panel_Mac.command` arranca el panel con Python (Terminal). `1_PC/Crear_INSTALADOR_Mac.command` crea el `.dmg` en `Paquete_Usuario`.

## Instalación en el móvil

1. Instala **Tailscale** en el móvil e inicia sesión con **la misma cuenta** que en el PC.
2. Instala la app (APK de la sección *Releases*, o compílala: ver `2_Movil/LEEME_Movil.txt`).
3. Al abrirla, escribe la dirección del PC. Después crea tu PIN: la app te pedirá un **código de emparejamiento** de 6 cifras que ves en el PC (ventana de `PanelPC.exe`, o al final del instalador). En el PC también puedes usar **Vincular un móvil (código QR)** y escanear el QR desde el móvil para no escribir nada.
4. Si tu móvil tiene huella, la app te ofrece usarla en lugar del PIN. Cada 7 días (configurable) vuelve a pedir el PIN.

### iPhone

La app del iPhone está en `2_Movil/Swift` y hace lo mismo que la de Android (Face ID en lugar de huella, voz en español, descargas). Apple no deja instalar apps fuera de su tienda sin pasar por Xcode, así que de momento se instala así:

1. En un Mac, instala **Xcode** (gratis) y abre `2_Movil/Swift/Abrir_en_Xcode.command`.
2. En *Signing & Capabilities*, elige tu cuenta de Apple como *Team* y cambia el *Bundle Identifier* por uno tuyo.
3. Conecta el iPhone por cable, activa **Ajustes → Privacidad y seguridad → Modo desarrollador** y pulsa ▶ en Xcode.
4. En el iPhone: **Ajustes → General → VPN y gestión de dispositivos** → confía en tu cuenta.
5. Instala **Tailscale** en el iPhone con la misma cuenta y escribe la dirección del PC en la app.

Con una cuenta de Apple gratuita la app caduca a los 7 días: vuelve a pulsar ▶ en Xcode para renovarla.

## Seguridad: léelo

Este programa **controla tu ordenador** (ratón, teclado, apagado, archivos, pantalla). Úsalo con cabeza:

- Usa un **PIN fuerte** (6 dígitos o más, no una fecha).
- **No abras el puerto 5000 en tu router.** Usa Tailscale.
- El instalador deja el cortafuegos permitiendo solo Tailscale. Detalles en `3_Seguridad/Seguridad_Notas.txt`.
- El tráfico del panel es HTTP; lo cifra Tailscale. Por eso no se recomienda permitir la red local.
- Revisa el **registro de actividad** en el menú (☰ → Seguridad).
- El panel debe correr **sin permisos de administrador**.
- Si encuentras un fallo de seguridad, abre un *issue* sin detalles explotables o contacta en privado.

## Estructura

| Carpeta | Contenido |
|---|---|
| `INSTALAR_PANEL_PC.bat` | Instalador de un clic |
| `1_PC/` | Servidor (`app.py`), scripts de Windows y de Mac (`sistema_mac.py`, `panel_mac.py`) |
| `2_Movil/` | Código de la app Android (Kotlin), de la app del iPhone (`Swift/`) e iconos |
| `3_Seguridad/` | Script del cortafuegos y notas |
| `4_Notas/` | Manual de uso y guía para reinstalar |

## Limitaciones conocidas

- En el ordenador, Windows o macOS; en el móvil, Android o iPhone (este último instalándolo con Xcode).
- Temperatura/vatios de CPU requieren [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor) (opcional). GPU: NVIDIA (`nvidia-smi`).
- La iluminación RGB necesita [OpenRGB](https://openrgb.org) abierto: en OpenRGB 1.0 el servidor ya va encendido (*Settings > Server*, 127.0.0.1:6742); en versiones anteriores, pestaña *SDK Server > Start Server*. Mejor si OpenRGB arranca con Windows (*Settings > Start at Login*).
- La interfaz está disponible en diez idiomas (incluido el rumano); los comandos y el reconocimiento de voz siguen funcionando en español.
- Aún no está en Google Play ni en el App Store.

## English (short)

HocicoOS lets you monitor and control a Windows PC or a Mac from an Android phone or an iPhone over a private Tailscale connection: stats, processes, volume, scheduled shutdown, remote mouse/keyboard, file transfer and clipboard. The interface supports Spanish, Lithuanian, English, Chinese, Polish, Ukrainian, Turkish, German, French and Romanian; voice commands remain in Spanish. It also includes a desktop panel window, fan control with Turbo cool, RGB lighting control through OpenRGB, drag-and-drop file transfer and a demo mode. Run `PanelPC_Instalador.exe` on Windows or open `PanelPC_Mac.dmg` on a Mac, install the APK on Android (or build `2_Movil/Swift` with Xcode for iPhone), enter the PC's Tailscale address. **It controls your computer: use a strong PIN and never expose port 5000 to the Internet.**

## Licencia

PolyForm Noncommercial 1.0.0: uso libre y gratuito, sin fines comerciales. Ver `LICENSE`.
