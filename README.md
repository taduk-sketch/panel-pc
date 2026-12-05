# Panel PC

Monitoriza y controla tu **PC con Windows desde el móvil Android**: temperaturas, procesos, volumen, apagado programado, ratón y teclado remotos, archivos, portapapeles y control por voz. Gratis, sin nubes de terceros y sin IA de pago: todo corre en tu propio PC.

> Proyecto personal y de código abierto. No está afiliado a ninguna empresa.

## Qué hace

- **Monitor**: CPU, GPU (NVIDIA), RAM, VRAM, disco y red, con gráficas e historial guardado en el PC. Alertas por temperatura y uso.
- **Procesos**: lista con buscador y colores por consumo; cerrar procesos con PIN.
- **Control**: volumen real, música, abrir programas, bloquear/suspender/reiniciar/apagar (con PIN y cuenta atrás), **apagado programado**, botones propios (secuencias de acciones).
- **Remoto**: ver la pantalla, ratón, teclado, atajos.
- **Herramientas**: portapapeles compartido y transferencia de archivos móvil ⇄ PC.
- **Voz**: "sube el volumen", "abre Steam", "apaga el PC en 30 minutos"… Las acciones peligrosas piden confirmación y PIN.
- **Seguridad**: PIN cifrado, bloqueo tras 5 fallos, solo accesible por **Tailscale**, **registro de actividad**.
- **Apariencia**: 6 estilos (iOS oscuro/claro, gaming morado/verde, Android, terminal).

## Cómo funciona

```
 Móvil (app Android = WebView)  ──Tailscale (cifrado)──►  PC con Windows (servidor Python/Flask, puerto 5000)
```

El PC ejecuta un pequeño servidor (`app.py`). La app del móvil es una ventana a ese servidor. La conexión va por [Tailscale](https://tailscale.com) (VPN privada gratuita), de modo que **nada se abre a Internet**.

## Instalación en el PC (un clic)

Requisitos: Windows 10/11 y conexión a Internet.

1. Descarga el repositorio (**Code → Download ZIP**) y descomprímelo.
2. Doble clic en **`INSTALAR_PANEL_PC.bat`** (sin administrador).
3. Sigue los 7 pasos: instala Python si falta, las librerías, el panel, Tailscale, el cortafuegos y el arranque automático.
4. Al final te dice la **dirección** (empieza por `100.`) que tienes que escribir en la app.

Para actualizar más adelante: `1_PC/Instalar_o_Actualizar_Panel.bat`.

## Instalación en el móvil

1. Instala **Tailscale** en el móvil e inicia sesión con **la misma cuenta** que en el PC.
2. Instala la app (APK de la sección *Releases*, o compílala: ver `2_Movil/LEEME_Movil.txt`).
3. Al abrirla, escribe la dirección del PC. Después crea tu PIN en el menú (☰ → Seguridad).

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
| `1_PC/` | Servidor (`app.py`) y scripts de Windows |
| `2_Movil/` | Código de la app Android (Kotlin) e iconos |
| `3_Seguridad/` | Script del cortafuegos y notas |
| `4_Notas/` | Manual de uso y guía para reinstalar |

## Limitaciones conocidas

- Solo Windows en el PC y solo Android en el móvil.
- Temperatura/vatios de CPU requieren [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor) (opcional). GPU: NVIDIA (`nvidia-smi`).
- El reconocimiento de voz usa el de Android y el idioma está en español.
- Aún no está en Google Play.

## English (short)

Panel PC lets you monitor and control a Windows PC from an Android phone over a private Tailscale connection: stats, processes, volume, scheduled shutdown, remote mouse/keyboard, file transfer, clipboard and Spanish voice commands. Run `INSTALAR_PANEL_PC.bat` on the PC, install the APK on the phone, enter the PC's Tailscale address. **It controls your computer: use a strong PIN and never expose port 5000 to the Internet.**

## Licencia

MIT. Ver `LICENSE`.


## Capturas

<p>
<img src="panel-monitor.png" width="240">
<img src="panel-control.png" width="240">
<img src="panel-remoto.png" width="240">
</p>

## Descarga

La app para Android esta en [Releases](https://github.com/taduk-sketch/panel-pc/releases/latest).

## Licencia y privacidad

Uso gratuito no comercial bajo [PolyForm Noncommercial 1.0.0](LICENSE).
Consulta la [politica de privacidad](PRIVACIDAD.md).
