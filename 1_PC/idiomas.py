# Textos de la interfaz de HocicoOS en varios idiomas.
# La clave es el texto exacto en espanol que aparece en la pagina; el valor son
# las traducciones. Si un texto no esta aqui, se queda en espanol (nunca se rompe).
#
# Orden de las traducciones en cada linea:
#   en (ingles), lt (lituano), zh (chino), pl (polaco),
#   uk (ucraniano), tr (turco), de (aleman), fr (frances)

import json

# Orden pedido: espanol, lituano, ingles, chino, polaco, ucraniano, turco, aleman, frances
IDIOMAS = [
    ("es", "Espanol", "Español"),
    ("lt", "Lietuviu", "Lietuvių"),
    ("en", "English", "English"),
    ("zh", "Zhongwen", "中文"),
    ("pl", "Polski", "Polski"),
    ("uk", "Ukrainska", "Українська"),
    ("tr", "Turkce", "Türkçe"),
    ("de", "Deutsch", "Deutsch"),
    ("fr", "Francais", "Français"),
    ("ro", "Romana", "Română"),
]

ORDEN = ["en", "lt", "zh", "pl", "uk", "tr", "de", "fr"]
T = {}


def add(es, en, lt, zh, pl, uk, tr, de, fr):
    T[es] = dict(zip(ORDEN, [en, lt, zh, pl, uk, tr, de, fr]))


# --------------------------------------------------------------- navegacion
add("Monitor", "Monitor", "Monitorius", "监视", "Monitor", "Монітор", "Monitör", "Monitor", "Moniteur")
add("Procesos", "Processes", "Procesai", "进程", "Procesy", "Процеси", "İşlemler", "Prozesse", "Processus")
add("Control", "Control", "Valdymas", "控制", "Sterowanie", "Керування", "Kontrol", "Steuerung", "Contrôle")
add("Remoto", "Remote", "Nuotolinis", "远程", "Zdalny", "Віддалено", "Uzaktan", "Fernzugriff", "À distance")
add("CPU", "CPU", "CPU", "CPU", "CPU", "CPU", "CPU", "CPU", "CPU")
add("GPU", "GPU", "GPU", "GPU", "GPU", "GPU", "GPU", "GPU", "GPU")
add("RAM", "RAM", "RAM", "RAM", "RAM", "RAM", "RAM", "RAM", "RAM")
add("VRAM", "VRAM", "VRAM", "VRAM", "VRAM", "VRAM", "VRAM", "VRAM", "VRAM")
add("Bateria", "Battery", "Baterija", "电池", "Bateria", "Батарея", "Pil", "Akku", "Batterie")
add("Red", "Network", "Tinklas", "网络", "Sieć", "Мережа", "Ağ", "Netzwerk", "Réseau")
add("Disco C:", "Disk C:", "Diskas C:", "磁盘 C：", "Dysk C:", "Диск C:", "C: diski", "Datenträger C:", "Disque C :")
add("Tu PC", "Your PC", "Tavo kompiuteris", "你的电脑", "Twój PC", "Твій ПК", "Bilgisayarın", "Dein PC", "Ton PC")
add("Cargando...", "Loading...", "Kraunama...", "加载中...", "Ładowanie...", "Завантаження...", "Yükleniyor...", "Wird geladen...", "Chargement...")
add("Detalle ›", "Details ›", "Detaliau ›", "详情 ›", "Szczegóły ›", "Деталі ›", "Ayrıntı ›", "Details ›", "Détails ›")
add("Lo que mas memoria usa", "Top memory usage", "Daugiausiai atminties naudoja", "内存占用最多", "Najwięcej pamięci używa", "Найбільше пам'яті використовує", "En çok belleği kullanan", "Größte Speichernutzung", "Plus gros usage mémoire")
add("Historial", "History", "Istorija", "历史记录", "Historia", "Історія", "Geçmiş", "Verlauf", "Historique")
add("15 Min", "15 min", "15 min.", "15 分钟", "15 min", "15 хв", "15 dk", "15 Min.", "15 min")
add("1 Hora", "1 hour", "1 val.", "1 小时", "1 godz.", "1 год", "1 saat", "1 Stunde", "1 heure")
add("6 Horas", "6 hours", "6 val.", "6 小时", "6 godz.", "6 год", "6 saat", "6 Stunden", "6 heures")
add("GPU temperatura", "GPU temperature", "GPU temperatūra", "GPU 温度", "Temperatura GPU", "Температура GPU", "GPU sıcaklığı", "GPU-Temperatur", "Température GPU")
add("GPU uso", "GPU usage", "GPU naudojimas", "GPU 使用率", "Użycie GPU", "Використання GPU", "GPU kullanımı", "GPU-Auslastung", "Utilisation GPU")
add("CPU uso", "CPU usage", "CPU naudojimas", "CPU 使用率", "Użycie CPU", "Використання CPU", "CPU kullanımı", "CPU-Auslastung", "Utilisation CPU")
add("‹ Volver", "‹ Back", "‹ Atgal", "‹ 返回", "‹ Wstecz", "‹ Назад", "‹ Geri", "‹ Zurück", "‹ Retour")
add("Uso", "Usage", "Naudojimas", "使用率", "Użycie", "Використання", "Kullanım", "Auslastung", "Utilisation")
add("Temperatura", "Temperature", "Temperatūra", "温度", "Temperatura", "Температура", "Sıcaklık", "Temperatur", "Température")
add("Potencia", "Power", "Galia", "功率", "Moc", "Потужність", "Güç", "Leistung", "Puissance")
add("Frecuencia", "Frequency", "Dažnis", "频率", "Częstotliwość", "Частота", "Frekans", "Frequenz", "Fréquence")
add("Potencia (W)", "Power (W)", "Galia (W)", "功率 (W)", "Moc (W)", "Потужність (Вт)", "Güç (W)", "Leistung (W)", "Puissance (W)")
add("Uso por hilo", "Usage per thread", "Naudojimas pagal giją", "各线程使用率", "Użycie wątków", "Використання потоків", "Çekirdek kullanımı", "Auslastung pro Thread", "Utilisation par thread")
add("Para ver temperaturas por nucleo, relojes reales, voltajes y potencia abre LibreHardwareMonitor como administrador con Options > Remote Web Server > Run.",
    "To see per-core temperatures, real clocks, voltages and power, open LibreHardwareMonitor as administrator with Options > Remote Web Server > Run.",
    "Norėdami matyti branduolių temperatūras, tikrus dažnius, įtampas ir galią, atidarykite LibreHardwareMonitor kaip administratorius: Options > Remote Web Server > Run.",
    "要查看各核心温度、实际频率、电压和功率，请以管理员身份打开 LibreHardwareMonitor，并选择 Options > Remote Web Server > Run。",
    "Aby zobaczyć temperatury rdzeni, rzeczywiste taktowania, napięcia i moc, otwórz LibreHardwareMonitor jako administrator i wybierz Options > Remote Web Server > Run.",
    "Щоб побачити температуру ядер, реальні частоти, напруги й потужність, відкрийте LibreHardwareMonitor від імені адміністратора: Options > Remote Web Server > Run.",
    "Çekirdek sıcaklıklarını, gerçek saat hızlarını, voltajları ve gücü görmek için LibreHardwareMonitor'ü yönetici olarak açın: Options > Remote Web Server > Run.",
    "Um Temperaturen pro Kern, echte Taktraten, Spannungen und Leistung zu sehen, öffne LibreHardwareMonitor als Administrator mit Options > Remote Web Server > Run.",
    "Pour voir les températures par cœur, les fréquences réelles, les tensions et la puissance, ouvrez LibreHardwareMonitor en administrateur avec Options > Remote Web Server > Run.")
add("Carga", "Charge", "Įkrova", "电量", "Naładowanie", "Заряд", "Şarj", "Ladung", "Charge")
add("Estado", "Status", "Būsena", "状态", "Stan", "Стан", "Durum", "Status", "État")
add("Tiempo restante", "Time left", "Liko laikas", "剩余时间", "Pozostały czas", "Залишилось", "Kalan süre", "Restzeit", "Temps restant")
add("Vatios", "Watts", "Vatai", "瓦特", "Waty", "Вати", "Watt", "Watt", "Watts")
add("Carga (%)", "Charge (%)", "Įkrova (%)", "电量 (%)", "Naładowanie (%)", "Заряд (%)", "Şarj (%)", "Ladung (%)", "Charge (%)")
add("VRAM (GB)", "VRAM (GB)", "VRAM (GB)", "VRAM (GB)", "VRAM (GB)", "VRAM (ГБ)", "VRAM (GB)", "VRAM (GB)", "VRAM (Go)")
add("A-z", "A-Z", "A-Z", "A-Z", "A-Z", "А-Я", "A-Z", "A-Z", "A-Z")

# --------------------------------------------------------------- control
add("Volumen", "Volume", "Garsumas", "音量", "Głośność", "Гучність", "Ses", "Lautstärke", "Volume")
add("Nivel", "Level", "Lygis", "级别", "Poziom", "Рівень", "Seviye", "Pegel", "Niveau")
add("Multimedia", "Media", "Medija", "多媒体", "Multimedia", "Мультимедіа", "Medya", "Multimedia", "Multimédia")
add("Abrir programa", "Open app", "Atidaryti programą", "打开程序", "Otwórz program", "Відкрити програму", "Uygulama aç", "Programm öffnen", "Ouvrir une app")
add("Editar", "Edit", "Redaguoti", "编辑", "Edytuj", "Редагувати", "Düzenle", "Bearbeiten", "Modifier")
add("Cancelar", "Cancel", "Atšaukti", "取消", "Anuluj", "Скасувати", "İptal", "Abbrechen", "Annuler")
add("Mis botones", "My buttons", "Mano mygtukai", "我的按钮", "Moje przyciski", "Мої кнопки", "Düğmelerim", "Meine Tasten", "Mes boutons")
add("Cerrar programa", "Close app", "Uždaryti programą", "关闭程序", "Zamknij program", "Закрити програму", "Uygulamayı kapat", "Programm schließen", "Fermer l'app")
add("Poner volumen", "Set volume", "Nustatyti garsumą", "设置音量", "Ustaw głośność", "Встановити гучність", "Ses ayarla", "Lautstärke setzen", "Régler le volume")
add("Silencio", "Mute", "Nutildyti", "静音", "Wycisz", "Без звуку", "Sessize al", "Stumm", "Muet")
add("Esperar", "Wait", "Palaukti", "等待", "Czekaj", "Зачекати", "Bekle", "Warten", "Attendre")
add("+ Añadir paso", "+ Add step", "+ Pridėti veiksmą", "+ 添加步骤", "+ Dodaj krok", "+ Додати крок", "+ Adım ekle", "+ Schritt hinzufügen", "+ Ajouter une étape")
add("Guardar", "Save", "Išsaugoti", "保存", "Zapisz", "Зберегти", "Kaydet", "Speichern", "Enregistrer")
add("Borrar este boton", "Delete this button", "Ištrinti šį mygtuką", "删除此按钮", "Usuń ten przycisk", "Видалити цю кнопку", "Bu düğmeyi sil", "Diese Taste löschen", "Supprimer ce bouton")
add("Energia", "Power", "Energija", "电源", "Zasilanie", "Живлення", "Güç", "Energie", "Énergie")
add("Bloquear", "Lock", "Užrakinti", "锁定", "Zablokuj", "Заблокувати", "Kilitle", "Sperren", "Verrouiller")
add("Suspender", "Sleep", "Miegoti", "睡眠", "Uśpij", "Сон", "Uyku", "Ruhezustand", "Veille")
add("Reiniciar", "Restart", "Perkrauti", "重启", "Uruchom ponownie", "Перезавантажити", "Yeniden başlat", "Neustart", "Redémarrer")
add("Apagar", "Shut down", "Išjungti", "关机", "Wyłącz", "Вимкнути", "Kapat", "Ausschalten", "Éteindre")
add("Programar", "Schedule", "Suplanuoti", "定时", "Zaplanuj", "Запланувати", "Zamanla", "Planen", "Programmer")
add("Programar en X minutos", "Schedule in X minutes", "Suplanuoti po X minučių", "X 分钟后执行", "Zaplanuj za X minut", "Запланувати через X хвилин", "X dakika sonra", "In X Minuten planen", "Programmer dans X minutes")
add("30 Min", "30 min", "30 min.", "30 分钟", "30 min", "30 хв", "30 dk", "30 Min.", "30 min")
add("1 H", "1 h", "1 val.", "1 小时", "1 godz.", "1 год", "1 sa", "1 Std.", "1 h")
add("2 H", "2 h", "2 val.", "2 小时", "2 godz.", "2 год", "2 sa", "2 Std.", "2 h")
add("Herramientas +", "Tools +", "Įrankiai +", "工具 +", "Narzędzia +", "Інструменти +", "Araçlar +", "Werkzeuge +", "Outils +")
add("Portapapeles", "Clipboard", "Iškarpinė", "剪贴板", "Schowek", "Буфер обміну", "Pano", "Zwischenablage", "Presse-papiers")
add("Enviar al PC", "Send to PC", "Siųsti į kompiuterį", "发送到电脑", "Wyślij do PC", "Надіслати на ПК", "PC'ye gönder", "An PC senden", "Envoyer au PC")
add("Traer del PC", "Get from PC", "Gauti iš kompiuterio", "从电脑获取", "Pobierz z PC", "Отримати з ПК", "PC'den al", "Vom PC holen", "Récupérer du PC")
add("Archivos", "Files", "Failai", "文件", "Pliki", "Файли", "Dosyalar", "Dateien", "Fichiers")
add("Subir al PC", "Upload to PC", "Įkelti į kompiuterį", "上传到电脑", "Wyślij na PC", "Завантажити на ПК", "PC'ye yükle", "Auf PC hochladen", "Envoyer au PC")
add("Actualizar", "Refresh", "Atnaujinti", "刷新", "Odśwież", "Оновити", "Yenile", "Aktualisieren", "Actualiser")
add("Abrir carpeta en el PC", "Open folder on PC", "Atidaryti aplanką kompiuteryje", "在电脑上打开文件夹", "Otwórz folder na PC", "Відкрити теку на ПК", "PC'de klasör aç", "Ordner am PC öffnen", "Ouvrir le dossier sur le PC")
add("Mas opciones +", "More options +", "Daugiau parinkčių +", "更多选项 +", "Więcej opcji +", "Більше опцій +", "Daha fazla +", "Mehr Optionen +", "Plus d'options +")
add("Comandos", "Commands", "Komandos", "命令", "Polecenia", "Команди", "Komutlar", "Befehle", "Commandes")
add("Alertas (avisa si se supera)", "Alerts (warn if exceeded)", "Įspėjimai (jei viršijama)", "警报（超出时提醒）", "Alerty (ostrzeżenie po przekroczeniu)", "Сповіщення (якщо перевищено)", "Uyarılar (aşılırsa)", "Warnungen (bei Überschreitung)", "Alertes (si dépassé)")
add("GPU grados", "GPU degrees", "GPU laipsniai", "GPU 温度", "Stopnie GPU", "Градуси GPU", "GPU derece", "GPU-Grad", "Degrés GPU")
add("CPU grados", "CPU degrees", "CPU laipsniai", "CPU 温度", "Stopnie CPU", "Градуси CPU", "CPU derece", "CPU-Grad", "Degrés CPU")
add("RAM %", "RAM %", "RAM %", "RAM %", "RAM %", "RAM %", "RAM %", "RAM %", "RAM %")

# --------------------------------------------------------------- remoto
add("Pantalla y raton", "Screen and mouse", "Ekranas ir pelė", "屏幕和鼠标", "Ekran i mysz", "Екран і миша", "Ekran ve fare", "Bildschirm und Maus", "Écran et souris")
add("Ver pantalla", "View screen", "Rodyti ekraną", "查看屏幕", "Pokaż ekran", "Показати екран", "Ekranı gör", "Bildschirm anzeigen", "Voir l'écran")
add("Desliza para mover el raton. Toca para clic. Dos dedos: scroll (y toque con dos dedos = clic derecho).",
    "Slide to move the mouse. Tap to click. Two fingers: scroll (and two-finger tap = right click).",
    "Braukite, kad judėtų pelė. Bakstelėkite, kad spustelėtumėte. Du pirštai: slinkimas (ir dviejų pirštų bakstelėjimas = dešinys klavišas).",
    "滑动移动鼠标，轻点单击，双指滚动（双指轻点 = 右键单击）。",
    "Przesuń, aby poruszyć myszą. Dotknij, aby kliknąć. Dwa palce: przewijanie (dotknięcie dwoma palcami = prawy przycisk).",
    "Проведіть, щоб рухати мишу. Торкніться, щоб клацнути. Два пальці: прокрутка (дотик двома пальцями = правий клік).",
    "Fareyi hareket ettirmek için kaydırın. Tıklamak için dokunun. İki parmak: kaydırma (iki parmakla dokunma = sağ tık).",
    "Wischen bewegt die Maus. Tippen klickt. Zwei Finger: Scrollen (Tippen mit zwei Fingern = Rechtsklick).",
    "Glissez pour déplacer la souris. Touchez pour cliquer. Deux doigts : défilement (tapoter à deux doigts = clic droit).")
add("Clic", "Click", "Spustelėti", "单击", "Klik", "Клік", "Tıkla", "Klick", "Clic")
add("Doble", "Double", "Dvigubas", "双击", "Podwójny", "Подвійний", "Çift", "Doppelt", "Double")
add("Derecho", "Right", "Dešinys", "右键", "Prawy", "Правий", "Sağ", "Rechts", "Droit")
add("Arrastrar", "Drag", "Vilkite", "拖动", "Przeciągnij", "Перетягнути", "Sürükle", "Ziehen", "Glisser")
add("Teclado", "Keyboard", "Klaviatūra", "键盘", "Klawiatura", "Клавіатура", "Klavye", "Tastatur", "Clavier")
add("Enviar", "Send", "Siųsti", "发送", "Wyślij", "Надіслати", "Gönder", "Senden", "Envoyer")
add("Borrar", "Delete", "Ištrinti", "删除", "Usuń", "Видалити", "Sil", "Löschen", "Suppr")
add("Espacio", "Space", "Tarpas", "空格", "Spacja", "Пробіл", "Boşluk", "Leertaste", "Espace")
add("Escritorio", "Desktop", "Darbalaukis", "桌面", "Pulpit", "Робочий стіл", "Masaüstü", "Schreibtisch", "Bureau")
add("Algunos juegos con antitrampas pueden ignorar el raton y el teclado remotos.",
    "Some games with anti-cheat may ignore the remote mouse and keyboard.",
    "Kai kurie žaidimai su apsauga nuo sukčiavimo gali nepaisyti nuotolinės pelės ir klaviatūros.",
    "部分带反作弊的游戏可能会忽略远程鼠标和键盘。",
    "Niektóre gry z anti-cheatem mogą ignorować zdalną mysz i klawiaturę.",
    "Деякі ігри із захистом від читів можуть ігнорувати віддалену мишу й клавіатуру.",
    "Hile korumalı bazı oyunlar uzaktan fare ve klavyeyi yok sayabilir.",
    "Manche Spiele mit Anti-Cheat ignorieren Maus und Tastatur aus der Ferne.",
    "Certains jeux avec anti-triche peuvent ignorer la souris et le clavier à distance.")

# --------------------------------------------------------------- inicio / bloqueo
add("Crea tu codigo de seguridad", "Create your security code", "Sukurkite saugos kodą", "创建安全码", "Utwórz kod bezpieczeństwa", "Створіть код безпеки", "Güvenlik kodu oluştur", "Sicherheitscode erstellen", "Créez votre code de sécurité")
add("Te lo pediremos para cerrar programas, abrir accesos y apagar el PC. Entre 4 y 12 numeros.",
    "We will ask for it to close apps, open shortcuts and shut down the PC. Between 4 and 12 digits.",
    "Jo prašysime uždarant programas, atidarant nuorodas ir išjungiant kompiuterį. Nuo 4 iki 12 skaitmenų.",
    "关闭程序、打开快捷方式和关机时需要输入。4 到 12 位数字。",
    "Poprosimy o niego przy zamykaniu programów, otwieraniu skrótów i wyłączaniu PC. Od 4 do 12 cyfr.",
    "Його попросять для закриття програм, відкриття ярликів і вимкнення ПК. Від 4 до 12 цифр.",
    "Uygulama kapatmak, kısayol açmak ve PC'yi kapatmak için istenecek. 4 ile 12 rakam arası.",
    "Er wird zum Schließen von Apps, Öffnen von Verknüpfungen und Herunterfahren des PCs benötigt. 4 bis 12 Ziffern.",
    "Il sera demandé pour fermer des apps, ouvrir des raccourcis et éteindre le PC. De 4 à 12 chiffres.")
add("Primero escribe el", "First enter the", "Pirmiausia įveskite", "请先输入", "Najpierw wpisz", "Спочатку введіть", "Önce şunu yaz:", "Zuerst den", "Entrez d'abord le")
add("codigo de emparejamiento", "pairing code", "susiejimo kodą", "配对码", "kod parowania", "код спарювання", "eşleştirme kodunu", "Kopplungscode", "code d'appairage")
add(": lo ves en la ventana de HocicoOS del PC.", ": you can see it in the HocicoOS window on the PC.", ": jį matysite HocicoOS lange kompiuteryje.", "：可在电脑上的 HocicoOS 窗口中看到。", ": zobaczysz go w oknie HocicoOS na PC.", ": його видно у вікні HocicoOS на ПК.", ": PC'deki HocicoOS penceresinde görürsün.", ": du siehst ihn im HocicoOS-Fenster am PC.", ": vous le voyez dans la fenêtre HocicoOS du PC.")
add("Nombre del panel", "Panel name", "Skydelio pavadinimas", "面板名称", "Nazwa panelu", "Назва панелі", "Panel adı", "Panelname", "Nom du panneau")
add("Entrar con la huella", "Sign in with fingerprint", "Prisijungti su pirštu", "使用指纹登录", "Zaloguj odciskiem palca", "Увійти відбитком", "Parmak iziyle gir", "Mit Fingerabdruck anmelden", "Se connecter par empreinte")
add("Usa la huella del movil en lugar de escribir el codigo. Si falla, podras usar el codigo como siempre.",
    "Use your phone fingerprint instead of typing the code. If it fails, you can still use the code.",
    "Naudokite telefono piršto atspaudą vietoj kodo. Jei nepavyks, kodą galėsite įvesti kaip įprastai.",
    "使用手机指纹代替输入密码。如果失败，仍可使用密码。",
    "Użyj odcisku palca w telefonie zamiast wpisywać kod. Jeśli się nie uda, możesz użyć kodu.",
    "Використовуйте відбиток пальця телефона замість коду. Якщо не вийде, код завжди доступний.",
    "Kod yerine telefonunuzun parmak izini kullanın. Olmazsa kodu her zaman kullanabilirsiniz.",
    "Nutze den Fingerabdruck des Telefons statt des Codes. Falls es nicht klappt, geht der Code weiterhin.",
    "Utilisez l'empreinte du téléphone au lieu du code. En cas d'échec, le code reste disponible.")
add("Ahora no", "Not now", "Ne dabar", "稍后", "Nie teraz", "Не зараз", "Şimdi değil", "Jetzt nicht", "Pas maintenant")
add("Activar", "Enable", "Įjungti", "启用", "Włącz", "Увімкнути", "Etkinleştir", "Aktivieren", "Activer")
add("Panel bloqueado", "Panel locked", "Skydelis užrakintas", "面板已锁定", "Panel zablokowany", "Панель заблоковано", "Panel kilitli", "Panel gesperrt", "Panneau verrouillé")
add("Escribe tu codigo de seguridad para entrar.", "Enter your security code to get in.", "Įveskite saugos kodą, kad įeitumėte.", "输入安全码以进入。", "Wpisz kod bezpieczeństwa, aby wejść.", "Введіть код безпеки, щоб увійти.", "Girmek için güvenlik kodunu yaz.", "Gib deinen Sicherheitscode ein.", "Entrez votre code de sécurité pour entrer.")
add("Entrar", "Sign in", "Prisijungti", "登录", "Zaloguj", "Увійти", "Giriş", "Anmelden", "Entrer")
add("Usar huella", "Use fingerprint", "Naudoti pirštą", "使用指纹", "Użyj odcisku", "Використати відбиток", "Parmak izi kullan", "Fingerabdruck nutzen", "Utiliser l'empreinte")

# --------------------------------------------------------------- menu
add("Idioma", "Language", "Kalba", "语言", "Język", "Мова", "Dil", "Sprache", "Langue")
add("Elige el idioma de la app", "Choose the app language", "Pasirinkite programos kalbą", "选择应用语言", "Wybierz język aplikacji", "Виберіть мову програми", "Uygulama dilini seç", "App-Sprache wählen", "Choisissez la langue de l'app")
add("Continuar", "Continue", "Tęsti", "继续", "Kontynuuj", "Продовжити", "Devam", "Weiter", "Continuer")
add("Informacion de la app", "App info", "Programos informacija", "应用信息", "Informacje o aplikacji", "Про програму", "Uygulama bilgisi", "App-Info", "Infos de l'app")
add("Personalizar", "Customize", "Tinkinti", "个性化", "Dostosuj", "Налаштувати", "Kişiselleştir", "Anpassen", "Personnaliser")
add("Cambiar nombre del panel", "Change panel name", "Keisti skydelio pavadinimą", "修改面板名称", "Zmień nazwę panelu", "Змінити назву панелі", "Panel adını değiştir", "Panelnamen ändern", "Changer le nom du panneau")
add("Color de acento", "Accent color", "Akcento spalva", "强调色", "Kolor akcentu", "Колір акценту", "Vurgu rengi", "Akzentfarbe", "Couleur d'accent")
add("Tamano del texto", "Text size", "Teksto dydis", "文字大小", "Rozmiar tekstu", "Розмір тексту", "Yazı boyutu", "Textgröße", "Taille du texte")
add("Actualizacion de datos", "Data refresh", "Duomenų atnaujinimas", "数据刷新", "Odświeżanie danych", "Оновлення даних", "Veri yenileme", "Datenaktualisierung", "Actualisation des données")
add("Vibracion al tocar", "Vibration on tap", "Vibracija palietus", "点按振动", "Wibracja przy dotyku", "Вібрація при дотику", "Dokununca titreşim", "Vibration beim Tippen", "Vibration au toucher")
add("Un toque suave al pulsar los botones", "A gentle tap when pressing buttons", "Švelnus prisilietimas spaudžiant mygtukus", "按下按钮时轻微振动", "Delikatne drgnięcie przy naciskaniu przycisków", "Легкий відгук під час натискання кнопок", "Düğmelere basınca hafif titreşim", "Ein sanftes Feedback beim Drücken von Tasten", "Une légère vibration en appuyant sur les boutons")
add("Intensidad de la vibracion", "Vibration strength", "Vibracijos stiprumas", "振动强度", "Siła wibracji", "Сила вібрації", "Titreşim gücü", "Vibrationsstärke", "Intensité de la vibration")
add("Muestra el boton del microfono y deja dar ordenes con la voz", "Shows the mic button and lets you give voice orders", "Rodo mikrofono mygtuką ir leidžia duoti komandas balsu", "显示麦克风按钮，可用语音下达指令", "Pokazuje przycisk mikrofonu i pozwala wydawać polecenia głosem", "Показує кнопку мікрофона й дозволяє команди голосом", "Mikrofon düğmesini gösterir ve sesli komut verir", "Zeigt das Mikrofon und erlaubt Sprachbefehle", "Affiche le micro et permet de donner des ordres à la voix")
add("Ver ayuda de voz", "View voice help", "Žiūrėti balso pagalbą", "查看语音帮助", "Zobacz pomoc głosową", "Переглянути довідку з голосу", "Sesli yardımı gör", "Sprachhilfe ansehen", "Voir l'aide vocale")
add("Seguridad", "Security", "Saugumas", "安全", "Bezpieczeństwo", "Безпека", "Güvenlik", "Sicherheit", "Sécurité")
add("Cambiar codigo de seguridad", "Change security code", "Keisti saugos kodą", "修改安全码", "Zmień kod bezpieczeństwa", "Змінити код безпеки", "Güvenlik kodunu değiştir", "Sicherheitscode ändern", "Changer le code de sécurité")
add("Crear codigo de seguridad", "Create security code", "Sukurti saugos kodą", "创建安全码", "Utwórz kod bezpieczeństwa", "Створити код безпеки", "Güvenlik kodu oluştur", "Sicherheitscode erstellen", "Créer un code de sécurité")
add("Ver registro de actividad", "View activity log", "Žiūrėti veiklos žurnalą", "查看活动记录", "Zobacz dziennik aktywności", "Переглянути журнал дій", "Etkinlik kaydını gör", "Aktivitätsprotokoll ansehen", "Voir le journal d'activité")
add("Ocultar registro", "Hide log", "Slėpti žurnalą", "隐藏记录", "Ukryj dziennik", "Сховати журнал", "Kaydı gizle", "Protokoll ausblenden", "Masquer le journal")
add("Todavia no hay nada anotado", "Nothing recorded yet", "Kol kas nieko neužrašyta", "暂无记录", "Nic jeszcze nie zapisano", "Поки нічого не записано", "Henüz kayıt yok", "Noch nichts aufgezeichnet", "Rien d'enregistré pour l'instant")
add("Bloqueo automatico", "Auto-lock", "Automatinis užrakinimas", "自动锁定", "Automatyczna blokada", "Автоблокування", "Otomatik kilit", "Automatische Sperre", "Verrouillage auto")
add("Usa la huella del movil en lugar del codigo", "Use the phone fingerprint instead of the code", "Naudokite telefono pirštą vietoj kodo", "使用手机指纹代替密码", "Użyj odcisku palca zamiast kodu", "Використовуйте відбиток телефона замість коду", "Kod yerine telefon parmak izini kullan", "Fingerabdruck des Telefons statt Code", "Utiliser l'empreinte du téléphone au lieu du code")
add("Pedir el codigo cada", "Ask for the code every", "Prašyti kodo kas", "要求输入密码间隔", "Pytać o kod co", "Питати код кожні", "Kodu şu sıklıkla sor:", "Code abfragen alle", "Demander le code tous les")
add("Bloquear ahora", "Lock now", "Užrakinti dabar", "立即锁定", "Zablokuj teraz", "Заблокувати зараз", "Şimdi kilitle", "Jetzt sperren", "Verrouiller maintenant")
add("Conexion", "Connection", "Ryšys", "连接", "Połączenie", "З'єднання", "Bağlantı", "Verbindung", "Connexion")
add("Cambiar PC conectado", "Change connected PC", "Keisti prijungtą kompiuterį", "切换连接的电脑", "Zmień podłączony PC", "Змінити підключений ПК", "Bağlı PC'yi değiştir", "Verbundenen PC wechseln", "Changer de PC connecté")
add("Modo demo", "Demo mode", "Demo režimas", "演示模式", "Tryb demo", "Демо-режим", "Demo modu", "Demo-Modus", "Mode démo")
add("Probar el modo demo", "Try demo mode", "Išbandyti demo režimą", "试用演示模式", "Wypróbuj tryb demo", "Спробувати демо-режим", "Demo modunu dene", "Demo-Modus testen", "Essayer le mode démo")
add("Salir del modo demo", "Exit demo mode", "Išeiti iš demo režimo", "退出演示模式", "Wyjdź z trybu demo", "Вийти з демо-режиму", "Demo modundan çık", "Demo-Modus beenden", "Quitter le mode démo")
add("Ensena la app con datos inventados, sin tocar ningun PC. Tambien funciona sin conexion desde la app del movil.",
    "Shows the app with made-up data, without touching any PC. It also works offline from the phone app.",
    "Rodo programą su išgalvotais duomenimis, neliesdama jokio kompiuterio. Taip pat veikia neprisijungus iš telefono programėlės.",
    "用虚构数据展示应用，不会触碰任何电脑。手机应用离线时也可使用。",
    "Pokazuje aplikację na wymyślonych danych, nie dotykając żadnego PC. Działa też offline w aplikacji telefonu.",
    "Показує програму з вигаданими даними, не торкаючись жодного ПК. Також працює офлайн у застосунку телефона.",
    "Uygulamayı uydurma verilerle gösterir, hiçbir bilgisayara dokunmaz. Telefon uygulamasında çevrimdışı da çalışır.",
    "Zeigt die App mit erfundenen Daten, ohne einen PC anzufassen. Funktioniert auch offline in der Handy-App.",
    "Montre l'app avec des données fictives, sans toucher aucun PC. Fonctionne aussi hors ligne dans l'app mobile.")
add("Temas", "Themes", "Temos", "主题", "Motywy", "Теми", "Temalar", "Designs", "Thèmes")

# --------------------------------------------------------------- voz
add("Asistente de voz", "Voice assistant", "Balso asistentas", "语音助手", "Asystent głosowy", "Голосовий помічник", "Sesli asistan", "Sprachassistent", "Assistant vocal")
add("Voz: si", "Voice: on", "Balsas: įjungtas", "语音：开", "Głos: włączony", "Голос: увімк.", "Ses: açık", "Stimme: an", "Voix : oui")
add("Voz: no", "Voice: off", "Balsas: išjungtas", "语音：关", "Głos: wyłączony", "Голос: вимк.", "Ses: kapalı", "Stimme: aus", "Voix : non")
add("Como usar la voz", "How to use voice", "Kaip naudoti balsą", "如何使用语音", "Jak używać głosu", "Як користуватися голосом", "Ses nasıl kullanılır", "So funktioniert die Stimme", "Comment utiliser la voix")
add("Pulsa el boton verde, habla y espera. Pulsa otra vez para parar.", "Press the green button, speak and wait. Press again to stop.", "Paspauskite žalią mygtuką, kalbėkite ir laukite. Paspauskite dar kartą, kad sustotumėte.", "点绿色按钮，说话并等待。再点一次停止。", "Naciśnij zielony przycisk, mów i czekaj. Naciśnij ponownie, aby zatrzymać.", "Натисніть зелену кнопку, говоріть і чекайте. Натисніть ще раз, щоб зупинити.", "Yeşil düğmeye bas, konuş ve bekle. Durdurmak için tekrar bas.", "Grüne Taste drücken, sprechen und warten. Zum Stoppen erneut drücken.", "Appuyez sur le bouton vert, parlez et attendez. Appuyez encore pour arrêter.")
add("Volumen y musica", "Volume and music", "Garsumas ir muzika", "音量与音乐", "Głośność i muzyka", "Гучність і музика", "Ses ve müzik", "Lautstärke und Musik", "Volume et musique")
add("Programas", "Apps", "Programos", "程序", "Programy", "Програми", "Uygulamalar", "Programme", "Applications")
add("Estado del PC", "PC status", "Kompiuterio būsena", "电脑状态", "Stan PC", "Стан ПК", "PC durumu", "PC-Status", "État du PC")
add("Pantallas", "Screens", "Ekranai", "屏幕", "Ekrany", "Екрани", "Ekranlar", "Bildschirme", "Écrans")
add("Tus botones", "Your buttons", "Tavo mygtukai", "你的按钮", "Twoje przyciski", "Твої кнопки", "Düğmelerin", "Deine Tasten", "Tes boutons")
add("Puedes ver esto otra vez con el boton ?", "You can see this again with the ? button", "Tai galite pamatyti dar kartą paspaudę ?", "可再次点击 ? 查看", "Możesz to zobaczyć ponownie przyciskiem ?", "Це можна побачити знову кнопкою ?", "Bunu ? düğmesiyle tekrar görebilirsin", "Das siehst du erneut über die Taste ?", "Vous pouvez revoir ceci avec le bouton ?")
add("Entendido", "Got it", "Supratau", "知道了", "Rozumiem", "Зрозуміло", "Anladım", "Verstanden", "Compris")
add("Hablar", "Speak", "Kalbėti", "说话", "Mów", "Говорити", "Konuş", "Sprechen", "Parler")
add("Parar", "Stop", "Stabdyti", "停止", "Zatrzymaj", "Зупинити", "Durdur", "Stoppen", "Arrêter")
add("Cerrar", "Close", "Uždaryti", "关闭", "Zamknij", "Закрити", "Kapat", "Schließen", "Fermer")
add("Asistente de voz activado", "Voice assistant on", "Balso asistentas įjungtas", "语音助手已开启", "Asystent głosowy włączony", "Голосовий помічник увімкнено", "Sesli asistan açık", "Sprachassistent an", "Assistant vocal activé")
add("Asistente de voz desactivado", "Voice assistant off", "Balso asistentas išjungtas", "语音助手已关闭", "Asystent głosowy wyłączony", "Голосовий помічник вимкнено", "Sesli asistan kapalı", "Sprachassistent aus", "Assistant vocal désactivé")
add("No se pudo activar el microfono", "Could not turn on the microphone", "Nepavyko įjungti mikrofono", "无法启用麦克风", "Nie udało się włączyć mikrofonu", "Не вдалося увімкнути мікрофон", "Mikrofon açılamadı", "Mikrofon konnte nicht aktiviert werden", "Impossible d'activer le micro")

# --------------------------------------------------------------- datos del menu
add("Version", "Version", "Versija", "版本", "Wersja", "Версія", "Sürüm", "Version", "Version")
add("Equipo", "Device", "Įrenginys", "设备", "Urządzenie", "Пристрій", "Cihaz", "Gerät", "Appareil")
add("Sistema", "System", "Sistema", "系统", "System", "Система", "Sistem", "System", "Système")
add("IP de casa", "Home IP", "Namų IP", "家庭 IP", "IP domowy", "Домашній IP", "Ev IP'si", "Heim-IP", "IP maison")
add("IP Tailscale", "Tailscale IP", "Tailscale IP", "Tailscale IP", "IP Tailscale", "IP Tailscale", "Tailscale IP", "Tailscale-IP", "IP Tailscale")
add("Panel activo", "Panel uptime", "Skydelio veikimo laikas", "面板运行时间", "Czas działania panelu", "Час роботи панелі", "Panel çalışma süresi", "Panel-Laufzeit", "Durée du panneau")
add("Codigo de seguridad", "Security code", "Saugos kodas", "安全码", "Kod bezpieczeństwa", "Код безпеки", "Güvenlik kodu", "Sicherheitscode", "Code de sécurité")
add("Botones propios", "Custom buttons", "Savoti mygtukai", "自定义按钮", "Własne przyciski", "Власні кнопки", "Özel düğmeler", "Eigene Tasten", "Boutons perso")
add("Carpeta de archivos", "Files folder", "Failų aplankas", "文件文件夹", "Folder plików", "Тека файлів", "Dosya klasörü", "Dateiordner", "Dossier des fichiers")
add("Python", "Python", "Python", "Python", "Python", "Python", "Python", "Python", "Python")
add("configurado", "set", "nustatytas", "已设置", "ustawiony", "налаштовано", "ayarlı", "eingerichtet", "configuré")
add("sin crear", "not set", "nesukurtas", "未创建", "nie utworzono", "не створено", "oluşturulmadı", "nicht erstellt", "non créé")
add("no detectada", "not detected", "neaptikta", "未检测到", "nie wykryto", "не виявлено", "algılanmadı", "nicht erkannt", "non détectée")

# --------------------------------------------------------------- opciones
add("Rapida", "Fast", "Greita", "快速", "Szybko", "Швидко", "Hızlı", "Schnell", "Rapide")
add("Normal", "Normal", "Normali", "正常", "Normalnie", "Звичайно", "Normal", "Normal", "Normal")
add("Ahorro", "Saver", "Taupus", "省电", "Oszczędnie", "Економно", "Tasarruf", "Sparsam", "Économe")
add("1 dia", "1 day", "1 diena", "1 天", "1 dzień", "1 день", "1 gün", "1 Tag", "1 jour")
add("7 dias", "7 days", "7 dienos", "7 天", "7 dni", "7 днів", "7 gün", "7 Tage", "7 jours")
add("30 dias", "30 days", "30 dienų", "30 天", "30 dni", "30 днів", "30 gün", "30 Tage", "30 jours")
add("5 min", "5 min", "5 min.", "5 分钟", "5 min", "5 хв", "5 dk", "5 Min.", "5 min")
add("30 min", "30 min", "30 min.", "30 分钟", "30 min", "30 хв", "30 dk", "30 Min.", "30 min")
add("1 hora", "1 hour", "1 val.", "1 小时", "1 godz.", "1 год", "1 saat", "1 Stunde", "1 heure")

# --------------------------------------------------------------- temas
add("Cristal oscuro", "Dark glass", "Tamsus stiklas", "深色玻璃", "Ciemne szkło", "Темне скло", "Koyu cam", "Dunkles Glas", "Verre sombre")
add("Negro puro, limpio y suave", "Pure black, clean and soft", "Tyri juoda, švaru ir švelnu", "纯黑、干净柔和", "Czysta czerń, schludnie i miękko", "Чистий чорний, охайно й м'яко", "Saf siyah, temiz ve yumuşak", "Reines Schwarz, klar und weich", "Noir pur, propre et doux")
add("Cristal claro", "Light glass", "Šviesus stiklas", "浅色玻璃", "Jasne szkło", "Світле скло", "Açık cam", "Helles Glas", "Verre clair")
add("Blanco limpio y suave", "Clean and soft white", "Švarus ir švelnus baltas", "干净柔和的白色", "Czysta i miękka biel", "Чистий і м'який білий", "Temiz ve yumuşak beyaz", "Klares, weiches Weiß", "Blanc propre et doux")
add("Gaming morado", "Purple gaming", "Purpurinis gaming", "紫色游戏", "Fioletowy gaming", "Фіолетовий геймінг", "Mor oyun", "Lila Gaming", "Gaming violet")
add("Lila con brillo", "Lilac with glow", "Alyvinė su švytėjimu", "带光晕的淡紫", "Liliowy z poświatą", "Бузковий із сяйвом", "Parlak lila", "Flieder mit Leuchten", "Lilas lumineux")
add("Gaming verde", "Green gaming", "Žalias gaming", "绿色游戏", "Zielony gaming", "Зелений геймінг", "Yeşil oyun", "Grünes Gaming", "Gaming vert")
add("El neon de siempre", "The classic neon", "Įprastas neonas", "经典霓虹", "Klasyczny neon", "Класичний неон", "Klasik neon", "Das gewohnte Neon", "Le néon habituel")
add("OLED negro", "Black OLED", "Juodas OLED", "黑色 OLED", "Czarne OLED", "Чорний OLED", "Siyah OLED", "Schwarzes OLED", "OLED noir")
add("Negro absoluto: pixeles apagados, gasta menos", "Absolute black: pixels off, uses less power", "Visiška juoda: pikseliai išjungti, sunaudoja mažiau", "纯黑：像素关闭，更省电", "Absolutna czerń: piksele wyłączone, mniej energii", "Абсолютний чорний: пікселі вимкнено, менше енергії", "Tam siyah: pikseller kapalı, daha az tüketir", "Absolutes Schwarz: Pixel aus, weniger Verbrauch", "Noir absolu : pixels éteints, moins de consommation")
add("OLED antracita", "Anthracite OLED", "Antracitinis OLED", "无烟煤色 OLED", "Antracytowe OLED", "Антрацитовий OLED", "Antrasit OLED", "Anthrazit-OLED", "OLED anthracite")
add("Gris oscuro suave, sin contraste duro", "Soft dark grey, no harsh contrast", "Švelniai tamsiai pilka, be aštraus kontrasto", "柔和深灰，无刺眼对比", "Miękki ciemny szary, bez ostrego kontrastu", "М'який темно-сірий, без різкого контрасту", "Yumuşak koyu gri, sert kontrast yok", "Weiches Dunkelgrau, kein harter Kontrast", "Gris foncé doux, sans contraste dur")
add("Dragon rojo", "Red dragon", "Raudonas drakonas", "红龙", "Czerwony smok", "Червоний дракон", "Kırmızı ejder", "Roter Drache", "Dragon rouge")
add("Rojo y negro, esquinas afiladas", "Red and black, sharp corners", "Raudona ir juoda, aštrūs kampai", "红黑配色，锐利边角", "Czerwień i czerń, ostre rogi", "Червоний і чорний, гострі кути", "Kırmızı ve siyah, keskin köşeler", "Rot und Schwarz, scharfe Ecken", "Rouge et noir, angles vifs")
add("Halcon naranja", "Orange hawk", "Oranžinis sakalas", "橙色猎鹰", "Pomarańczowy jastrząb", "Помаранчевий яструб", "Turuncu şahin", "Orangefarbener Falke", "Faucon orange")
add("Naranja y negro, esquinas cruzadas", "Orange and black, crossed corners", "Oranžinė ir juoda, sukryžiuoti kampai", "橙黑配色，交叉边角", "Pomarańcz i czerń, skrzyżowane rogi", "Помаранчевий і чорний, перехрещені кути", "Turuncu ve siyah, çapraz köşeler", "Orange und Schwarz, gekreuzte Ecken", "Orange et noir, angles croisés")
add("Militar amarillo", "Military yellow", "Karinis geltonas", "军用黄", "Militarny żółty", "Військовий жовтий", "Askeri sarı", "Militärgelb", "Jaune militaire")
add("Amarillo de peligro y bordes rayados", "Hazard yellow and striped edges", "Pavojaus geltona ir dryžuoti kraštai", "警示黄与条纹边缘", "Żółty ostrzegawczy i pasiaste krawędzie", "Жовтий попередження і смугасті краї", "Tehlike sarısı ve çizgili kenarlar", "Warn-Gelb und gestreifte Ränder", "Jaune danger et bords rayés")
add("Aura RGB", "Aura RGB", "Aura RGB", "Aura RGB", "Aura RGB", "Aura RGB", "Aura RGB", "Aura RGB", "Aura RGB")
add("Bordes de colores degradados, sin curvas", "Gradient colored edges, no curves", "Spalvų perėjimo kraštai, be apvalumų", "渐变彩色边缘，无圆角", "Krawędzie z gradientem, bez zaokrągleń", "Кольорові градієнтні краї, без заокруглень", "Renk geçişli kenarlar, kavis yok", "Farbverlaufsränder, keine Rundungen", "Bords dégradés, sans arrondis")
add("Titanio", "Titanium", "Titanas", "钛金属", "Tytan", "Титан", "Titanyum", "Titan", "Titane")
add("Metal claro con relieve y azul", "Light metal with relief and blue", "Šviesus metalas su reljefu ir mėlyna", "浅色金属浮雕与蓝色", "Jasny metal z reliefem i błękitem", "Світлий метал з рельєфом і синім", "Kabartmalı açık metal ve mavi", "Helles Metall mit Relief und Blau", "Métal clair en relief et bleu")
add("Sobrio blanco y negro", "Understated black and white", "Kuklus juodas ir baltas", "简约黑白", "Stonowany czarno-biały", "Стриманий чорно-білий", "Sade siyah beyaz", "Zurückhaltend Schwarz-Weiß", "Sobre noir et blanc")
add("Discreto y redondeado", "Subtle and rounded", "Diskretiškas ir apvalus", "低调圆润", "Dyskretny i zaokrąglony", "Стриманий і округлий", "Sade ve yuvarlak", "Dezent und rund", "Discret et arrondi")
add("Terminal", "Terminal", "Terminalas", "终端", "Terminal", "Термінал", "Terminal", "Terminal", "Terminal")
add("Pelicula de hackers, verde sobre negro", "Hacker movie, green on black", "Hackerių filmas, žalia ant juodos", "黑客电影风格，黑底绿字", "Film hakerski, zieleń na czerni", "Фільм про хакерів, зелене на чорному", "Hacker filmi, siyah üzerine yeşil", "Hackerfilm, Grün auf Schwarz", "Film de hacker, vert sur noir")
add("Nativo claro", "Native light", "Natūralus šviesus", "原生浅色", "Natywny jasny", "Нативний світлий", "Yerel açık", "Nativ hell", "Natif clair")
add("Nativo oscuro", "Native dark", "Natūralus tamsus", "原生深色", "Natywny ciemny", "Нативний темний", "Yerel koyu", "Nativ dunkel", "Natif sombre")
add("Aspecto nativo del sistema, claro", "Native system look, light", "Natūrali šviesi sistemos išvaizda", "系统原生浅色外观", "Natywny jasny wygląd systemu", "Нативний світлий вигляд системи", "Yerel açık sistem görünümü", "Nativer heller System-Look", "Apparence native du système, claire")
add("Aspecto nativo del sistema, oscuro", "Native system look, dark", "Natūrali tamsi sistemos išvaizda", "系统原生深色外观", "Natywny ciemny wygląd systemu", "Нативний темний вигляд системи", "Yerel koyu sistem görünümü", "Nativer dunkler System-Look", "Apparence native du système, sombre")

# --------------------------------------------------------------- avisos y dialogos
add("Error de conexion", "Connection error", "Ryšio klaida", "连接错误", "Błąd połączenia", "Помилка з'єднання", "Bağlantı hatası", "Verbindungsfehler", "Erreur de connexion")
add("Sesion caducada, repite la accion", "Session expired, please try again", "Sesija baigėsi, bandykite dar kartą", "会话已过期，请重试", "Sesja wygasła, spróbuj ponownie", "Сесія завершилася, повторіть дію", "Oturum süresi doldu, tekrar deneyin", "Sitzung abgelaufen, bitte erneut versuchen", "Session expirée, réessayez")
add("Sesion caducada", "Session expired", "Sesija baigėsi", "会话已过期", "Sesja wygasła", "Сесія завершилася", "Oturum süresi doldu", "Sitzung abgelaufen", "Session expirée")
add("Codigo guardado", "Code saved", "Kodas išsaugotas", "密码已保存", "Kod zapisany", "Код збережено", "Kod kaydedildi", "Code gespeichert", "Code enregistré")
add("Los codigos no coinciden", "Codes do not match", "Kodai nesutampa", "两次输入不一致", "Kody się nie zgadzają", "Коди не збігаються", "Kodlar eşleşmiyor", "Codes stimmen nicht überein", "Les codes ne correspondent pas")
add("Usa entre 4 y 12 numeros", "Use between 4 and 12 digits", "Naudokite nuo 4 iki 12 skaitmenų", "请输入 4 到 12 位数字", "Użyj od 4 do 12 cyfr", "Використовуйте від 4 до 12 цифр", "4 ile 12 rakam arası kullan", "Verwende 4 bis 12 Ziffern", "Utilisez entre 4 et 12 chiffres")
add("PIN incorrecto", "Wrong PIN", "Neteisingas PIN", "PIN 错误", "Nieprawidłowy PIN", "Неправильний PIN", "Yanlış PIN", "Falsche PIN", "PIN incorrect")
add("Primero crea el codigo de seguridad", "Create the security code first", "Pirmiausia sukurkite saugos kodą", "请先创建安全码", "Najpierw utwórz kod bezpieczeństwa", "Спочатку створіть код безпеки", "Önce güvenlik kodunu oluştur", "Erstelle zuerst den Sicherheitscode", "Créez d'abord le code de sécurité")
add("El codigo ha cambiado. Escribelo otra vez.", "The code has changed. Type it again.", "Kodas pasikeitė. Įveskite jį dar kartą.", "密码已更改，请重新输入。", "Kod się zmienił. Wpisz go ponownie.", "Код змінився. Введіть його знову.", "Kod değişti. Tekrar yaz.", "Der Code hat sich geändert. Bitte neu eingeben.", "Le code a changé. Saisissez-le à nouveau.")
add("Huella activada", "Fingerprint enabled", "Pirštas įjungtas", "指纹已启用", "Odcisk włączony", "Відбиток увімкнено", "Parmak izi açıldı", "Fingerabdruck aktiviert", "Empreinte activée")
add("Huella desactivada", "Fingerprint disabled", "Pirštas išjungtas", "指纹已关闭", "Odcisk wyłączony", "Відбиток вимкнено", "Parmak izi kapatıldı", "Fingerabdruck deaktiviert", "Empreinte désactivée")
add("No se pudo activar la huella", "Could not enable the fingerprint", "Nepavyko įjungti piršto", "无法启用指纹", "Nie udało się włączyć odcisku", "Не вдалося увімкнути відбиток", "Parmak izi açılamadı", "Fingerabdruck konnte nicht aktiviert werden", "Impossible d'activer l'empreinte")
add("El portapapeles del PC esta vacio", "The PC clipboard is empty", "Kompiuterio iškarpinė tuščia", "电脑剪贴板为空", "Schowek PC jest pusty", "Буфер обміну ПК порожній", "PC panosu boş", "Die Zwischenablage des PCs ist leer", "Le presse-papiers du PC est vide")
add("Escribe o pega algo primero", "Type or paste something first", "Pirmiausia įrašykite arba įklijuokite", "请先输入或粘贴内容", "Najpierw wpisz lub wklej coś", "Спочатку введіть або вставте щось", "Önce bir şey yaz veya yapıştır", "Zuerst etwas eingeben oder einfügen", "Écrivez ou collez d'abord quelque chose")
add("Error al subir", "Upload error", "Įkėlimo klaida", "上传错误", "Błąd wysyłania", "Помилка завантаження", "Yükleme hatası", "Fehler beim Hochladen", "Erreur d'envoi")
add("Alertas guardadas", "Alerts saved", "Įspėjimai išsaugoti", "警报已保存", "Alerty zapisane", "Сповіщення збережено", "Uyarılar kaydedildi", "Warnungen gespeichert", "Alertes enregistrées")
add("Añade al menos un paso", "Add at least one step", "Pridėkite bent vieną veiksmą", "请至少添加一个步骤", "Dodaj co najmniej jeden krok", "Додайте хоча б один крок", "En az bir adım ekle", "Füge mindestens einen Schritt hinzu", "Ajoutez au moins une étape")
add("Maximo 20 pasos", "Maximum 20 steps", "Daugiausiai 20 veiksmų", "最多 20 个步骤", "Maksymalnie 20 kroków", "Максимум 20 кроків", "En fazla 20 adım", "Maximal 20 Schritte", "Maximum 20 étapes")
add("Pon entre 1 y 720 minutos", "Enter between 1 and 720 minutes", "Įveskite nuo 1 iki 720 minučių", "请输入 1 到 720 分钟", "Wpisz od 1 do 720 minut", "Введіть від 1 до 720 хвилин", "1 ile 720 dakika arası gir", "Gib 1 bis 720 Minuten ein", "Entrez entre 1 et 720 minutes")
add("Ponle un nombre al boton", "Give the button a name", "Pavadinkite mygtuką", "请为按钮命名", "Nadaj przyciskowi nazwę", "Дайте кнопці назву", "Düğmeye bir ad ver", "Gib der Taste einen Namen", "Donnez un nom au bouton")
add("Revisa el valor del paso", "Check the step value", "Patikrinkite veiksmo reikšmę", "请检查步骤数值", "Sprawdź wartość kroku", "Перевірте значення кроку", "Adım değerini kontrol et", "Prüfe den Wert des Schritts", "Vérifiez la valeur de l'étape")
add("Se ha cortado la imagen. Vuelve a pulsar Ver pantalla.", "The image stopped. Press View screen again.", "Vaizdas nutrūko. Paspauskite Rodyti ekraną dar kartą.", "画面已中断，请再次点击查看屏幕。", "Obraz przerwany. Naciśnij ponownie Pokaż ekran.", "Зображення обірвалося. Натисніть Показати екран ще раз.", "Görüntü kesildi. Ekranı gör düğmesine tekrar bas.", "Bild abgebrochen. Drücke erneut Bildschirm anzeigen.", "L'image s'est coupée. Appuyez à nouveau sur Voir l'écran.")
add("Codigo actual:", "Current code:", "Dabartinis kodas:", "当前密码：", "Obecny kod:", "Поточний код:", "Mevcut kod:", "Aktueller Code:", "Code actuel :")
add("Codigo de seguridad:", "Security code:", "Saugos kodas:", "安全码：", "Kod bezpieczeństwa:", "Код безпеки:", "Güvenlik kodu:", "Sicherheitscode:", "Code de sécurité :")
add("Codigo nuevo (4 a 12 numeros):", "New code (4 to 12 digits):", "Naujas kodas (nuo 4 iki 12 skaitmenų):", "新密码（4 到 12 位）：", "Nowy kod (4 do 12 cyfr):", "Новий код (від 4 до 12 цифр):", "Yeni kod (4-12 rakam):", "Neuer Code (4 bis 12 Ziffern):", "Nouveau code (4 à 12 chiffres) :")
add("Repite el codigo nuevo:", "Repeat the new code:", "Pakartokite naują kodą:", "重复新密码：", "Powtórz nowy kod:", "Повторіть новий код:", "Yeni kodu tekrarla:", "Neuen Code wiederholen:", "Répétez le nouveau code :")
add("PIN del panel:", "Panel PIN:", "Skydelio PIN:", "面板 PIN：", "PIN panelu:", "PIN панелі:", "Panel PIN'i:", "Panel-PIN:", "PIN du panneau :")
add("Borrar este boton?", "Delete this button?", "Ištrinti šį mygtuką?", "删除此按钮？", "Usunąć ten przycisk?", "Видалити цю кнопку?", "Bu düğme silinsin mi?", "Diese Taste löschen?", "Supprimer ce bouton ?")
add("Volver a mostrar los accesos originales?", "Show the original shortcuts again?", "Vėl rodyti pradines nuorodas?", "恢复显示原始快捷方式？", "Ponownie pokazać oryginalne skróty?", "Знову показати початкові ярлики?", "Özgün kısayollar tekrar gösterilsin mi?", "Die ursprünglichen Verknüpfungen wieder anzeigen?", "Réafficher les raccourcis d'origine ?")
add("El modo demo enseña la app con datos inventados. No se toca ningun PC. Entrar?", "Demo mode shows the app with made-up data. No PC is touched. Enter?", "Demo režimas rodo programą su išgalvotais duomenimis. Joks kompiuteris neliečiamas. Įeiti?", "演示模式用虚构数据展示应用，不会触碰任何电脑。进入？", "Tryb demo pokazuje aplikację na wymyślonych danych. Żaden PC nie jest ruszany. Wejść?", "Демо-режим показує програму з вигаданими даними. Жоден ПК не задіяно. Увійти?", "Demo modu uygulamayı uydurma verilerle gösterir. Hiçbir PC'ye dokunulmaz. Girilsin mi?", "Der Demo-Modus zeigt die App mit erfundenen Daten. Kein PC wird berührt. Starten?", "Le mode démo montre l'app avec des données fictives. Aucun PC n'est touché. Entrer ?")
add("Salir del modo demo y volver a tu PC?", "Exit demo mode and return to your PC?", "Išeiti iš demo režimo ir grįžti į savo kompiuterį?", "退出演示模式并返回你的电脑？", "Wyjść z trybu demo i wrócić do swojego PC?", "Вийти з демо-режиму й повернутися до свого ПК?", "Demo modundan çıkıp PC'ne dönülsün mü?", "Demo-Modus beenden und zum PC zurückkehren?", "Quitter le mode démo et revenir à votre PC ?")
add("Codigo de emparejamiento incorrecto. Lo ves en la ventana de HocicoOS en el PC.", "Wrong pairing code. You can see it in the HocicoOS window on the PC.", "Neteisingas susiejimo kodas. Jį matysite HocicoOS lange kompiuteryje.", "配对码错误。可在电脑上的 HocicoOS 窗口中看到。", "Nieprawidłowy kod parowania. Zobaczysz go w oknie HocicoOS na PC.", "Неправильний код спарювання. Його видно у вікні HocicoOS на ПК.", "Eşleştirme kodu yanlış. PC'deki HocicoOS penceresinde görebilirsin.", "Falscher Kopplungscode. Du siehst ihn im HocicoOS-Fenster am PC.", "Code d'appairage incorrect. Vous le voyez dans la fenêtre HocicoOS du PC.")
add("Copiado en el portapapeles del PC", "Copied to the PC clipboard", "Nukopijuota į kompiuterio iškarpinę", "已复制到电脑剪贴板", "Skopiowano do schowka PC", "Скопійовано в буфер обміну ПК", "PC panosuna kopyalandı", "In die PC-Zwischenablage kopiert", "Copié dans le presse-papiers du PC")
add("Codigo cambiado", "Code changed", "Kodas pakeistas", "密码已更改", "Kod zmieniony", "Код змінено", "Kod değiştirildi", "Code geändert", "Code modifié")
add("Texto vacio", "Empty text", "Tuščias tekstas", "文本为空", "Pusty tekst", "Порожній текст", "Metin boş", "Leerer Text", "Texte vide")
add("No hay nada que enviar", "Nothing to send", "Nėra ką siųsti", "没有可发送的内容", "Nie ma czego wysyłać", "Немає що надсилати", "Gönderilecek bir şey yok", "Nichts zu senden", "Rien à envoyer")
add("No llego ningun archivo", "No file arrived", "Negautas joks failas", "未收到文件", "Nie dotarł żaden plik", "Не надійшов жоден файл", "Hiç dosya gelmedi", "Keine Datei angekommen", "Aucun fichier reçu")
add("Carpeta abierta en el PC", "Folder opened on the PC", "Aplankas atidarytas kompiuteryje", "已在电脑上打开文件夹", "Folder otwarty na PC", "Теку відкрито на ПК", "PC'de klasör açıldı", "Ordner am PC geöffnet", "Dossier ouvert sur le PC")
add("Proceso protegido", "Protected process", "Apsaugotas procesas", "受保护的进程", "Proces chroniony", "Захищений процес", "Korumalı işlem", "Geschützter Prozess", "Processus protégé")
add("Conexion con el PC", "Connection to the PC", "Ryšys su kompiuteriu", "连接到电脑", "Połączenie z PC", "З'єднання з ПК", "PC bağlantısı", "Verbindung zum PC", "Connexion au PC")
add("Buscar programa (ej: steam, epic, chrome)", "Search apps (e.g. Steam, Epic, Chrome)", "Ieškoti programos (pvz.: Steam, Epic, Chrome)", "搜索程序（例如 Steam、Epic、Chrome）", "Szukaj programu (np. Steam, Epic, Chrome)", "Пошук програми (наприклад, Steam, Epic, Chrome)", "Uygulama ara (örn. Steam, Epic, Chrome)", "Programm suchen (z. B. Steam, Epic, Chrome)", "Rechercher une app (ex. : Steam, Epic, Chrome)")
add("Buscar programa instalado", "Search installed apps", "Ieškoti įdiegtos programos", "搜索已安装的程序", "Szukaj zainstalowanego programu", "Пошук встановленої програми", "Yüklü uygulama ara", "Installierte Programme suchen", "Rechercher une app installée")
add("Nombre (ej: Modo juego)", "Name (e.g. Game mode)", "Pavadinimas (pvz., žaidimų režimas)", "名称（例如：游戏模式）", "Nazwa (np. tryb gry)", "Назва (наприклад, ігровий режим)", "Ad (örn. Oyun modu)", "Name (z. B. Spielmodus)", "Nom (ex. : mode jeu)")
add("Minutos (1 a 720)", "Minutes (1 to 720)", "Minutės (nuo 1 iki 720)", "分钟（1 到 720）", "Minuty (od 1 do 720)", "Хвилини (від 1 до 720)", "Dakika (1-720)", "Minuten (1 bis 720)", "Minutes (de 1 à 720)")
add("Escribe o pega aqui el texto", "Type or paste text here", "Įrašykite arba įklijuokite tekstą čia", "在此输入或粘贴文本", "Wpisz lub wklej tekst tutaj", "Введіть або вставте текст сюди", "Metni buraya yaz veya yapıştır", "Text hier eingeben oder einfügen", "Écrivez ou collez le texte ici")
add("Escribe aqui y pulsa ENVIAR", "Type here and press SEND", "Įrašykite čia ir paspauskite SIŲSTI", "在此输入并点击发送", "Wpisz tutaj i naciśnij WYŚLIJ", "Введіть тут і натисніть НАДІСЛАТИ", "Buraya yaz ve GÖNDER'e bas", "Hier eingeben und SENDEN drücken", "Écrivez ici et appuyez sur ENVOYER")
add("Codigo de emparejamiento", "Pairing code", "Susiejimo kodas", "配对码", "Kod parowania", "Код спарювання", "Eşleştirme kodu", "Kopplungscode", "Code d'appairage")
add("Codigo", "Code", "Kodas", "密码", "Kod", "Код", "Kod", "Code", "Code")
add("Repite el codigo", "Repeat the code", "Pakartokite kodą", "重复密码", "Powtórz kod", "Повторіть код", "Kodu tekrarla", "Code wiederholen", "Répétez le code")
add("Maximo 20 letras", "Maximum 20 characters", "Daugiausiai 20 simbolių", "最多 20 个字符", "Maksymalnie 20 znaków", "Максимум 20 символів", "En fazla 20 karakter", "Maximal 20 Zeichen", "20 caractères maximum")
add("Escribe o dicta una orden", "Type or speak a command", "Įrašykite arba pasakykite komandą", "输入或说出命令", "Wpisz lub wypowiedz polecenie", "Введіть або промовте команду", "Komut yaz veya söyle", "Befehl eingeben oder sprechen", "Écrivez ou dictez une commande")
add("MODO DEMO · datos simulados", "DEMO MODE · simulated data", "DEMO REŽIMAS · imituojami duomenys", "演示模式 · 模拟数据", "TRYB DEMO · dane symulowane", "ДЕМО-РЕЖИМ · тестові дані", "DEMO MODU · simüle veriler", "DEMO-MODUS · simulierte Daten", "MODE DÉMO · données simulées")
add("Aun no hay datos, espera unos segundos.", "No data yet; wait a few seconds.", "Duomenų dar nėra, palaukite kelias sekundes.", "暂无数据，请稍等几秒。", "Brak danych, poczekaj kilka sekund.", "Даних ще немає, зачекайте кілька секунд.", "Henüz veri yok, birkaç saniye bekle.", "Noch keine Daten; warte ein paar Sekunden.", "Pas encore de données, patientez quelques secondes.")
add("Aun no hay pasos. Elige uno abajo y pulsa AÑADIR.", "No steps yet. Choose one below and press ADD.", "Veiksmų dar nėra. Pasirinkite vieną žemiau ir paspauskite PRIDĖTI.", "还没有步骤。请在下方选择并点击添加。", "Brak kroków. Wybierz jeden poniżej i naciśnij DODAJ.", "Кроків ще немає. Виберіть нижче й натисніть ДОДАТИ.", "Henüz adım yok. Aşağıdan seçip EKLE'ye bas.", "Noch keine Schritte. Wähle unten einen aus und drücke HINZUFÜGEN.", "Aucune étape. Choisissez-en une ci-dessous et appuyez sur AJOUTER.")
add("Bajar", "Download", "Atsisiųsti", "下载", "Pobierz", "Завантажити", "İndir", "Herunterladen", "Télécharger")
add("Del tema", "From theme", "Pagal temą", "跟随主题", "Z motywu", "За темою", "Temadan", "Vom Design", "Du thème")
add("Ejecutando...", "Running...", "Vykdoma...", "正在执行...", "Wykonywanie...", "Виконується...", "Çalıştırılıyor...", "Wird ausgeführt...", "Exécution...")
add("Escuchando...", "Listening...", "Klausoma...", "正在聆听...", "Nasłuchiwanie...", "Слухаю...", "Dinleniyor...", "Höre zu...", "Écoute...")
add("La carpeta esta vacia. Sube algo o copia archivos en PanelPC_Archivos del PC.", "The folder is empty. Upload something or copy files to the PC's PanelPC_Archivos folder.", "Aplankas tuščias. Įkelkite failų arba nukopijuokite juos į kompiuterio PanelPC_Archivos aplanką.", "文件夹为空。请上传文件或将文件复制到电脑的 PanelPC_Archivos 文件夹。", "Folder jest pusty. Prześlij coś lub skopiuj pliki do folderu PanelPC_Archivos na PC.", "Тека порожня. Завантажте файли або скопіюйте їх у PanelPC_Archivos на ПК.", "Klasör boş. Bir şey yükle veya PC'deki PanelPC_Archivos klasörüne dosya kopyala.", "Der Ordner ist leer. Lade etwas hoch oder kopiere Dateien in den PanelPC_Archivos-Ordner des PCs.", "Le dossier est vide. Envoyez un fichier ou copiez-en dans le dossier PanelPC_Archivos du PC.")
add("Restaurar originales", "Restore defaults", "Atkurti pradinius", "恢复默认", "Przywróć domyślne", "Відновити початкові", "Varsayılanları geri yükle", "Originale wiederherstellen", "Restaurer les valeurs d'origine")
add("sin conexión", "offline", "neprisijungta", "离线", "brak połączenia", "немає з'єднання", "bağlantı yok", "offline", "hors connexion")
add("cargando", "loading", "kraunama", "加载中", "ładowanie", "завантаження", "yükleniyor", "wird geladen", "chargement")
add("Cargando", "Charging", "Įkraunama", "正在充电", "Ładowanie", "Заряджається", "Şarj oluyor", "Wird geladen", "En charge")
add("Cargada", "Charged", "Įkrauta", "已充满", "Naładowana", "Заряджена", "Dolu", "Geladen", "Chargée")
add("Enchufado", "Plugged in", "Prijungta prie maitinimo", "已接通电源", "Podłączona", "Підключено до живлення", "Prize takılı", "Angeschlossen", "Branchée")
add("Con bateria", "On battery", "Naudoja bateriją", "使用电池", "Na baterii", "Від батареї", "Pilde", "Akkubetrieb", "Sur batterie")
add("Entrando", "Drawing power", "Naudoja energiją", "正在耗电", "Pobór energii", "Споживання", "Güç tüketiyor", "Energieaufnahme", "Consommation")
add("Error de conexión", "Connection error", "Ryšio klaida", "连接错误", "Błąd połączenia", "Помилка з'єднання", "Bağlantı hatası", "Verbindungsfehler", "Erreur de connexion")
add("No se pudo activar el micrófono", "Could not activate the microphone", "Nepavyko įjungti mikrofono", "无法启用麦克风", "Nie udało się włączyć mikrofonu", "Не вдалося увімкнути мікрофон", "Mikrofon etkinleştirilemedi", "Mikrofon konnte nicht aktiviert werden", "Impossible d'activer le micro")
add("ALERTA:", "ALERT:", "ĮSPĖJIMAS:", "警报：", "ALERT:", "УВАГА:", "UYARI:", "ALARM:", "ALERTE :")
add(" (toca para silenciar 1 min)", " (tap to silence for 1 min)", " (palieskite, kad nutildytumėte 1 min.)", "（轻点可静音 1 分钟）", " (dotknij, aby wyciszyć na 1 min)", " (торкніться, щоб вимкнути звук на 1 хв)", " (1 dk susturmak için dokun)", " (tippen, um 1 Min. stummzuschalten)", " (touchez pour couper 1 min)")
add("Intensidad de la vibracion:", "Vibration strength:", "Vibracijos stiprumas:", "振动强度：", "Siła wibracji:", "Сила вібрації:", "Titreşim gücü:", "Vibrationsstärke:", "Intensité de la vibration :")
add("Demo:", "Demo:", "Demo:", "演示：", "Demo:", "Демо:", "Demo:", "Demo:", "Démo :")
add(" se descargaria al movil", " would be downloaded to your phone", " būtų atsisiųsta į telefoną", " 将下载到手机", " zostanie pobrany na telefon", " буде завантажено на телефон", " telefona indirilirdi", " würde auf das Handy geladen", " serait téléchargé sur le téléphone")
add("Pulsa HABLAR y dime una orden. Di \"ayuda\" para ver ejemplos.", "Press SPEAK and give a command. Say \"help\" to see examples.", "Paspauskite KALBĖTI ir ištarkite komandą. Pasakykite „pagalba“, kad pamatytumėte pavyzdžius.", "点击“说话”并下达命令。说“帮助”查看示例。", "Naciśnij MÓW i wypowiedz polecenie. Powiedz „pomoc”, aby zobaczyć przykłady.", "Натисніть ГОВОРИТИ й скажіть команду. Скажіть «допомога», щоб побачити приклади.", "KONUŞ'a basıp komut ver. Örnekler için \"yardım\" de.", "Drücke SPRECHEN und gib einen Befehl. Sage „Hilfe“ für Beispiele.", "Appuyez sur PARLER et donnez un ordre. Dites « aide » pour voir des exemples.")
add("Dicta con el micro de tu teclado y pulsa ENVIAR. Di \"ayuda\" para ver ejemplos.", "Dictate with your keyboard mic and press SEND. Say \"help\" to see examples.", "Diktuokite klaviatūros mikrofonu ir paspauskite SIŲSTI. Pasakykite „pagalba“, kad pamatytumėte pavyzdžius.", "使用键盘麦克风听写并点击发送。说“帮助”查看示例。", "Dyktuj przez mikrofon klawiatury i naciśnij WYŚLIJ. Powiedz „pomoc”, aby zobaczyć przykłady.", "Продиктуйте через мікрофон клавіатури й натисніть НАДІСЛАТИ. Скажіть «допомога», щоб побачити приклади.", "Klavye mikrofonuyla dikte et ve GÖNDER'e bas. Örnekler için \"yardım\" de.", "Diktiere mit dem Tastaturmikrofon und drücke SENDEN. Sage „Hilfe“ für Beispiele.", "Dictez avec le micro du clavier et appuyez sur ENVOYER. Dites « aide » pour voir des exemples.")
add("¡A PATAZOS!", "PAWING IT ON!", "UŽKURIUOJA LETENĖLĖMIS!", "爪爪猛拍开机！", "ŁAPĄ WŁĄCZA!", "ВМИКАЄ ЛАПОЮ!", "PATİLERİYLE AÇIYOR!", "MIT PFOTENPOWER!", "À COUPS DE PATTE !")
add("Un perrito enciende el ordenador a patazos con humor.", "A little dog comically paws the computer on.", "Šuniukas linksmai letenėlėmis įjungia kompiuterį.", "小狗搞笑地用爪子拍开电脑。", "Piesek zabawnie uruchamia komputer łapką.", "Песик кумедно вмикає комп'ютер лапою.", "Minik köpek bilgisayarı komikçe patisiyle açıyor.", "Ein kleiner Hund schaltet den Computer mit Pfotenhumor ein.", "Un petit chien allume l'ordinateur à coups de patte, avec humour.")
add(": lo ves en la ventana de HocicoOS del PC.", ": you can see it in the HocicoOS window on the PC.", ": jį matysite HocicoOS lange kompiuteryje.", "：可在电脑上的 HocicoOS 窗口中看到。", ": zobaczysz go w oknie HocicoOS na PC.", ": його видно у вікні HocicoOS на ПК.", ": PC'deki HocicoOS penceresinde görürsün.", ": du siehst ihn im HocicoOS-Fenster am PC.", ": vous le voyez dans la fenêtre HocicoOS du PC.")
add("Los comandos de voz se procesan en español.", "Voice commands are currently processed in Spanish.", "Balso komandos šiuo metu apdorojamos ispanų kalba.", "语音命令目前以西班牙语处理。", "Polecenia głosowe są obecnie rozpoznawane po hiszpańsku.", "Голосові команди наразі обробляються іспанською.", "Sesli komutlar şu anda İspanyolca işleniyor.", "Sprachbefehle werden derzeit auf Spanisch verarbeitet.", "Les commandes vocales sont actuellement traitées en espagnol.")
add("Licencia PolyForm Noncommercial 1.0.0", "PolyForm Noncommercial 1.0.0 License", "PolyForm Noncommercial 1.0.0 licencija", "PolyForm Noncommercial 1.0.0 许可证", "Licencja PolyForm Noncommercial 1.0.0", "Ліцензія PolyForm Noncommercial 1.0.0", "PolyForm Noncommercial 1.0.0 Lisansı", "PolyForm Noncommercial 1.0.0 Lizenz", "Licence PolyForm Noncommercial 1.0.0")
add("Sin conexion", "Offline", "Nėra ryšio", "连接已断开", "Brak połączenia", "Немає зв'язку", "Bağlantı yok", "Keine Verbindung", "Hors connexion")
add("Ultimo dato recibido:", "Last data received:", "Paskutiniai duomenys gauti:", "最近收到的数据：", "Ostatnie dane odebrano:", "Останні дані отримано:", "Son alınan veri:", "Letzte Daten empfangen:", "Dernières données reçues :")
add("Nunca", "Never", "Niekada", "从未", "Nigdy", "Ніколи", "Hiç", "Nie", "Jamais")
add("Cerrar todas las sesiones", "Sign out all sessions", "Atjungti visas sesijas", "退出所有会话", "Wyloguj wszystkie sesje", "Завершити всі сеанси", "Tüm oturumları kapat", "Alle Sitzungen abmelden", "Fermer toutes les sessions")
add("Escribe tu PIN para cerrar todas las sesiones:", "Enter your PIN to sign out all sessions:", "Įveskite PIN, kad atjungtumėte visas sesijas:", "输入 PIN 以退出所有会话：", "Wpisz PIN, aby wylogować wszystkie sesje:", "Введіть PIN, щоб завершити всі сеанси:", "Tüm oturumları kapatmak için PIN'i yaz:", "Gib deine PIN ein, um alle Sitzungen abzumelden:", "Saisissez le PIN pour fermer toutes les sessions :")
add("Todas las sesiones se cerraron. Inicia sesion de nuevo.", "All sessions were signed out. Sign in again.", "Visos sesijos atjungtos. Prisijunkite dar kartą.", "所有会话已退出，请重新登录。", "Wylogowano wszystkie sesje. Zaloguj się ponownie.", "Усі сеанси завершено. Увійдіть знову.", "Tüm oturumlar kapatıldı. Yeniden giriş yap.", "Alle Sitzungen wurden abgemeldet. Melde dich erneut an.", "Toutes les sessions sont fermées. Reconnectez-vous.")
add("Todas las sesiones se cerraron (demo)", "All sessions were signed out (demo)", "Visos sesijos atjungtos (demo)", "所有会话已退出（演示）", "Wylogowano wszystkie sesje (demo)", "Усі сеанси завершено (демо)", "Tüm oturumlar kapatıldı (demo)", "Alle Sitzungen wurden abgemeldet (Demo)", "Toutes les sessions sont fermées (démo)")
add("Descarga simulada", "Simulated download", "Imituojamas atsisiuntimas", "模拟下载", "Symulowane pobieranie", "Імітація завантаження", "Simüle indirme", "Simulierter Download", "Téléchargement simulé")
add("Direccion copiada", "Address copied", "Adresas nukopijuotas", "地址已复制", "Skopiowano adres", "Адресу скопійовано", "Adres kopyalandı", "Adresse kopiert", "Adresse copiée")
add("No hay una dirección del PC para copiar", "There is no PC address to copy", "Nėra kompiuterio adreso, kurį būtų galima kopijuoti", "没有可复制的电脑地址", "Brak adresu PC do skopiowania", "Немає адреси ПК для копіювання", "Kopyalanacak PC adresi yok", "Keine PC-Adresse zum Kopieren vorhanden", "Aucune adresse du PC à copier")
add("Copia la direccion del PC:", "Copy the PC address:", "Nukopijuokite kompiuterio adresą:", "复制电脑地址：", "Skopiuj adres PC:", "Скопіюйте адресу ПК:", "PC adresini kopyala:", "Kopiere die PC-Adresse:", "Copiez l'adresse du PC :")
add("Token de descarga caducado o ya utilizado", "Download token expired or already used", "Atsisiuntimo žetonas nebegalioja arba jau panaudotas", "下载令牌已过期或已使用", "Token pobierania wygasł lub został już użyty", "Токен завантаження прострочений або вже використаний", "İndirme belirtecinin süresi doldu veya kullanıldı", "Download-Token abgelaufen oder bereits verwendet", "Jeton de téléchargement expiré ou déjà utilisé")
add("Automático", "Automatic", "Automatinis", "自动", "Automatyczny", "Автоматично", "Otomatik", "Automatisch", "Automatique")
add("Sigue el aspecto claro u oscuro del sistema", "Follows your system light or dark appearance", "Prisitaiko prie šviesios arba tamsios sistemos išvaizdos", "跟随系统的浅色或深色外观", "Dopasowuje się do jasnego lub ciemnego wyglądu systemu", "Відповідає світлому або темному вигляду системи", "Sistemin açık veya koyu görünümünü izler", "Folgt dem hellen oder dunklen Systemdesign", "Suit l'apparence claire ou sombre du système")

# --------------------------------------------------------------- refrigeracion y novedades
add("Refrigeracion", "Cooling", "Aušinimas", "散热", "Chłodzenie", "Охолодження", "Soğutma", "Kühlung", "Refroidissement")
add("Turbo enfriar", "Turbo cool", "Turbo aušinimas", "极速降温", "Turbo chłodzenie", "Турбо-охолодження", "Turbo soğutma", "Turbo-Kühlung", "Turbo refroidir")
add("10 min", "10 min", "10 min.", "10 分钟", "10 min", "10 хв", "10 dk", "10 Min.", "10 min")
add("1 h", "1 h", "1 val.", "1 小时", "1 godz.", "1 год", "1 sa", "1 Std.", "1 h")
add("Sin limite", "No limit", "Be ribų", "不限时", "Bez limitu", "Без обмеження", "Süresiz", "Ohne Limit", "Sans limite")
add("Temperatura CPU", "CPU temperature", "CPU temperatūra", "CPU 温度", "Temperatura CPU", "Температура CPU", "CPU sıcaklığı", "CPU-Temperatur", "Température CPU")
add("Ventiladores", "Fans", "Ventiliatoriai", "风扇", "Wentylatory", "Вентилятори", "Fanlar", "Lüfter", "Ventilateurs")
add("Temperatura (ultimos 10 min)", "Temperature (last 10 min)", "Temperatūra (paskutinės 10 min.)", "温度（最近 10 分钟）", "Temperatura (ostatnie 10 min)", "Температура (останні 10 хв)", "Sıcaklık (son 10 dk)", "Temperatur (letzte 10 Min.)", "Température (10 dernières min)")
add("Ventiladores (rpm)", "Fans (rpm)", "Ventiliatoriai (rpm)", "风扇（rpm）", "Wentylatory (rpm)", "Вентилятори (об/хв)", "Fanlar (rpm)", "Lüfter (U/min)", "Ventilateurs (tr/min)")
add("Automatico", "Automatic", "Automatinis", "自动", "Automatyczny", "Автоматично", "Otomatik", "Automatisch", "Automatique")
add("Manual", "Manual", "Rankinis", "手动", "Ręczny", "Вручну", "Manuel", "Manuell", "Manuel")
add("Maximo", "Maximum", "Maksimalus", "最大", "Maksimum", "Максимум", "Maksimum", "Maximum", "Maximum")
add("Velocidad manual", "Manual speed", "Rankinis greitis", "手动转速", "Prędkość ręczna", "Ручна швидкість", "Manuel hız", "Manuelle Drehzahl", "Vitesse manuelle")
add("Guardian termico", "Thermal guard", "Terminis sargas", "温度守护", "Strażnik termiczny", "Термозахист", "Termal koruma", "Thermowächter", "Garde thermique")
add("Activar Turbo enfriar solo si la CPU pasa de", "Turn on Turbo cool only if the CPU goes over", "Įjungti turbo aušinimą tik jei CPU viršija", "仅当 CPU 超过时开启极速降温", "Włącz turbo chłodzenie tylko, gdy CPU przekroczy", "Вмикати турбо-охолодження, лише якщо CPU перевищує", "Turbo soğutmayı yalnızca CPU şunu aşarsa aç:", "Turbo-Kühlung nur einschalten, wenn die CPU übersteigt", "Activer le turbo refroidir seulement si le CPU dépasse")
add("°C y volver a automatico cuando se enfrie", "°C and go back to automatic when it cools down", "°C ir grįžti į automatinį, kai atvės", "°C 并在降温后恢复自动", "°C i wrócić do automatycznego po ochłodzeniu", "°C і повернутися до автоматичного після охолодження", "°C ve soğuyunca otomatiğe dön", "°C und bei Abkühlung wieder auf automatisch", "°C et revenir en automatique après refroidissement")
add("Activar control de ventiladores en este Mac", "Enable fan control on this Mac", "Įjungti ventiliatorių valdymą šiame Mac", "在此 Mac 上启用风扇控制", "Włącz sterowanie wentylatorami na tym Macu", "Увімкнути керування вентиляторами на цьому Mac", "Bu Mac'te fan kontrolünü aç", "Lüftersteuerung auf diesem Mac aktivieren", "Activer le contrôle des ventilateurs sur ce Mac")
add("Al cerrar el panel, al acabarse el tiempo o si la CPU pasa de 95 °C en manual, todo vuelve solo a lo seguro.",
    "When the panel closes, the time runs out, or the CPU goes over 95 °C in manual mode, everything returns to safe defaults.",
    "Uždarius panelę, pasibaigus laikui arba jei CPU rankiniu režimu viršija 95 °C, viskas grįžta į saugų režimą.",
    "关闭面板、时间用完或手动模式下 CPU 超过 95 °C 时，一切都会自动恢复安全设置。",
    "Po zamknięciu panelu, upływie czasu lub gdy CPU przekroczy 95 °C w trybie ręcznym, wszystko wraca do bezpiecznych ustawień.",
    "Після закриття панелі, завершення часу або якщо CPU в ручному режимі перевищує 95 °C, усе повертається до безпечних налаштувань.",
    "Panel kapanınca, süre bitince veya manuel modda CPU 95 °C'yi geçerse her şey güvenli ayarlara döner.",
    "Beim Schließen des Panels, nach Ablauf der Zeit oder wenn die CPU im manuellen Modus 95 °C übersteigt, wird alles auf sicher zurückgesetzt.",
    "À la fermeture du panneau, à la fin du temps ou si le CPU dépasse 95 °C en manuel, tout revient aux réglages sûrs.")
add("Copiar direccion", "Copy address", "Kopijuoti adresą", "复制地址", "Kopiuj adres", "Копіювати адресу", "Adresi kopyala", "Adresse kopieren", "Copier l'adresse")
add("Vincular un movil (codigo QR)", "Link a phone (QR code)", "Susieti telefoną (QR kodas)", "连接手机（二维码）", "Połącz telefon (kod QR)", "Підключити телефон (QR-код)", "Telefonu bağla (QR kod)", "Handy verbinden (QR-Code)", "Lier un téléphone (code QR)")
add("Suelta para mandarlo al ordenador", "Drop to send it to the computer", "Paleiskite, kad nusiųstumėte į kompiuterį", "松开即发送到电脑", "Upuść, aby wysłać do komputera", "Відпустіть, щоб надіслати на комп'ютер", "Bilgisayara göndermek için bırak", "Loslassen, um es an den Computer zu senden", "Déposez pour l'envoyer à l'ordinateur")
add("Turbo enfriar activo - toca para quitarlo", "Turbo cool on - tap to turn it off", "Turbo aušinimas įjungtas – palieskite, kad išjungtumėte", "极速降温已开启 - 点击关闭", "Turbo chłodzenie włączone - dotknij, aby wyłączyć", "Турбо-охолодження увімкнено – торкніться, щоб вимкнути", "Turbo soğutma açık - kapatmak için dokun", "Turbo-Kühlung an – zum Ausschalten tippen", "Turbo refroidir actif - touchez pour l'arrêter")
add("Toca para controlar los ventiladores", "Tap to control the fans", "Palieskite, kad valdytumėte ventiliatorius", "点击控制风扇", "Dotknij, aby sterować wentylatorami", "Торкніться, щоб керувати вентиляторами", "Fanları kontrol etmek için dokun", "Tippen, um die Lüfter zu steuern", "Touchez pour contrôler les ventilateurs")
add("Para mover los ventiladores del Mac hay que darle permiso una vez en el propio Mac: abre HocicoOS > Mas opciones > Activar control de ventiladores. Mientras, el Turbo enfriar solo baja el consumo.",
    "To move the Mac fans you must grant permission once on the Mac itself: open HocicoOS > More options > Enable fan control. Until then, Turbo cool only lowers power use.",
    "Kad galėtumėte valdyti Mac ventiliatorius, vieną kartą suteikite leidimą pačiame Mac: atidarykite HocicoOS > Daugiau parinkčių > Įjungti ventiliatorių valdymą. Kol kas turbo aušinimas tik sumažina energijos naudojimą.",
    "要调节 Mac 风扇转速，需先在 Mac 上授权一次：打开 HocicoOS > 更多选项 > 启用风扇控制。在此之前，极速降温只会降低功耗。",
    "Aby sterować wentylatorami Maca, trzeba raz udzielić uprawnienia na samym Macu: otwórz HocicoOS > Więcej opcji > Włącz sterowanie wentylatorami. Do tego czasu turbo chłodzenie tylko obniża pobór energii.",
    "Щоб керувати вентиляторами Mac, потрібно один раз надати дозвіл на самому Mac: відкрийте HocicoOS > Більше опцій > Увімкнути керування вентиляторами. Поки що турбо-охолодження лише знижує споживання.",
    "Mac fanlarını hareket ettirmek için Mac'in kendisinde bir kez izin vermelisin: HocicoOS > Daha fazla seçenek > Fan kontrolünü aç. O zamana kadar Turbo soğutma yalnızca güç tüketimini düşürür.",
    "Um die Lüfter des Macs zu steuern, musst du einmal auf dem Mac selbst die Erlaubnis geben: HocicoOS > Mehr Optionen > Lüftersteuerung aktivieren. Bis dahin senkt Turbo-Kühlung nur den Stromverbrauch.",
    "Pour régler les ventilateurs du Mac, il faut l'autoriser une fois sur le Mac : ouvrez HocicoOS > Plus d'options > Activer le contrôle des ventilateurs. En attendant, le turbo refroidir réduit seulement la consommation.")
add("Para ver y mover los ventiladores abre LibreHardwareMonitor como administrador con Options > Remote Web Server > Run. Sin el, el Turbo enfriar baja el consumo de la CPU.",
    "To see and move the fans, open LibreHardwareMonitor as administrator with Options > Remote Web Server > Run. Without it, Turbo cool lowers CPU power use.",
    "Kad matytumėte ir valdytumėte ventiliatorius, atidarykite LibreHardwareMonitor kaip administratorius: Options > Remote Web Server > Run. Be jo turbo aušinimas sumažina CPU energijos naudojimą.",
    "要查看和调节风扇，请以管理员身份打开 LibreHardwareMonitor，并选择 Options > Remote Web Server > Run。没有它，极速降温只会降低 CPU 功耗。",
    "Aby zobaczyć i sterować wentylatorami, otwórz LibreHardwareMonitor jako administrator i wybierz Options > Remote Web Server > Run. Bez tego turbo chłodzenie obniża pobór energii CPU.",
    "Щоб бачити й керувати вентиляторами, відкрийте LibreHardwareMonitor від імені адміністратора: Options > Remote Web Server > Run. Без нього турбо-охолодження знижує споживання CPU.",
    "Fanları görmek ve hareket ettirmek için LibreHardwareMonitor'ü yönetici olarak aç ve Options > Remote Web Server > Run seç. O olmadan Turbo soğutma CPU güç tüketimini düşürür.",
    "Um Lüfter zu sehen und zu steuern, öffne LibreHardwareMonitor als Administrator mit Options > Remote Web Server > Run. Ohne ihn senkt Turbo-Kühlung den CPU-Stromverbrauch.",
    "Pour voir et régler les ventilateurs, ouvrez LibreHardwareMonitor en administrateur avec Options > Remote Web Server > Run. Sans lui, le turbo refroidir réduit la consommation du CPU.")
add("Este PC no deja controlar los ventiladores desde Windows (pasa en muchos portatiles). El Turbo enfriar bajara el consumo de la CPU para que se caliente menos.",
    "This PC does not allow fan control from Windows (common on many laptops). Turbo cool will lower CPU power use so it heats less.",
    "Šis kompiuteris neleidžia valdyti ventiliatorių iš Windows (dažna daugelyje nešiojamųjų). Turbo aušinimas sumažins CPU energijos naudojimą, kad mažiau kaistų.",
    "此电脑不允许从 Windows 控制风扇（许多笔记本如此）。极速降温会降低 CPU 功耗以减少发热。",
    "Ten PC nie pozwala sterować wentylatorami z Windows (częste w laptopach). Turbo chłodzenie obniży pobór energii CPU, aby mniej się grzał.",
    "Цей ПК не дозволяє керувати вентиляторами з Windows (часте в ноутбуках). Турбо-охолодження знизить споживання CPU, щоб він менше нагрівався.",
    "Bu PC, Windows'tan fan kontrolüne izin vermiyor (birçok dizüstünde olur). Turbo soğutma, daha az ısınması için CPU güç tüketimini düşürür.",
    "Dieser PC erlaubt keine Lüftersteuerung unter Windows (bei vielen Laptops üblich). Turbo-Kühlung senkt den CPU-Stromverbrauch, damit er weniger heiß wird.",
    "Ce PC ne permet pas de contrôler les ventilateurs depuis Windows (fréquent sur les portables). Le turbo refroidir réduira la consommation du CPU pour qu'il chauffe moins.")
add("Mira la pantalla del Mac: te pedira la contrasena", "Watch the Mac screen: it will ask for your password", "Žiūrėkite į Mac ekraną: jis paprašys slaptažodžio", "请看 Mac 屏幕：会要求输入密码", "Patrz na ekran Maca: poprosi o hasło", "Дивіться на екран Mac: він попросить пароль", "Mac ekranına bak: parola isteyecek", "Schau auf den Mac-Bildschirm: Es wird nach dem Passwort fragen", "Regardez l'écran du Mac : il demandera le mot de passe")
add("Turbo enfriar activado: ventiladores al maximo, CPU en bajo consumo.", "Turbo cool on: fans at maximum, CPU in low power.", "Turbo aušinimas įjungtas: ventiliatoriai maksimaliai, CPU taupiai.", "极速降温已开启：风扇最大，CPU 低功耗。", "Turbo chłodzenie włączone: wentylatory na maksimum, CPU w trybie oszczędnym.", "Турбо-охолодження увімкнено: вентилятори на максимум, CPU в економному режимі.", "Turbo soğutma açık: fanlar maksimumda, CPU düşük güçte.", "Turbo-Kühlung an: Lüfter auf Maximum, CPU im Stromsparmodus.", "Turbo refroidir activé : ventilateurs au maximum, CPU en basse consommation.")
add("Ventiladores en automatico.", "Fans set to automatic.", "Ventiliatoriai automatiniame režime.", "风扇已设为自动。", "Wentylatory w trybie automatycznym.", "Вентилятори в автоматичному режимі.", "Fanlar otomatikte.", "Lüfter auf automatisch.", "Ventilateurs en automatique.")
add("Hecho.", "Done.", "Atlikta.", "完成。", "Gotowe.", "Готово.", "Tamam.", "Erledigt.", "Fait.")
add("Guardian termico desactivado.", "Thermal guard off.", "Terminis sargas išjungtas.", "温度守护已关闭。", "Strażnik termiczny wyłączony.", "Термозахист вимкнено.", "Termal koruma kapalı.", "Thermowächter aus.", "Garde thermique désactivée.")
add("Hazlo en el propio Mac: HocicoOS > Mas opciones > Activar control de ventiladores.", "Do it on the Mac itself: HocicoOS > More options > Enable fan control.", "Darykite tai pačiame Mac: HocicoOS > Daugiau parinkčių > Įjungti ventiliatorių valdymą.", "请在 Mac 本机操作：HocicoOS > 更多选项 > 启用风扇控制。", "Zrób to na samym Macu: HocicoOS > Więcej opcji > Włącz sterowanie wentylatorami.", "Зробіть це на самому Mac: HocicoOS > Більше опцій > Увімкнути керування вентиляторами.", "Bunu Mac'in kendisinde yap: HocicoOS > Daha fazla seçenek > Fan kontrolünü aç.", "Mach das auf dem Mac selbst: HocicoOS > Mehr Optionen > Lüftersteuerung aktivieren.", "Faites-le sur le Mac lui-même : HocicoOS > Plus d'options > Activer le contrôle des ventilateurs.")
add("Valores no validos", "Invalid values", "Neteisingos reikšmės", "数值无效", "Nieprawidłowe wartości", "Недійсні значення", "Geçersiz değerler", "Ungültige Werte", "Valeurs invalides")
add("Modo no valido.", "Invalid mode.", "Neteisingas režimas.", "模式无效。", "Nieprawidłowy tryb.", "Недійсний режим.", "Geçersiz mod.", "Ungültiger Modus.", "Mode invalide.")
add("Este ordenador no deja mover los ventiladores.", "This computer does not allow moving the fans.", "Šis kompiuteris neleidžia valdyti ventiliatorių.", "此电脑不允许调节风扇。", "Ten komputer nie pozwala sterować wentylatorami.", "Цей комп'ютер не дозволяє керувати вентиляторами.", "Bu bilgisayar fanları hareket ettirmeye izin vermiyor.", "Dieser Computer erlaubt keine Lüftersteuerung.", "Cet ordinateur ne permet pas de régler les ventilateurs.")
add("Instalacion cancelada.", "Installation cancelled.", "Įdiegimas atšauktas.", "安装已取消。", "Anulowano instalację.", "Встановлення скасовано.", "Kurulum iptal edildi.", "Installation abgebrochen.", "Installation annulée.")
add("Listo: ya puedes controlar los ventiladores.", "Done: you can control the fans now.", "Paruošta: dabar galite valdyti ventiliatorius.", "完成：现在可以控制风扇了。", "Gotowe: możesz już sterować wentylatorami.", "Готово: тепер можна керувати вентиляторами.", "Hazır: artık fanları kontrol edebilirsin.", "Fertig: Du kannst die Lüfter jetzt steuern.", "Terminé : vous pouvez contrôler les ventilateurs.")
add("No encuentro el ayudante dentro de HocicoOS.app. Reinstala HocicoOS.", "I can't find the helper inside HocicoOS.app. Reinstall HocicoOS.", "Nerandu pagalbinės programos HocicoOS.app viduje. Įdiekite HocicoOS iš naujo.", "在 HocicoOS.app 中找不到辅助程序，请重新安装 HocicoOS。", "Nie znaleziono pomocnika w HocicoOS.app. Zainstaluj HocicoOS ponownie.", "Не знайдено помічника в HocicoOS.app. Перевстановіть HocicoOS.", "HocicoOS.app içinde yardımcıyı bulamıyorum. HocicoOS'u yeniden kur.", "Der Helfer in HocicoOS.app wurde nicht gefunden. Installiere HocicoOS neu.", "Je ne trouve pas l'assistant dans HocicoOS.app. Réinstallez HocicoOS.")
add("Se instalo pero no responde. Prueba a reiniciar HocicoOS.", "It installed but does not respond. Try restarting HocicoOS.", "Įdiegta, bet neatsako. Pabandykite paleisti HocicoOS iš naujo.", "已安装但无响应。请尝试重启 HocicoOS。", "Zainstalowano, ale nie odpowiada. Spróbuj uruchomić HocicoOS ponownie.", "Встановлено, але не відповідає. Спробуйте перезапустити HocicoOS.", "Kuruldu ama yanıt vermiyor. HocicoOS'u yeniden başlatmayı dene.", "Installiert, antwortet aber nicht. Starte HocicoOS neu.", "Installé mais sans réponse. Essayez de redémarrer HocicoOS.")
add("Se acabo el tiempo: ventiladores en automatico.", "Time is up: fans back to automatic.", "Laikas baigėsi: ventiliatoriai automatiniame režime.", "时间到：风扇恢复自动。", "Czas minął: wentylatory w trybie automatycznym.", "Час вичерпано: вентилятори в автоматичному режимі.", "Süre doldu: fanlar otomatiğe döndü.", "Zeit abgelaufen: Lüfter wieder automatisch.", "Temps écoulé : ventilateurs en automatique.")
add("Vuelto a automatico.", "Back to automatic.", "Grįžta į automatinį.", "已恢复自动。", "Wrócono do automatycznego.", "Повернено до автоматичного.", "Otomatiğe dönüldü.", "Zurück auf automatisch.", "Retour en automatique.")
add("CPU ya fresca: ventiladores en automatico.", "CPU is cool now: fans back to automatic.", "CPU jau vėsus: ventiliatoriai automatiniame režime.", "CPU 已降温：风扇恢复自动。", "CPU już chłodny: wentylatory w trybie automatycznym.", "CPU вже охолов: вентилятори в автоматичному режимі.", "CPU artık serin: fanlar otomatiğe döndü.", "CPU ist wieder kühl: Lüfter automatisch.", "CPU déjà frais : ventilateurs en automatique.")
add("CPU en bajo consumo", "CPU in low power", "CPU taupiai", "CPU 低功耗", "CPU w trybie oszczędnym", "CPU в економному режимі", "CPU düşük güçte", "CPU im Stromsparmodus", "CPU en basse consommation")
add("Nombre de usuario no valido.", "Invalid user name.", "Neteisingas vartotojo vardas.", "用户名无效。", "Nieprawidłowa nazwa użytkownika.", "Недійсне ім'я користувача.", "Geçersiz kullanıcı adı.", "Ungültiger Benutzername.", "Nom d'utilisateur invalide.")
add("Solo hace falta en Mac.", "Only needed on a Mac.", "Reikia tik Mac.", "仅在 Mac 上需要。", "Potrzebne tylko na Macu.", "Потрібно лише на Mac.", "Yalnızca Mac'te gerekir.", "Nur auf einem Mac nötig.", "Nécessaire seulement sur Mac.")
add("Este PC", "This PC", "Šis kompiuteris", "这台电脑", "Ten PC", "Цей ПК", "Bu PC", "Dieser PC", "Ce PC")
add("Apariencia", "Appearance", "Išvaizda", "外观", "Wygląd", "Вигляд", "Görünüm", "Darstellung", "Apparence")
add("Voz y vibracion", "Voice and vibration", "Balsas ir vibracija", "语音与振动", "Głos i wibracja", "Голос і вібрація", "Ses ve titreşim", "Sprache und Vibration", "Voix et vibration")
add("Acerca de", "About", "Apie", "关于", "O aplikacji", "Про програму", "Hakkında", "Über", "À propos")
add("Volver", "Back", "Atgal", "返回", "Wstecz", "Назад", "Geri", "Zurück", "Retour")
add("Tema", "Theme", "Tema", "主题", "Motyw", "Тема", "Tema", "Design", "Thème")
add("Demo activo", "Demo on", "Demo įjungtas", "演示已开启", "Demo włączone", "Демо увімкнено", "Demo açık", "Demo an", "Démo active")
add("Demo desactivado", "Demo off", "Demo išjungtas", "演示已关闭", "Demo wyłączone", "Демо вимкнено", "Demo kapalı", "Demo aus", "Démo désactivée")
add("Pellizca para ampliar y arrastra la imagen ampliada.", "Pinch to zoom and drag the enlarged image.", "Suimkite, kad padidintumėte, ir vilkite padidintą vaizdą.", "捏合缩放并拖动放大的图像。", "Uszczypnij, aby powiększyć, i przeciągaj powiększony obraz.", "Зведіть пальці, щоб збільшити, і перетягуйте збільшене зображення.", "Yakınlaştırmak için parmaklarını sıkıştır ve büyütülmüş görüntüyü sürükle.", "Zum Vergrößern zusammenziehen und das vergrößerte Bild ziehen.", "Pincez pour zoomer et faites glisser l’image agrandie.")
add("Desliza para mover el raton. Toca para clic. Pellizca para ampliar y arrastra la imagen ampliada.", "Swipe to move the mouse. Tap to click. Pinch to zoom and drag the enlarged image.", "Braukite, kad judėtų pelė. Bakstelėkite, kad spustelėtumėte. Suimkite, kad padidintumėte, ir vilkite vaizdą.", "滑动移动鼠标，轻点单击。捏合缩放并拖动放大的图像。", "Przesuń, aby poruszyć myszą. Dotknij, aby kliknąć. Uszczypnij, aby powiększyć, i przeciągaj obraz.", "Проведіть, щоб рухати мишу. Торкніться для клацання. Зведіть пальці, щоб збільшити, і перетягуйте зображення.", "Fareyi hareket ettirmek için kaydır. Tıklamak için dokun. Yakınlaştırmak için parmaklarını sıkıştır ve büyütülmüş görüntüyü sürükle.", "Wischen bewegt die Maus. Tippen klickt. Zum Vergrößern zusammenziehen und das vergrößerte Bild ziehen.", "Glissez pour déplacer la souris. Touchez pour cliquer. Pincez pour zoomer et faites glisser l’image agrandie.")
add("Desliza para mover el raton. Toca para clic. Dos dedos: scroll. Pellizca para ampliar y arrastra la imagen ampliada.", "Swipe to move the mouse. Tap to click. Two fingers to scroll. Pinch to zoom and drag the enlarged image.", "Braukite, kad judėtų pelė. Bakstelėkite, kad spustelėtumėte. Dviem pirštais slinkite. Suimkite, kad padidintumėte, ir vilkite vaizdą.", "滑动移动鼠标，轻点单击。双指滚动。捏合缩放并拖动放大的图像。", "Przesuń, aby poruszyć myszą. Dotknij, aby kliknąć. Przewijaj dwoma palcami. Uszczypnij, aby powiększyć, i przeciągaj obraz.", "Проведіть, щоб рухати мишу. Торкніться для клацання. Прокручуйте двома пальцями. Зведіть пальці, щоб збільшити, і перетягуйте зображення.", "Fareyi hareket ettirmek için kaydır. Tıklamak için dokun. İki parmakla kaydır. Yakınlaştırmak için parmaklarını sıkıştır ve görüntüyü sürükle.", "Wischen bewegt die Maus. Tippen klickt. Mit zwei Fingern scrollen. Zum Vergrößern zusammenziehen und das Bild ziehen.", "Glissez pour déplacer la souris. Touchez pour cliquer. Faites défiler avec deux doigts. Pincez pour zoomer et faites glisser l’image agrandie.")
add("Pantalla completa", "Fullscreen", "Visas ekranas", "全屏", "Pełny ekran", "На весь екран", "Tam ekran", "Vollbild", "Plein écran")
add("Salir de pantalla completa", "Exit fullscreen", "Išeiti iš viso ekrano", "退出全屏", "Wyjdź z pełnego ekranu", "Вийти з повноекранного режиму", "Tam ekrandan çık", "Vollbild beenden", "Quitter le plein écran")
add("Pantalla completa no disponible en este navegador", "Fullscreen is not available in this browser", "Šioje naršyklėje viso ekrano režimas negalimas", "此浏览器不支持全屏", "Pełny ekran nie jest dostępny w tej przeglądarce", "Повноекранний режим недоступний у цьому браузері", "Bu tarayıcıda tam ekran kullanılamıyor", "Vollbild ist in diesem Browser nicht verfügbar", "Le plein écran n’est pas disponible dans ce navigateur")
add("Restablecer zoom", "Reset zoom", "Atkurti mastelį", "重置缩放", "Przywróć powiększenie", "Скинути масштаб", "Yakınlaştırmayı sıfırla", "Zoom zurücksetzen", "Réinitialiser le zoom")
add("Calidad:", "Quality:", "Kokybė:", "画质：", "Jakość:", "Якість:", "Kalite:", "Qualität:", "Qualité :")
add("Baja", "Low", "Žema", "低", "Niska", "Низька", "Düşük", "Niedrig", "Basse")
add("Media", "Medium", "Vidutinė", "中", "Średnia", "Середня", "Orta", "Mittel", "Moyenne")
add("Alta", "High", "Aukšta", "高", "Wysoka", "Висока", "Yüksek", "Hoch", "Haute")
add("KB/s aprox.", "approx. KB/s", "apytiksl. KB/s", "约 KB/s", "ok. KB/s", "прибл. КБ/с", "yaklaşık KB/s", "ca. KB/s", "Ko/s env.")
add("Teclas modificadoras", "Modifier keys", "Modifikavimo klavišai", "修饰键", "Klawisze modyfikujące", "Клавіші-модифікатори", "Değiştirici tuşlar", "Modifikatortasten", "Touches modificatrices")
add("Ctrl", "Ctrl", "Ctrl", "Ctrl", "Ctrl", "Ctrl", "Ctrl", "Strg", "Ctrl")
add("Alt", "Alt", "Alt", "Alt", "Alt", "Alt", "Alt", "Alt", "Alt")
add("Mayus", "Shift", "Shift", "Shift", "Shift", "Shift", "Shift", "Umschalt", "Maj")
add("Cmd / Win", "Cmd / Win", "Cmd / Win", "Cmd / Win", "Cmd / Win", "Cmd / Win", "Cmd / Win", "Cmd / Win", "Cmd / Win")
add("Lo que mas calienta", "Top CPU usage", "Daugiausia CPU naudoja", "CPU 占用最高", "Największe użycie CPU", "Найбільше навантаження CPU", "En çok CPU kullananlar", "Höchste CPU-Auslastung", "Plus forte utilisation CPU")
add("No hay datos de procesos.", "No process data.", "Nėra procesų duomenų.", "没有进程数据。", "Brak danych o procesach.", "Немає даних про процеси.", "İşlem verisi yok.", "Keine Prozessdaten.", "Aucune donnée de processus.")
add("No se pudieron cargar los procesos.", "Could not load processes.", "Nepavyko įkelti procesų.", "无法加载进程。", "Nie udało się wczytać procesów.", "Не вдалося завантажити процеси.", "İşlemler yüklenemedi.", "Prozesse konnten nicht geladen werden.", "Impossible de charger les processus.")
add("Cerrar", "Close", "Uždaryti", "关闭", "Zamknij", "Закрити", "Kapat", "Schließen", "Fermer")
add("Protegido", "Protected", "Apsaugota", "受保护", "Chroniony", "Захищено", "Korumalı", "Geschützt", "Protégé")
add("Hay una actualizacion disponible", "An update is available", "Yra naujinys", "有可用更新", "Dostępna jest aktualizacja", "Доступне оновлення", "Bir güncelleme var", "Ein Update ist verfügbar", "Une mise à jour est disponible")
add("He olvidado el codigo", "I forgot the code", "Pamiršau kodą", "我忘记了安全码", "Nie pamiętam kodu", "Я забув код", "Kodu unuttum", "Ich habe den Code vergessen", "J’ai oublié le code")
add("Simular recuperacion de PIN (solo demo)", "Simulate PIN recovery (demo only)", "Imituoti PIN atkūrimą (tik demonstracijoje)", "模拟 PIN 恢复（仅演示）", "Symuluj odzyskiwanie PIN-u (tylko demo)", "Імітувати відновлення PIN (лише демо)", "PIN kurtarmayı simüle et (yalnızca demo)", "PIN-Wiederherstellung simulieren (nur Demo)", "Simuler la récupération du code PIN (démo uniquement)")
add("PIN borrado (demo)", "PIN reset (demo)", "PIN atkurtas (demonstracija)", "PIN 已重置（演示）", "PIN zresetowany (demo)", "PIN скинуто (демо)", "PIN sıfırlandı (demo)", "PIN zurückgesetzt (Demo)", "Code PIN réinitialisé (démo)")
add("Se borrara el PIN y se cerraran todas las sesiones. No se modificaran botones, historial ni ajustes. ¿Continuar?", "The PIN will be erased and all sessions closed. Buttons, history and settings will not change. Continue?", "PIN kodas bus ištrintas, o visos sesijos uždarytos. Mygtukai, istorija ir nustatymai nebus pakeisti. Tęsti?", "PIN 将被删除，所有会话将关闭。按钮、历史记录和设置不会更改。继续吗？", "PIN zostanie usunięty, a wszystkie sesje zamknięte. Przyciski, historia i ustawienia pozostaną bez zmian. Kontynuować?", "PIN буде видалено, а всі сеанси закрито. Кнопки, історія та налаштування не зміняться. Продовжити?", "PIN silinecek ve tüm oturumlar kapatılacak. Düğmeler, geçmiş ve ayarlar değiştirilmeyecek. Devam edilsin mi?", "Die PIN wird gelöscht und alle Sitzungen werden beendet. Tasten, Verlauf und Einstellungen bleiben unverändert. Fortfahren?", "Le code PIN sera supprimé et toutes les sessions fermées. Les boutons, l’historique et les réglages ne changeront pas. Continuer ?")
add("PIN borrado. Vuelve a crear el codigo con el codigo de emparejamiento.", "PIN erased. Create a new code using the pairing code.", "PIN ištrintas. Sukurkite naują kodą naudodami susiejimo kodą.", "PIN 已删除。请使用配对码重新创建安全码。", "PIN usunięty. Utwórz nowy kod za pomocą kodu parowania.", "PIN видалено. Створіть новий код за допомогою коду сполучення.", "PIN silindi. Eşleştirme koduyla yeni bir kod oluştur.", "PIN gelöscht. Erstelle mit dem Kopplungscode einen neuen Code.", "Code PIN supprimé. Créez un nouveau code avec le code d’appairage.")
add("No se pudo recuperar el PIN. Vuelve a intentarlo desde este ordenador.", "Could not reset the PIN. Try again from this computer.", "Nepavyko atkurti PIN. Bandykite dar kartą šiame kompiuteryje.", "无法重置 PIN。请在这台电脑上重试。", "Nie udało się zresetować PIN-u. Spróbuj ponownie na tym komputerze.", "Не вдалося скинути PIN. Спробуйте ще раз на цьому комп’ютері.", "PIN sıfırlanamadı. Bu bilgisayardan tekrar dene.", "PIN konnte nicht zurückgesetzt werden. Versuche es erneut an diesem Computer.", "Impossible de réinitialiser le code PIN. Réessayez depuis cet ordinateur.")
add("Reiniciar el panel", "Restart the panel", "Paleisti skydelį iš naujo", "重启面板", "Uruchom panel ponownie", "Перезапустити панель", "Paneli yeniden başlat", "Panel neu starten", "Redémarrer le panneau")
add("El panel se ha reiniciado correctamente.", "The panel restarted successfully.", "Skydelis sėkmingai paleistas iš naujo.", "面板已成功重启。", "Panel został pomyślnie uruchomiony ponownie.", "Панель успішно перезапущено.", "Panel başarıyla yeniden başlatıldı.", "Das Panel wurde erfolgreich neu gestartet.", "Le panneau a redémarré correctement.")
add("No se pudo reiniciar el panel. Mira ~/panel/servidor.log.", "Could not restart the panel. Check ~/panel/servidor.log.", "Nepavyko paleisti skydelio iš naujo. Patikrinkite ~/panel/servidor.log.", "无法重启面板。请查看 ~/panel/servidor.log。", "Nie udało się ponownie uruchomić panelu. Sprawdź ~/panel/servidor.log.", "Не вдалося перезапустити панель. Перевірте ~/panel/servidor.log.", "Panel yeniden başlatılamadı. ~/panel/servidor.log dosyasını kontrol et.", "Panel konnte nicht neu gestartet werden. Prüfe ~/panel/servidor.log.", "Impossible de redémarrer le panneau. Consultez ~/panel/servidor.log.")
add("Tus apps", "Your apps", "Tavo programos", "你的应用", "Twoje aplikacje", "Твої програми", "Uygulamaların", "Deine Apps", "Vos applications")
add("Ahora suena", "Now playing", "Dabar groja", "正在播放", "Teraz odtwarzane", "Зараз відтворюється", "Şimdi çalıyor", "Wird gerade abgespielt", "En cours de lecture")
add("Ver app", "View app", "Peržiūrėti programą", "查看应用", "Pokaż aplikację", "Переглянути програму", "Uygulamayı göster", "App anzeigen", "Voir l’application")
add("Ver Música", "View Music", "Peržiūrėti muziką", "查看音乐", "Pokaż Muzykę", "Переглянути Музику", "Müzik'i göster", "Musik anzeigen", "Voir Musique")
add("Abre una app desde el panel y aparecerá aquí.", "Open an app from the panel and it will appear here.", "Atidaryk programą iš skydelio ir ji pasirodys čia.", "从面板打开应用后，它会显示在这里。", "Otwórz aplikację z panelu, a pojawi się tutaj.", "Відкрий програму з панелі, і вона з’явиться тут.", "Açtığınız uygulamalar burada görünür.", "Öffne eine App über das Panel, dann erscheint sie hier.", "Ouvrez une app depuis le panneau pour la voir ici.")
add("Abrir / mando", "Open / remote", "Atidaryti / valdyti", "打开 / 遥控", "Otwórz / steruj", "Відкрити / керувати", "Aç / kumanda et", "Öffnen / steuern", "Ouvrir / piloter")
add("veces abierto", "times opened", "atidaryta kartų", "次打开", "razy otwarto", "разів відкрито", "kez açıldı", "mal geöffnet", "ouvertures")
add("Mando", "Remote", "Valdiklis", "遥控器", "Pilot", "Пульт", "Kumanda", "Fernbedienung", "Télécommande")
add("Esta app no tiene teclas especiales. Puedes verla como ventana remota.", "This app has no special keys. You can view its window remotely.", "Ši programa neturi specialiųjų klavišų. Jos langą galite matyti nuotoliniu būdu.", "此应用没有专用快捷键。你可以远程查看它的窗口。", "Ta aplikacja nie ma specjalnych klawiszy. Możesz zdalnie wyświetlić jej okno.", "У цієї програми немає спеціальних клавіш. Її вікно можна переглянути віддалено.", "Bu uygulamada özel kısayol yok. Penceresini uzaktan görebilirsin.", "Diese App hat keine Sondertasten. Du kannst ihr Fenster aus der Ferne ansehen.", "Cette application n’a pas de touches spéciales. Vous pouvez afficher sa fenêtre à distance.")
add("Anterior", "Previous", "Ankstesnis", "上一首", "Poprzedni", "Попередній", "Önceki", "Zurück", "Précédent")
add("Pausa", "Pause", "Pristabdyti", "暂停", "Wstrzymaj", "Пауза", "Duraklat", "Pause", "Pause")
add("Reproducir", "Play", "Leisti", "播放", "Odtwórz", "Відтворити", "Oynat", "Abspielen", "Lire")
add("Ver Spotify", "View Spotify", "Peržiūrėti Spotify", "查看 Spotify", "Pokaż Spotify", "Переглянути Spotify", "Spotify'ı göster", "Spotify anzeigen", "Voir Spotify")
add("Canales favoritos de YouTube", "Favorite YouTube channels", "Mėgstami „YouTube“ kanalai", "YouTube 收藏频道", "Ulubione kanały YouTube", "Улюблені канали YouTube", "Favori YouTube kanalları", "Bevorzugte YouTube-Kanäle", "Chaînes YouTube favorites")
add("Nombre del canal", "Channel name", "Kanalo pavadinimas", "频道名称", "Nazwa kanału", "Назва каналу", "Kanal adı", "Kanalname", "Nom de la chaîne")
add("Enlace, @nombre o nombre del canal", "Link, @handle or channel name", "Nuoroda, @vardas arba kanalo pavadinimas", "链接、@名称或频道名", "Link, @nazwa lub nazwa kanału", "Посилання, @ім’я або назва каналу", "Bağlantı, @ad veya kanal adı", "Lien, @nom ou nom de chaîne", "Lien, @nom ou nom de chaîne")
add("Añadir canal", "Add channel", "Pridėti kanalą", "添加频道", "Dodaj kanał", "Додати канал", "Kanal ekle", "Kanal hinzufügen", "Ajouter la chaîne")
add("Pausa (k)", "Pause (k)", "Pauzė (k)", "暂停 (k)", "Pauza (k)", "Пауза (k)", "Duraklat (k)", "Pause (k)", "Pause (k)")
add("−10 s (j)", "−10 s (j)", "−10 s (j)", "−10 秒 (j)", "−10 s (j)", "−10 с (j)", "−10 sn (j)", "−10 s (j)", "−10 s (j)")
add("+10 s (l)", "+10 s (l)", "+10 s (l)", "+10 秒 (l)", "+10 s (l)", "+10 с (l)", "+10 sn (l)", "+10 s (l)", "+10 s (l)")
add("Volumen +", "Volume +", "Garsumas +", "音量 +", "Głośność +", "Гучність +", "Ses +", "Lautstärke +", "Volume +")
add("Volumen −", "Volume −", "Garsumas −", "音量 −", "Głośność −", "Гучність −", "Ses −", "Lautstärke −", "Volume −")
add("Subtítulos (c)", "Captions (c)", "Subtitrai (c)", "字幕 (c)", "Napisy (c)", "Субтитри (c)", "Altyazılar (c)", "Untertitel (c)", "Sous-titres (c)")
add("Siguiente (⇧n)", "Next (⇧n)", "Kitas (⇧n)", "下一个 (⇧n)", "Następny (⇧n)", "Наступне (⇧n)", "Sonraki (⇧n)", "Weiter (⇧n)", "Suivant (⇧n)")
add("Pausa/continuar", "Play/pause", "Leisti / pristabdyti", "播放/暂停", "Odtwórz/wstrzymaj", "Відтворити/пауза", "Oynat/duraklat", "Abspielen/Pause", "Lire/pause")
add("Silencio", "Mute", "Nutildyti", "静音", "Wycisz", "Без звуку", "Sessize al", "Stumm", "Muet")
add("Abrir Discord", "Open Discord", "Atidaryti Discord", "打开 Discord", "Otwórz Discord", "Відкрити Discord", "Discord'u aç", "Discord öffnen", "Ouvrir Discord")
add("Silenciar micrófono", "Mute microphone", "Nutildyti mikrofoną", "静音麦克风", "Wycisz mikrofon", "Вимкнути мікрофон", "Mikrofonu sessize al", "Mikrofon stummschalten", "Couper le micro")
add("Ensordecer", "Deafen", "Išjungti garsą", "关闭声音", "Ogłusz", "Вимкнути звук", "Sesi kapat", "Ton stummschalten", "Couper le son")
add("Ver Discord", "View Discord", "Peržiūrėti Discord", "查看 Discord", "Pokaż Discord", "Переглянути Discord", "Discord'u göster", "Discord anzeigen", "Voir Discord")
add("Atajo micrófono", "Microphone shortcut", "Mikrofono spartusis klavišas", "麦克风快捷键", "Skrót mikrofonu", "Ярлик мікрофона", "Mikrofon kısayolu", "Mikrofon-Tastenkürzel", "Raccourci micro")
add("Atajo ensordecer", "Deafen shortcut", "Garso išjungimo spartusis klavišas", "关闭声音快捷键", "Skrót wyciszenia", "Ярлик вимкнення звуку", "Sesi kapatma kısayolu", "Tastenkürzel zum Stummschalten", "Raccourci couper le son")
add("Guardar atajos", "Save shortcuts", "Išsaugoti sparčiuosius klavišus", "保存快捷键", "Zapisz skróty", "Зберегти ярлики", "Kısayolları kaydet", "Tastenkürzel speichern", "Enregistrer les raccourcis")
add("Abrir WhatsApp", "Open WhatsApp", "Atidaryti WhatsApp", "打开 WhatsApp", "Otwórz WhatsApp", "Відкрити WhatsApp", "WhatsApp'ı aç", "WhatsApp öffnen", "Ouvrir WhatsApp")
add("Ver WhatsApp", "View WhatsApp", "Peržiūrėti WhatsApp", "查看 WhatsApp", "Pokaż WhatsApp", "Переглянути WhatsApp", "WhatsApp'ı göster", "WhatsApp anzeigen", "Voir WhatsApp")
add("Juegos instalados", "Installed games", "Įdiegti žaidimai", "已安装游戏", "Zainstalowane gry", "Встановлені ігри", "Yüklü oyunlar", "Installierte Spiele", "Jeux installés")
add("Abrir Spotify", "Open Spotify", "Atidaryti Spotify", "打开 Spotify", "Otwórz Spotify", "Відкрити Spotify", "Spotify'ı aç", "Spotify öffnen", "Ouvrir Spotify")
add("Ver ventana de esta app", "View this app window", "Rodyti šios programos langą", "查看此应用窗口", "Pokaż okno tej aplikacji", "Показати вікно цієї програми", "Bu uygulama penceresini göster", "Dieses App-Fenster anzeigen", "Voir la fenêtre de cette app")
add("No se encontraron juegos instalados", "No installed games found", "Įdiegtų žaidimų nerasta", "未找到已安装的游戏", "Nie znaleziono zainstalowanych gier", "Встановлених ігор не знайдено", "Yüklü oyun bulunamadı", "Keine installierten Spiele gefunden", "Aucun jeu installé trouvé")
add("Modo:", "Mode:", "Režimas:", "模式：", "Tryb:", "Режим:", "Mod:", "Modus:", "Mode :")
add("Escritorio completo", "Full desktop", "Visas darbalaukis", "完整桌面", "Cały pulpit", "Увесь робочий стіл", "Tüm masaüstü", "Ganzer Desktop", "Bureau complet")
add("Ventana de app", "App window", "Programos langas", "应用窗口", "Okno aplikacji", "Вікно програми", "Uygulama penceresi", "App-Fenster", "Fenêtre de l’application")
add("Actualizar ventanas", "Refresh windows", "Atnaujinti langus", "刷新窗口", "Odśwież okna", "Оновити вікна", "Pencereleri yenile", "Fenster aktualisieren", "Actualiser les fenêtres")
add("Elige una ventana abierta", "Choose an open window", "Pasirinkite atidarytą langą", "选择已打开的窗口", "Wybierz otwarte okno", "Виберіть відкрите вікно", "Açık bir pencere seç", "Offenes Fenster auswählen", "Choisissez une fenêtre ouverte")
add("No hay ventanas abiertas para mostrar", "No open windows to show", "Nėra atidarytų langų", "没有可显示的打开窗口", "Brak otwartych okien do wyświetlenia", "Немає відкритих вікон для показу", "Gösterilecek açık pencere yok", "Keine offenen Fenster zum Anzeigen", "Aucune fenêtre ouverte à afficher")
add("No se pudieron cargar las ventanas", "Could not load windows", "Nepavyko įkelti langų", "无法加载窗口", "Nie udało się wczytać okien", "Не вдалося завантажити вікна", "Pencereler yüklenemedi", "Fenster konnten nicht geladen werden", "Impossible de charger les fenêtres")
add("No hay un reproductor compatible activo", "No compatible player is active", "Nėra aktyvaus suderinamo grotuvo", "没有活动的兼容播放器", "Brak aktywnego zgodnego odtwarzacza", "Немає активного сумісного програвача", "Etkin uyumlu oynatıcı yok", "Kein kompatibler Player aktiv", "Aucun lecteur compatible actif")
add("Escribe el nombre o enlace del canal", "Enter the channel name or link", "Įveskite kanalo pavadinimą arba nuorodą", "请输入频道名称或链接", "Wpisz nazwę kanału lub link", "Введіть назву каналу або посилання", "Kanal adını veya bağlantısını gir", "Kanalnamen oder Link eingeben", "Saisissez le nom ou le lien de la chaîne")
add("No se encontró el canal. Prueba con su enlace de YouTube.", "Channel not found. Try its YouTube link.", "Kanalas nerastas. Bandykite jo „YouTube“ nuorodą.", "未找到频道。请尝试其 YouTube 链接。", "Nie znaleziono kanału. Spróbuj użyć linku YouTube.", "Канал не знайдено. Спробуйте його посилання на YouTube.", "Kanal bulunamadı. YouTube bağlantısını dene.", "Kanal nicht gefunden. Versuche den YouTube-Link.", "Chaîne introuvable. Essayez son lien YouTube.")
add("Canal no valido", "Invalid channel", "Netinkamas kanalas", "频道无效", "Nieprawidłowy kanał", "Некоректний канал", "Geçersiz kanal", "Ungültiger Kanal", "Chaîne invalide")
add("Añade primero este canal a favoritos", "Add this channel to favorites first", "Pirmiausia įtraukite kanalą į mėgstamiausius", "请先收藏此频道", "Najpierw dodaj kanał do ulubionych", "Спочатку додайте канал до обраного", "Önce kanalı favorilere ekle", "Füge den Kanal zuerst zu den Favoriten hinzu", "Ajoutez d’abord cette chaîne aux favoris")
add("No se pudieron cargar los vídeos", "Could not load videos", "Nepavyko įkelti vaizdo įrašų", "无法加载视频", "Nie udało się wczytać filmów", "Не вдалося завантажити відео", "Videolar yüklenemedi", "Videos konnten nicht geladen werden", "Impossible de charger les vidéos")
add("Abriendo vídeo en el ordenador", "Opening video on the computer", "Vaizdo įrašas atidaromas kompiuteryje", "正在电脑上打开视频", "Otwieranie filmu na komputerze", "Відео відкривається на комп’ютері", "Video bilgisayarda açılıyor", "Video wird auf dem Computer geöffnet", "Ouverture de la vidéo sur l’ordinateur")
add("No se pudo abrir el vídeo", "Could not open the video", "Nepavyko atidaryti vaizdo įrašo", "无法打开视频", "Nie udało się otworzyć filmu", "Не вдалося відкрити відео", "Video açılamadı", "Video konnte nicht geöffnet werden", "Impossible d’ouvrir la vidéo")
add("Ese juego no aparece instalado", "That game does not appear to be installed", "Atrodo, kad šis žaidimas neįdiegtas", "此游戏似乎未安装", "Wygląda na to, że ta gra nie jest zainstalowana", "Схоже, цю гру не встановлено", "Bu oyun yüklü görünmüyor", "Dieses Spiel scheint nicht installiert zu sein", "Ce jeu ne semble pas installé")
add("Abriendo el juego en Steam", "Opening the game in Steam", "Žaidimas atidaromas „Steam“", "正在 Steam 中打开游戏", "Otwieranie gry w Steam", "Гру відкрито у Steam", "Oyun Steam'de açılıyor", "Spiel wird in Steam geöffnet", "Ouverture du jeu dans Steam")
add("No se pudo abrir el juego", "Could not open the game", "Nepavyko atidaryti žaidimo", "无法打开游戏", "Nie udało się otworzyć gry", "Не вдалося відкрити гру", "Oyun açılamadı", "Spiel konnte nicht geöffnet werden", "Impossible d’ouvrir le jeu")
add("Ventana ya no disponible", "Window is no longer available", "Langas nebepasiekiamas", "窗口已不可用", "Okno jest już niedostępne", "Вікно більше недоступне", "Pencere artık kullanılamıyor", "Fenster ist nicht mehr verfügbar", "La fenêtre n’est plus disponible")
add("No se pudo activar la ventana", "Could not activate the window", "Nepavyko aktyvinti lango", "无法激活窗口", "Nie udało się aktywować okna", "Не вдалося активувати вікно", "Pencere etkinleştirilemedi", "Fenster konnte nicht aktiviert werden", "Impossible d’activer la fenêtre")
add("Ventana al frente", "Window brought to front", "Langas perkeltas į priekį", "窗口已置于前台", "Okno przeniesiono na pierwszy plan", "Вікно виведено на передній план", "Pencere öne getirildi", "Fenster in den Vordergrund gebracht", "Fenêtre au premier plan")
add("Accion o ventana no valida", "Invalid action or window", "Netinkamas veiksmas arba langas", "操作或窗口无效", "Nieprawidłowa czynność lub okno", "Некоректна дія або вікно", "İşlem veya pencere geçersiz", "Ungültige Aktion oder Fenster", "Action ou fenêtre invalide")
add("No se pudo controlar esa ventana", "Could not control that window", "Nepavyko valdyti šio lango", "无法控制该窗口", "Nie udało się sterować tym oknem", "Не вдалося керувати цим вікном", "Bu pencere kontrol edilemedi", "Dieses Fenster konnte nicht gesteuert werden", "Impossible de contrôler cette fenêtre")
add("Atajos guardados", "Shortcuts saved", "Spartieji klavišai išsaugoti", "快捷键已保存", "Skróty zapisane", "Ярлики збережено", "Kısayollar kaydedildi", "Tastenkürzel gespeichert", "Raccourcis enregistrés")
add("Tecla de mando no valida", "Invalid remote-control key", "Netinkamas nuotolinio valdymo klavišas", "遥控按键无效", "Nieprawidłowy klawisz pilota", "Некоректна клавіша пульта", "Kumanda tuşu geçersiz", "Ungültige Fernbedienungstaste", "Touche de commande invalide")
add("No se pudo enviar la tecla", "Could not send the key", "Nepavyko išsiųsti klavišo", "无法发送按键", "Nie udało się wysłać klawisza", "Не вдалося надіслати клавішу", "Tuş gönderilemedi", "Taste konnte nicht gesendet werden", "Impossible d’envoyer la touche")
add("Control multimedia simulado", "Simulated media control", "Multimedijos valdymo demonstracija", "媒体控制模拟", "Symulowane sterowanie multimediami", "Симуляція керування медіа", "Medya kontrolü simülasyonu", "Simulierte Mediensteuerung", "Commande multimédia simulée")
add("El vídeo se abriría en el PC y pasaría a pantalla completa (demo)", "The video would open on the PC in fullscreen (demo)", "Vaizdo įrašas būtų atidarytas kompiuteryje visame ekrane (demonstracija)", "视频将在电脑上以全屏模式打开（演示）", "Film otworzyłby się na PC w trybie pełnoekranowym (demo)", "Відео відкрилося б на ПК у повноекранному режимі (демо)", "Video PC'de tam ekranda açılırdı (demo)", "Das Video würde auf dem PC im Vollbild geöffnet (Demo)", "La vidéo s’ouvrirait en plein écran sur le PC (démo)")
add("Micrófono silenciado (demo)", "Microphone muted (demo)", "Mikrofonas nutildytas (demonstracija)", "麦克风已静音（演示）", "Mikrofon wyciszony (demo)", "Мікрофон вимкнено (демо)", "Mikrofon sessize alındı (demo)", "Mikrofon stummgeschaltet (Demo)", "Micro coupé (démo)")
add("Ensordecer simulado", "Deafen simulated", "Garso išjungimo demonstracija", "模拟关闭声音", "Symulacja ogłuszenia", "Симуляція вимкнення звуку", "Sesi kapatma simülasyonu", "Stummschalten simuliert", "Désactivation du son simulée")
add("Atajo enviado a Discord", "Shortcut sent to Discord", "Spartusis klavišas išsiųstas į Discord", "快捷键已发送到 Discord", "Skrót wysłano do Discord", "Ярлик надіслано в Discord", "Kısayol Discord'a gönderildi", "Tastenkürzel an Discord gesendet", "Raccourci envoyé à Discord")
add("No se pudo enviar el atajo", "Could not send the shortcut", "Nepavyko išsiųsti sparčiojo klavišo", "无法发送快捷键", "Nie udało się wysłać skrótu", "Не вдалося надіслати ярлик", "Kısayol gönderilemedi", "Tastenkürzel konnte nicht gesendet werden", "Impossible d’envoyer le raccourci")
add("Usa modificadores y una letra o número.", "Use modifier keys and one letter or number.", "Naudokite modifikavimo klavišus ir vieną raidę arba skaičių.", "请使用修饰键和一个字母或数字。", "Użyj klawiszy modyfikujących i jednej litery lub cyfry.", "Використайте клавіші-модифікатори й одну літеру або цифру.", "Değiştirici tuşlar ve bir harf veya rakam kullanın.", "Verwende Modifikatortasten und einen Buchstaben oder eine Zahl.", "Utilisez des touches modificatrices et une lettre ou un chiffre.")
add("Elige primero una ventana de aplicación", "Choose an app window first", "Pirmiausia pasirinkite programos langą", "请先选择应用窗口", "Najpierw wybierz okno aplikacji", "Спочатку виберіть вікно програми", "Önce bir uygulama penceresi seç", "Wähle zuerst ein App-Fenster", "Choisissez d’abord une fenêtre d’application")
add("Ventana abierta; elige su tarjeta en Remoto.", "Window opened; select its card in Remote.", "Langas atidarytas; pasirinkite jo kortelę skiltyje Nuotolinis.", "窗口已打开；请在远程页面选择它的卡片。", "Okno otwarte; wybierz jego kartę w widoku Zdalny.", "Вікно відкрито; виберіть його картку у вкладці «Віддалено».", "Açık pencereyi Uzaktan sekmesindeki kartından seç.", "Fenster geöffnet; wähle seine Karte unter Remote.", "Fenêtre ouverte ; sélectionnez sa carte dans À distance.")
add("Abre primero la app en el ordenador", "Open the app on the computer first", "Pirmiausia atidarykite programą kompiuteryje", "请先在电脑上打开应用", "Najpierw otwórz aplikację na komputerze", "Спочатку відкрийте програму на комп’ютері", "Önce uygulamayı bilgisayarda aç", "Öffne zuerst die App auf dem Computer", "Ouvrez d’abord l’application sur l’ordinateur")

# --------------------------------------------------------------- rumano
# Se guarda aparte y se une al final para no tener que repetir los otros
# idiomas en cada linea. Las claves son los textos espanoles exactos.
RO = {
"Monitor": "Monitor",
"Procesos": "Procese",
"Control": "Control",
"Remoto": "La distanță",
"CPU": "CPU",
"GPU": "GPU",
"RAM": "RAM",
"VRAM": "VRAM",
"Bateria": "Baterie",
"Red": "Rețea",
"Disco C:": "Discul C:",
"Tu PC": "Calculatorul tău",
"Cargando...": "Se încarcă...",
"Detalle ›": "Detalii ›",
"Lo que mas memoria usa": "Ce consumă cea mai multă memorie",
"Historial": "Istoric",
"15 Min": "15 min",
"1 Hora": "1 oră",
"6 Horas": "6 ore",
"GPU temperatura": "Temperatura GPU",
"GPU uso": "Utilizarea GPU",
"CPU uso": "Utilizarea CPU",
"‹ Volver": "‹ Înapoi",
"Uso": "Utilizare",
"Temperatura": "Temperatură",
"Potencia": "Putere",
"Frecuencia": "Frecvență",
"Potencia (W)": "Putere (W)",
"Uso por hilo": "Utilizare pe fir",
"Para ver temperaturas por nucleo, relojes reales, voltajes y potencia abre LibreHardwareMonitor como administrador con Options > Remote Web Server > Run.": "Pentru temperaturile pe nucleu, frecvențele reale, tensiunile și puterea, deschide LibreHardwareMonitor ca administrator cu Options > Remote Web Server > Run.",
"Carga": "Încărcare",
"Estado": "Stare",
"Tiempo restante": "Timp rămas",
"Vatios": "Wați",
"Carga (%)": "Încărcare (%)",
"VRAM (GB)": "VRAM (GB)",
"A-z": "A-Z",
"Volumen": "Volum",
"Nivel": "Nivel",
"Multimedia": "Multimedia",
"Abrir programa": "Deschide aplicația",
"Editar": "Editează",
"Cancelar": "Anulează",
"Mis botones": "Butoanele mele",
"Cerrar programa": "Închide aplicația",
"Poner volumen": "Setează volumul",
"Silencio": "Fără sunet",
"Esperar": "Așteaptă",
"+ Añadir paso": "+ Adaugă un pas",
"Guardar": "Salvează",
"Borrar este boton": "Șterge acest buton",
"Energia": "Alimentare",
"Bloquear": "Blochează",
"Suspender": "Repaus",
"Reiniciar": "Repornește",
"Apagar": "Oprește",
"Programar": "Programează",
"Programar en X minutos": "Programează în X minute",
"30 Min": "30 min",
"1 H": "1 h",
"2 H": "2 h",
"Herramientas +": "Unelte +",
"Portapapeles": "Clipboard",
"Enviar al PC": "Trimite la PC",
"Traer del PC": "Preia de pe PC",
"Archivos": "Fișiere",
"Subir al PC": "Încarcă pe PC",
"Actualizar": "Actualizează",
"Abrir carpeta en el PC": "Deschide folderul pe PC",
"Mas opciones +": "Mai multe opțiuni +",
"Comandos": "Comenzi",
"Alertas (avisa si se supera)": "Alerte (avertizează dacă se depășește)",
"GPU grados": "Grade GPU",
"CPU grados": "Grade CPU",
"RAM %": "RAM %",
"Pantalla y raton": "Ecran și mouse",
"Ver pantalla": "Vezi ecranul",
"Desliza para mover el raton. Toca para clic. Dos dedos: scroll (y toque con dos dedos = clic derecho).": "Glisează pentru a muta mouse-ul. Atinge pentru clic. Două degete: derulare (și atingere cu două degete = clic dreapta).",
"Clic": "Clic",
"Doble": "Dublu",
"Derecho": "Dreapta",
"Arrastrar": "Trage",
"Teclado": "Tastatură",
"Enviar": "Trimite",
"Borrar": "Șterge",
"Espacio": "Spațiu",
"Escritorio": "Desktop",
"Algunos juegos con antitrampas pueden ignorar el raton y el teclado remotos.": "Unele jocuri cu anti-cheat pot ignora mouse-ul și tastatura de la distanță.",
"Crea tu codigo de seguridad": "Creează-ți codul de securitate",
"Te lo pediremos para cerrar programas, abrir accesos y apagar el PC. Entre 4 y 12 numeros.": "Îl vom cere pentru a închide aplicații, a deschide accesări și a opri PC-ul. Între 4 și 12 cifre.",
"Primero escribe el": "Mai întâi scrie",
"codigo de emparejamiento": "codul de împerechere",
": lo ves en la ventana de HocicoOS del PC.": ": îl vezi în fereastra HocicoOS de pe PC.",
"Nombre del panel": "Numele panoului",
"Entrar con la huella": "Intră cu amprenta",
"Usa la huella del movil en lugar de escribir el codigo. Si falla, podras usar el codigo como siempre.": "Folosește amprenta telefonului în loc să scrii codul. Dacă nu merge, poți folosi codul ca întotdeauna.",
"Ahora no": "Nu acum",
"Activar": "Activează",
"Panel bloqueado": "Panou blocat",
"Escribe tu codigo de seguridad para entrar.": "Scrie codul de securitate pentru a intra.",
"Entrar": "Intră",
"Usar huella": "Folosește amprenta",
"Idioma": "Limbă",
"Elige el idioma de la app": "Alege limba aplicației",
"Continuar": "Continuă",
}

RO.update({
"Informacion de la app": "Informații despre aplicație",
"Personalizar": "Personalizează",
"Cambiar nombre del panel": "Schimbă numele panoului",
"Color de acento": "Culoare de accent",
"Tamano del texto": "Mărimea textului",
"Actualizacion de datos": "Actualizarea datelor",
"Vibracion al tocar": "Vibrație la atingere",
"Un toque suave al pulsar los botones": "O vibrație ușoară când apeși butoanele",
"Intensidad de la vibracion": "Intensitatea vibrației",
"Muestra el boton del microfono y deja dar ordenes con la voz": "Arată butonul microfonului și permite comenzi vocale",
"Ver ayuda de voz": "Vezi ajutorul vocal",
"Seguridad": "Securitate",
"Cambiar codigo de seguridad": "Schimbă codul de securitate",
"Crear codigo de seguridad": "Creează codul de securitate",
"Ver registro de actividad": "Vezi jurnalul de activitate",
"Ocultar registro": "Ascunde jurnalul",
"Todavia no hay nada anotado": "Încă nu s-a notat nimic",
"Bloqueo automatico": "Blocare automată",
"Usa la huella del movil en lugar del codigo": "Folosește amprenta telefonului în locul codului",
"Pedir el codigo cada": "Cere codul la fiecare",
"Bloquear ahora": "Blochează acum",
"Conexion": "Conexiune",
"Cambiar PC conectado": "Schimbă PC-ul conectat",
"Modo demo": "Mod demonstrativ",
"Probar el modo demo": "Încearcă modul demonstrativ",
"Salir del modo demo": "Ieși din modul demonstrativ",
"Ensena la app con datos inventados, sin tocar ningun PC. Tambien funciona sin conexion desde la app del movil.": "Arată aplicația cu date inventate, fără să atingă niciun PC. Funcționează și offline din aplicația telefonului.",
"Temas": "Teme",
"Asistente de voz": "Asistent vocal",
"Voz: si": "Voce: da",
"Voz: no": "Voce: nu",
"Como usar la voz": "Cum se folosește vocea",
"Pulsa el boton verde, habla y espera. Pulsa otra vez para parar.": "Apasă butonul verde, vorbește și așteaptă. Apasă din nou pentru a opri.",
"Volumen y musica": "Volum și muzică",
"Programas": "Aplicații",
"Estado del PC": "Starea PC-ului",
"Pantallas": "Ecrane",
"Tus botones": "Butoanele tale",
"Puedes ver esto otra vez con el boton ?": "Poți vedea asta din nou cu butonul ?",
"Entendido": "Am înțeles",
"Hablar": "Vorbește",
"Parar": "Oprește",
"Cerrar": "Închide",
"Asistente de voz activado": "Asistent vocal activat",
"Asistente de voz desactivado": "Asistent vocal dezactivat",
"No se pudo activar el microfono": "Microfonul nu a putut fi activat",
"Version": "Versiune",
"Equipo": "Dispozitiv",
"Sistema": "Sistem",
"IP de casa": "IP de acasă",
"IP Tailscale": "IP Tailscale",
"Panel activo": "Panou activ",
"Codigo de seguridad": "Cod de securitate",
"Botones propios": "Butoane proprii",
"Carpeta de archivos": "Folder de fișiere",
"Python": "Python",
"configurado": "configurat",
"sin crear": "necreat",
"no detectada": "nedetectată",
"Rapida": "Rapidă",
"Normal": "Normală",
"Ahorro": "Economie",
"1 dia": "1 zi",
"7 dias": "7 zile",
"30 dias": "30 de zile",
"5 min": "5 min",
"30 min": "30 min",
"1 hora": "1 oră",
"Cristal oscuro": "Sticlă întunecată",
"Negro puro, limpio y suave": "Negru pur, curat și moale",
"Cristal claro": "Sticlă deschisă",
"Blanco limpio y suave": "Alb curat și moale",
"Gaming morado": "Gaming mov",
"Lila con brillo": "Lila cu strălucire",
"Gaming verde": "Gaming verde",
"El neon de siempre": "Neonul clasic",
"OLED negro": "OLED negru",
"Negro absoluto: pixeles apagados, gasta menos": "Negru absolut: pixeli stinși, consumă mai puțin",
"OLED antracita": "OLED antracit",
"Gris oscuro suave, sin contraste duro": "Gri închis moale, fără contrast dur",
"Dragon rojo": "Dragon roșu",
"Rojo y negro, esquinas afiladas": "Roșu și negru, colțuri ascuțite",
"Halcon naranja": "Șoim portocaliu",
"Naranja y negro, esquinas cruzadas": "Portocaliu și negru, colțuri încrucișate",
"Militar amarillo": "Militar galben",
"Amarillo de peligro y bordes rayados": "Galben de pericol și margini dungate",
"Aura RGB": "Aura RGB",
"Bordes de colores degradados, sin curvas": "Margini colorate în degrade, fără curbe",
"Titanio": "Titan",
"Metal claro con relieve y azul": "Metal deschis cu relief și albastru",
"Sobrio blanco y negro": "Sobru alb-negru",
"Discreto y redondeado": "Discret și rotunjit",
"Terminal": "Terminal",
"Pelicula de hackers, verde sobre negro": "Film de hackeri, verde pe negru",
"Error de conexion": "Eroare de conexiune",
"Sesion caducada, repite la accion": "Sesiune expirată, repetă acțiunea",
"Sesion caducada": "Sesiune expirată",
"Codigo guardado": "Cod salvat",
"Los codigos no coinciden": "Codurile nu coincid",
"Usa entre 4 y 12 numeros": "Folosește între 4 și 12 cifre",
})

RO.update({
"PIN incorrecto": "PIN incorect",
"Primero crea el codigo de seguridad": "Creează mai întâi codul de securitate",
"El codigo ha cambiado. Escribelo otra vez.": "Codul s-a schimbat. Scrie-l din nou.",
"Huella activada": "Amprentă activată",
"Huella desactivada": "Amprentă dezactivată",
"No se pudo activar la huella": "Amprenta nu a putut fi activată",
"El portapapeles del PC esta vacio": "Clipboardul PC-ului este gol",
"Escribe o pega algo primero": "Scrie sau lipește mai întâi ceva",
"Error al subir": "Eroare la încărcare",
"Alertas guardadas": "Alerte salvate",
"Añade al menos un paso": "Adaugă cel puțin un pas",
"Maximo 20 pasos": "Maximum 20 de pași",
"Pon entre 1 y 720 minutos": "Introdu între 1 și 720 de minute",
"Ponle un nombre al boton": "Dă un nume butonului",
"Revisa el valor del paso": "Verifică valoarea pasului",
"Se ha cortado la imagen. Vuelve a pulsar Ver pantalla.": "Imaginea s-a întrerupt. Apasă din nou Vezi ecranul.",
"Codigo actual:": "Cod actual:",
"Codigo de seguridad:": "Cod de securitate:",
"Codigo nuevo (4 a 12 numeros):": "Cod nou (4 până la 12 cifre):",
"Repite el codigo nuevo:": "Repetă codul nou:",
"PIN del panel:": "PIN-ul panoului:",
"Borrar este boton?": "Ștergi acest buton?",
"Volver a mostrar los accesos originales?": "Afișezi din nou accesările originale?",
"El modo demo enseña la app con datos inventados. No se toca ningun PC. Entrar?": "Modul demonstrativ arată aplicația cu date inventate. Nu se atinge niciun PC. Intri?",
"Salir del modo demo y volver a tu PC?": "Ieși din modul demonstrativ și revii la PC-ul tău?",
"Codigo de emparejamiento incorrecto. Lo ves en la ventana de HocicoOS en el PC.": "Cod de împerechere incorect. Îl vezi în fereastra HocicoOS de pe PC.",
"Copiado en el portapapeles del PC": "Copiat în clipboardul PC-ului",
"Codigo cambiado": "Cod schimbat",
"Texto vacio": "Text gol",
"No hay nada que enviar": "Nu e nimic de trimis",
"No llego ningun archivo": "Nu a sosit niciun fișier",
"Carpeta abierta en el PC": "Folder deschis pe PC",
"Proceso protegido": "Proces protejat",
"Conexion con el PC": "Conexiunea cu PC-ul",
"Buscar programa (ej: steam, epic, chrome)": "Caută aplicația (ex.: Steam, Epic, Chrome)",
"Buscar programa instalado": "Caută aplicația instalată",
"Nombre (ej: Modo juego)": "Nume (ex.: Mod joc)",
"Minutos (1 a 720)": "Minute (1 până la 720)",
"Escribe o pega aqui el texto": "Scrie sau lipește textul aici",
"Escribe aqui y pulsa ENVIAR": "Scrie aici și apasă TRIMITE",
"Codigo de emparejamiento": "Cod de împerechere",
"Codigo": "Cod",
"Repite el codigo": "Repetă codul",
"Maximo 20 letras": "Maximum 20 de caractere",
"Escribe o dicta una orden": "Scrie sau dictează o comandă",
"MODO DEMO · datos simulados": "MOD DEMO · date simulate",
"Aun no hay datos, espera unos segundos.": "Încă nu sunt date, așteaptă câteva secunde.",
"Aun no hay pasos. Elige uno abajo y pulsa AÑADIR.": "Încă nu sunt pași. Alege unul mai jos și apasă ADAUGĂ.",
"Bajar": "Descarcă",
"Del tema": "Din temă",
"Ejecutando...": "Se execută...",
"Escuchando...": "Ascult...",
"La carpeta esta vacia. Sube algo o copia archivos en PanelPC_Archivos del PC.": "Folderul este gol. Încarcă ceva sau copiază fișiere în PanelPC_Archivos pe PC.",
"Restaurar originales": "Restaurează originalele",
"sin conexión": "fără conexiune",
"Entrando": "Consumă",
"Con bateria": "Pe baterie",
"Enchufado": "Conectat la priză",
"Cargada": "Încărcată",
"Cargando": "Se încarcă",
"cargando": "se încarcă",
"Error de conexión": "Eroare de conexiune",
"No se pudo activar el micrófono": "Microfonul nu a putut fi activat",
"ALERTA:": "ALERTĂ:",
" (toca para silenciar 1 min)": " (atinge pentru a opri sunetul 1 min)",
"Intensidad de la vibracion:": "Intensitatea vibrației:",
"Demo:": "Demo:",
" se descargaria al movil": " s-ar descărca pe telefon",
'Pulsa HABLAR y dime una orden. Di "ayuda" para ver ejemplos.': "Apasă VORBEȘTE și dă-mi o comandă. Spune „ajutor” pentru exemple.",
'Dicta con el micro de tu teclado y pulsa ENVIAR. Di "ayuda" para ver ejemplos.': "Dictează cu microfonul tastaturii și apasă TRIMITE. Spune „ajutor” pentru exemple.",
"¡A PATAZOS!": "CU LĂBUȚE!",
"Un perrito enciende el ordenador a patazos con humor.": "Un cățel pornește calculatorul cu lăbuța, cu umor.",
"Los comandos de voz se procesan en español.": "Comenzile vocale sunt procesate în spaniolă.",
"Licencia PolyForm Noncommercial 1.0.0": "Licența PolyForm Noncommercial 1.0.0",
"Sin conexion": "Fără conexiune",
"Ultimo dato recibido:": "Ultima dată primită:",
"Nunca": "Niciodată",
"Cerrar todas las sesiones": "Închide toate sesiunile",
"Escribe tu PIN para cerrar todas las sesiones:": "Scrie PIN-ul pentru a închide toate sesiunile:",
"Todas las sesiones se cerraron. Inicia sesion de nuevo.": "Toate sesiunile au fost închise. Autentifică-te din nou.",
"Todas las sesiones se cerraron (demo)": "Toate sesiunile au fost închise (demo)",
"Descarga simulada": "Descărcare simulată",
"Direccion copiada": "Adresă copiată",
"No hay una dirección del PC para copiar": "Nu există o adresă a PC-ului de copiat",
"Copia la direccion del PC:": "Copiază adresa PC-ului:",
"Token de descarga caducado o ya utilizado": "Token de descărcare expirat sau deja folosit",
"Automático": "Automat",
"Sigue el aspecto claro u oscuro del sistema": "Urmează aspectul deschis sau închis al sistemului",
"Nativo claro": "Nativ deschis",
"Nativo oscuro": "Nativ întunecat",
"Aspecto nativo del sistema, claro": "Aspect nativ al sistemului, deschis",
"Aspecto nativo del sistema, oscuro": "Aspect nativ al sistemului, închis",
})

RO.update({
"Refrigeracion": "Răcire",
"Turbo enfriar": "Răcire turbo",
"10 min": "10 min",
"1 h": "1 h",
"Sin limite": "Fără limită",
"Temperatura CPU": "Temperatura CPU",
"Ventiladores": "Ventilatoare",
"Temperatura (ultimos 10 min)": "Temperatură (ultimele 10 min)",
"Ventiladores (rpm)": "Ventilatoare (rpm)",
"Automatico": "Automat",
"Manual": "Manual",
"Maximo": "Maxim",
"Velocidad manual": "Viteză manuală",
"Guardian termico": "Gardian termic",
"Activar Turbo enfriar solo si la CPU pasa de": "Activează răcirea turbo doar dacă CPU depășește",
"°C y volver a automatico cuando se enfrie": "°C și revino la automat când se răcește",
"Activar control de ventiladores en este Mac": "Activează controlul ventilatoarelor pe acest Mac",
"Al cerrar el panel, al acabarse el tiempo o si la CPU pasa de 95 °C en manual, todo vuelve solo a lo seguro.": "La închiderea panoului, la terminarea timpului sau dacă CPU depășește 95 °C în modul manual, totul revine la setări sigure.",
"Copiar direccion": "Copiază adresa",
"Vincular un movil (codigo QR)": "Conectează un telefon (cod QR)",
"Suelta para mandarlo al ordenador": "Lasă pentru a-l trimite la calculator",
"Turbo enfriar activo - toca para quitarlo": "Răcire turbo activă - atinge pentru a o opri",
"Toca para controlar los ventiladores": "Atinge pentru a controla ventilatoarele",
"Para mover los ventiladores del Mac hay que darle permiso una vez en el propio Mac: abre HocicoOS > Mas opciones > Activar control de ventiladores. Mientras, el Turbo enfriar solo baja el consumo.": "Pentru a mișca ventilatoarele Mac-ului trebuie să dai permisiunea o dată pe Mac: deschide HocicoOS > Mai multe opțiuni > Activează controlul ventilatoarelor. Până atunci, răcirea turbo doar reduce consumul.",
"Para ver y mover los ventiladores abre LibreHardwareMonitor como administrador con Options > Remote Web Server > Run. Sin el, el Turbo enfriar baja el consumo de la CPU.": "Pentru a vedea și mișca ventilatoarele, deschide LibreHardwareMonitor ca administrator cu Options > Remote Web Server > Run. Fără el, răcirea turbo reduce consumul CPU.",
"Este PC no deja controlar los ventiladores desde Windows (pasa en muchos portatiles). El Turbo enfriar bajara el consumo de la CPU para que se caliente menos.": "Acest PC nu permite controlul ventilatoarelor din Windows (obișnuit la multe laptopuri). Răcirea turbo va reduce consumul CPU ca să se încălzească mai puțin.",
"Mira la pantalla del Mac: te pedira la contrasena": "Uită-te la ecranul Mac-ului: îți va cere parola",
"Turbo enfriar activado: ventiladores al maximo, CPU en bajo consumo.": "Răcire turbo activată: ventilatoare la maxim, CPU în consum redus.",
"Ventiladores en automatico.": "Ventilatoarele în mod automat.",
"Hecho.": "Gata.",
"Guardian termico desactivado.": "Gardian termic dezactivat.",
"Hazlo en el propio Mac: HocicoOS > Mas opciones > Activar control de ventiladores.": "Fă-o pe Mac: HocicoOS > Mai multe opțiuni > Activează controlul ventilatoarelor.",
"Valores no validos": "Valori invalide",
"Modo no valido.": "Mod invalid.",
"Este ordenador no deja mover los ventiladores.": "Acest calculator nu permite controlul ventilatoarelor.",
"Instalacion cancelada.": "Instalare anulată.",
"Listo: ya puedes controlar los ventiladores.": "Gata: acum poți controla ventilatoarele.",
"No encuentro el ayudante dentro de HocicoOS.app. Reinstala HocicoOS.": "Nu găsesc ajutorul în HocicoOS.app. Reinstalează HocicoOS.",
"Se instalo pero no responde. Prueba a reiniciar HocicoOS.": "S-a instalat, dar nu răspunde. Încearcă să repornești HocicoOS.",
"Se acabo el tiempo: ventiladores en automatico.": "Timpul a expirat: ventilatoarele revin la automat.",
"Vuelto a automatico.": "Revenit la automat.",
"CPU ya fresca: ventiladores en automatico.": "CPU e deja răcit: ventilatoarele revin la automat.",
"CPU en bajo consumo": "CPU în consum redus",
"Nombre de usuario no valido.": "Nume de utilizator invalid.",
"Solo hace falta en Mac.": "E nevoie doar pe Mac.",
})

RO.update({
"Este PC": "Acest PC",
"Apariencia": "Aspect",
"Voz y vibracion": "Voce și vibrație",
"Acerca de": "Despre",
"Volver": "Înapoi",
"Tema": "Temă",
"Demo activo": "Demo activ",
"Demo desactivado": "Demo dezactivat",
})

RO.update({
"Ctrl": "Ctrl",
"Alt": "Alt",
"Pellizca para ampliar y arrastra la imagen ampliada.": "Ciupiți pentru a mări și trageți imaginea mărită.",
"Desliza para mover el raton. Toca para clic. Pellizca para ampliar y arrastra la imagen ampliada.": "Glisați pentru a mișca mouse-ul. Atingeți pentru clic. Ciupiți pentru a mări și trageți imaginea mărită.",
"Desliza para mover el raton. Toca para clic. Dos dedos: scroll. Pellizca para ampliar y arrastra la imagen ampliada.": "Glisați pentru a mișca mouse-ul. Atingeți pentru clic. Derulați cu două degete. Ciupiți pentru a mări și trageți imaginea mărită.",
"Pantalla completa": "Ecran complet",
"Salir de pantalla completa": "Ieși din ecran complet",
"Pantalla completa no disponible en este navegador": "Ecranul complet nu este disponibil în acest browser",
"Restablecer zoom": "Resetează zoomul",
"Calidad:": "Calitate:",
"Baja": "Scăzută",
"Media": "Medie",
"Alta": "Ridicată",
"KB/s aprox.": "KB/s aprox.",
"Teclas modificadoras": "Taste modificatoare",
"Mayus": "Shift",
"Cmd / Win": "Cmd / Win",
"Lo que mas calienta": "Cele mai mari utilizări CPU",
"No hay datos de procesos.": "Nu există date despre procese.",
"No se pudieron cargar los procesos.": "Procesele nu au putut fi încărcate.",
"Cerrar": "Închide",
"Protegido": "Protejat",
"Hay una actualizacion disponible": "Este disponibilă o actualizare",
"He olvidado el codigo": "Am uitat codul",
"Simular recuperacion de PIN (solo demo)": "Simulează resetarea PIN-ului (doar demo)",
"PIN borrado (demo)": "PIN resetat (demo)",
"Se borrara el PIN y se cerraran todas las sesiones. No se modificaran botones, historial ni ajustes. ¿Continuar?": "PIN-ul va fi șters și toate sesiunile vor fi închise. Butoanele, istoricul și setările nu se vor modifica. Continui?",
"PIN borrado. Vuelve a crear el codigo con el codigo de emparejamiento.": "PIN șters. Creează un cod nou folosind codul de asociere.",
"No se pudo recuperar el PIN. Vuelve a intentarlo desde este ordenador.": "PIN-ul nu a putut fi resetat. Încearcă din nou de pe acest calculator.",
"Reiniciar el panel": "Repornește panoul",
"El panel se ha reiniciado correctamente.": "Panoul a fost repornit cu succes.",
"No se pudo reiniciar el panel. Mira ~/panel/servidor.log.": "Panoul nu a putut fi repornit. Verifică ~/panel/servidor.log.",
})

RO.update({
"Tus apps": "Aplicațiile tale",
"Ahora suena": "Redă acum",
"Ver app": "Vezi aplicația",
"Ver Música": "Vezi Muzică",
"Abre una app desde el panel y aparecerá aquí.": "Deschide o aplicație din panou și va apărea aici.",
"Abrir / mando": "Deschide / controlează",
"veces abierto": "deschideri",
"Mando": "Telecomandă",
"Esta app no tiene teclas especiales. Puedes verla como ventana remota.": "Această aplicație nu are taste speciale. Îi poți vedea fereastra de la distanță.",
"Anterior": "Anterior",
"Pausa": "Pauză",
"Reproducir": "Redă",
"Ver Spotify": "Vezi Spotify",
"Canales favoritos de YouTube": "Canale YouTube favorite",
"Nombre del canal": "Numele canalului",
"Enlace, @nombre o nombre del canal": "Link, @nume sau numele canalului",
"Añadir canal": "Adaugă canal",
"Pausa (k)": "Pauză (k)",
"−10 s (j)": "−10 s (j)",
"+10 s (l)": "+10 s (l)",
"Volumen +": "Volum +",
"Volumen −": "Volum −",
"Subtítulos (c)": "Subtitrări (c)",
"Siguiente (⇧n)": "Următorul (⇧n)",
"Pausa/continuar": "Pauză/continuare",
"Abrir Discord": "Deschide Discord",
"Silenciar micrófono": "Dezactivează microfonul",
"Ensordecer": "Dezactivează sunetul",
"Ver Discord": "Vezi Discord",
"Atajo micrófono": "Scurtătură microfon",
"Atajo ensordecer": "Scurtătură dezactivare sunet",
"Guardar atajos": "Salvează scurtăturile",
"Abrir WhatsApp": "Deschide WhatsApp",
"Ver WhatsApp": "Vezi WhatsApp",
"Juegos instalados": "Jocuri instalate",
"Abrir Spotify": "Deschide Spotify",
"Ver ventana de esta app": "Vezi fereastra aplicației",
"No se encontraron juegos instalados": "Nu s-au găsit jocuri instalate",
"Modo:": "Mod:",
"Escritorio completo": "Desktop complet",
"Ventana de app": "Fereastră de aplicație",
"Actualizar ventanas": "Reîmprospătează ferestrele",
"Elige una ventana abierta": "Alege o fereastră deschisă",
"No hay ventanas abiertas para mostrar": "Nu există ferestre deschise de afișat",
"No se pudieron cargar las ventanas": "Ferestrele nu au putut fi încărcate",
"No hay un reproductor compatible activo": "Nu este activ niciun player compatibil",
"Escribe el nombre o enlace del canal": "Introdu numele sau linkul canalului",
"No se encontró el canal. Prueba con su enlace de YouTube.": "Canalul nu a fost găsit. Încearcă linkul său YouTube.",
"Canal no valido": "Canal invalid",
"Añade primero este canal a favoritos": "Adaugă mai întâi acest canal la favorite",
"No se pudieron cargar los vídeos": "Videoclipurile nu au putut fi încărcate",
"Abriendo vídeo en el ordenador": "Se deschide videoclipul pe calculator",
"No se pudo abrir el vídeo": "Videoclipul nu a putut fi deschis",
"Ese juego no aparece instalado": "Jocul nu pare instalat",
"Abriendo el juego en Steam": "Se deschide jocul în Steam",
"No se pudo abrir el juego": "Jocul nu a putut fi deschis",
"Ventana ya no disponible": "Fereastra nu mai este disponibilă",
"No se pudo activar la ventana": "Fereastra nu a putut fi activată",
"Ventana al frente": "Fereastra a fost adusă în față",
"Accion o ventana no valida": "Acțiune sau fereastră invalidă",
"No se pudo controlar esa ventana": "Fereastra nu a putut fi controlată",
"Atajos guardados": "Scurtăturile au fost salvate",
"Tecla de mando no valida": "Tastă de comandă invalidă",
"No se pudo enviar la tecla": "Tasta nu a putut fi trimisă",
"Control multimedia simulado": "Comandă multimedia simulată",
"El vídeo se abriría en el PC y pasaría a pantalla completa (demo)": "Videoclipul s-ar deschide pe PC în ecran complet (demo)",
"El vídeo se abriría en el PC y se pondría en pantalla completa (demo)": "Videoclipul s-ar deschide pe PC în ecran complet (demo)",
"Micrófono silenciado (demo)": "Microfon dezactivat (demo)",
"Ensordecer simulado": "Dezactivarea sunetului este simulată",
"Atajo enviado a Discord": "Scurtătura a fost trimisă către Discord",
"No se pudo enviar el atajo": "Scurtătura nu a putut fi trimisă",
"Usa modificadores y una letra o número.": "Folosește taste modificatoare și o literă sau o cifră.",
"Elige primero una ventana de aplicación": "Alege mai întâi o fereastră a aplicației",
"Ventana abierta; elige su tarjeta en Remoto.": "Fereastra s-a deschis; alege cardul ei din secțiunea Remote.",
"Abre primero la app en el ordenador": "Deschide mai întâi aplicația pe calculator",
})

# --------------------------------------------------------------- modo mando 2
#   es | en | lt | zh | pl | uk | tr | de | fr | ro
_MANDO2 = [
    ("Ver ventana", "View window", "Rodyti langą", "查看窗口", "Pokaż okno", "Показати вікно", "Pencereyi gör", "Fenster zeigen", "Voir la fenêtre", "Vezi fereastra"),
    ("Buscar en YouTube", "Search YouTube", "Ieškoti YouTube", "搜索 YouTube", "Szukaj w YouTube", "Пошук на YouTube", "YouTube'da ara", "Auf YouTube suchen", "Rechercher sur YouTube", "Caută pe YouTube"),
    ("Vistos hace poco", "Recently watched", "Neseniai žiūrėti", "最近观看", "Ostatnio oglądane", "Нещодавно переглянуті", "Son izlenenler", "Zuletzt angesehen", "Vus récemment", "Văzute recent"),
    ("Busca un vídeo y tócalo para verlo en el ordenador.", "Search for a video and tap it to watch it on the computer.", "Ieškokite vaizdo įrašo ir bakstelėkite, kad žiūrėtumėte kompiuteryje.", "搜索视频，点按即可在电脑上观看。", "Wyszukaj film i dotknij go, aby obejrzeć na komputerze.", "Знайдіть відео й торкніться, щоб дивитися на комп'ютері.", "Bir video ara ve bilgisayarda izlemek için dokun.", "Suche ein Video und tippe darauf, um es am Computer anzusehen.", "Cherchez une vidéo et touchez-la pour la regarder sur l'ordinateur.", "Caută un videoclip și atinge-l ca să-l vezi pe calculator."),
    ("Buscando…", "Searching…", "Ieškoma…", "正在搜索…", "Szukanie…", "Пошук…", "Aranıyor…", "Suche…", "Recherche…", "Se caută…"),
    ("Resultados", "Results", "Rezultatai", "结果", "Wyniki", "Результати", "Sonuçlar", "Ergebnisse", "Résultats", "Rezultate"),
    ("No se pudo buscar", "Search failed", "Nepavyko ieškoti", "搜索失败", "Nie udało się wyszukać", "Не вдалося знайти", "Arama yapılamadı", "Suche fehlgeschlagen", "La recherche a échoué", "Căutarea a eșuat"),
    ("No se pudo buscar en YouTube", "Could not search YouTube", "Nepavyko ieškoti YouTube", "无法搜索 YouTube", "Nie udało się przeszukać YouTube", "Не вдалося виконати пошук на YouTube", "YouTube'da arama yapılamadı", "YouTube-Suche fehlgeschlagen", "Impossible de rechercher sur YouTube", "Nu s-a putut căuta pe YouTube"),
    ("Sin resultados", "No results", "Rezultatų nėra", "没有结果", "Brak wyników", "Немає результатів", "Sonuç yok", "Keine Ergebnisse", "Aucun résultat", "Niciun rezultat"),
    ("Micrófono", "Microphone", "Mikrofonas", "麦克风", "Mikrofon", "Мікрофон", "Mikrofon", "Mikrofon", "Micro", "Microfon"),
    ("Sonido", "Sound", "Garsas", "声音", "Dźwięk", "Звук", "Ses", "Ton", "Son", "Sunet"),
    ("Atajos de Discord", "Discord shortcuts", "Discord spartieji klavišai", "Discord 快捷键", "Skróty Discorda", "Комбінації клавіш Discord", "Discord kısayolları", "Discord-Tastenkürzel", "Raccourcis Discord", "Scurtături Discord"),
    ("Deben coincidir con los de Discord (Ajustes > Atajos de teclado).", "They must match Discord's (Settings > Keybinds).", "Jie turi sutapti su Discord nustatymais (Nustatymai > Klavišų susiejimai).", "必须与 Discord 中的设置一致（设置 > 按键绑定）。", "Muszą być takie same jak w Discordzie (Ustawienia > Skróty klawiszowe).", "Мають збігатися з налаштуваннями Discord (Налаштування > Гарячі клавіші).", "Discord'dakilerle aynı olmalı (Ayarlar > Tuş atamaları).", "Sie müssen mit Discord übereinstimmen (Einstellungen > Tastenbelegung).", "Ils doivent correspondre à ceux de Discord (Paramètres > Raccourcis clavier).", "Trebuie să coincidă cu cele din Discord (Setări > Combinații de taste)."),
    ("Pon la película o serie en el ordenador y contrólala desde aquí.", "Start the movie or show on the computer and control it from here.", "Paleiskite filmą ar serialą kompiuteryje ir valdykite jį iš čia.", "在电脑上播放电影或剧集，然后在这里控制。", "Włącz film lub serial na komputerze i steruj nim stąd.", "Увімкніть фільм або серіал на комп'ютері й керуйте ним звідси.", "Filmi veya diziyi bilgisayarda başlat ve buradan kontrol et.", "Starte den Film oder die Serie am Computer und steuere sie von hier.", "Lancez le film ou la série sur l'ordinateur et contrôlez-le d'ici.", "Pornește filmul sau serialul pe calculator și controlează-l de aici."),
    ("No suena nada", "Nothing playing", "Niekas negroja", "没有正在播放的内容", "Nic nie gra", "Нічого не грає", "Hiçbir şey çalmıyor", "Es läuft nichts", "Rien en lecture", "Nu se redă nimic"),
    ("Siguiente", "Next", "Kitas", "下一个", "Następny", "Далі", "Sonraki", "Weiter", "Suivant", "Următorul"),
    ("Subtítulos", "Subtitles", "Subtitrai", "字幕", "Napisy", "Субтитри", "Altyazılar", "Untertitel", "Sous-titres", "Subtitrări"),
]
for _f in _MANDO2:
    if _f[0] not in T:
        add(*_f[:9])
    RO[_f[0]] = _f[9]

# --------------------------------------------------------------- iluminacion RGB
#   es | en | lt | zh | pl | uk | tr | de | fr | ro
_RGB = [
    ("Iluminacion RGB", "RGB lighting", "RGB apšvietimas", "RGB 灯光", "Oświetlenie RGB", "RGB-підсвітка", "RGB aydınlatma", "RGB-Beleuchtung", "Éclairage RGB", "Iluminare RGB"),
    ("Toca para controlar las luces", "Tap to control the lights", "Bakstelėkite, kad valdytumėte šviesas", "点按以控制灯光", "Dotknij, aby sterować światłami", "Торкніться, щоб керувати світлом", "Işıkları kontrol etmek için dokun", "Tippe, um die Lichter zu steuern", "Touchez pour contrôler les lumières", "Atinge pentru a controla luminile"),
    ("Apagar luces", "Turn lights off", "Išjungti šviesas", "关闭灯光", "Wyłącz światła", "Вимкнути світло", "Işıkları kapat", "Lichter ausschalten", "Éteindre les lumières", "Oprește luminile"),
    ("Encender luces", "Turn lights on", "Įjungti šviesas", "打开灯光", "Włącz światła", "Увімкнути світло", "Işıkları aç", "Lichter einschalten", "Allumer les lumières", "Aprinde luminile"),
    ("Dispositivo", "Device", "Įrenginys", "设备", "Urządzenie", "Пристрій", "Aygıt", "Gerät", "Appareil", "Dispozitiv"),
    ("Dispositivos", "Devices", "Įrenginiai", "设备", "Urządzenia", "Пристрої", "Aygıtlar", "Geräte", "Appareils", "Dispozitive"),
    ("Color", "Color", "Spalva", "颜色", "Kolor", "Колір", "Renk", "Farbe", "Couleur", "Culoare"),
    ("Rojo", "Red", "Raudona", "红色", "Czerwony", "Червоний", "Kırmızı", "Rot", "Rouge", "Roșu"),
    ("Verde", "Green", "Žalia", "绿色", "Zielony", "Зелений", "Yeşil", "Grün", "Vert", "Verde"),
    ("Azul", "Blue", "Mėlyna", "蓝色", "Niebieski", "Синій", "Mavi", "Blau", "Bleu", "Albastru"),
    ("Blanco", "White", "Balta", "白色", "Biały", "Білий", "Beyaz", "Weiß", "Blanc", "Alb"),
    ("Morado", "Purple", "Violetinė", "紫色", "Fioletowy", "Фіолетовий", "Mor", "Lila", "Violet", "Mov"),
    ("Naranja", "Orange", "Oranžinė", "橙色", "Pomarańczowy", "Помаранчевий", "Turuncu", "Orange", "Orange", "Portocaliu"),
    ("Cian", "Cyan", "Žydra", "青色", "Cyjan", "Блакитний", "Camgöbeği", "Türkis", "Cyan", "Cyan"),
    ("Rosa", "Pink", "Rausva", "粉色", "Różowy", "Рожевий", "Pembe", "Rosa", "Rose", "Roz"),
    ("Brillo", "Brightness", "Ryškumas", "亮度", "Jasność", "Яскравість", "Parlaklık", "Helligkeit", "Luminosité", "Luminozitate"),
    ("Efectos", "Effects", "Efektai", "效果", "Efekty", "Ефекти", "Efektler", "Effekte", "Effets", "Efecte"),
    ("Efecto:", "Effect:", "Efektas:", "效果：", "Efekt:", "Ефект:", "Efekt:", "Effekt:", "Effet :", "Efect:"),
    ("Luces segun la temperatura de la CPU", "Lights based on CPU temperature", "Šviesos pagal CPU temperatūrą", "灯光随 CPU 温度变化", "Światła według temperatury CPU", "Світло залежно від температури CPU", "Işıklar CPU sıcaklığına göre", "Lichter nach CPU-Temperatur", "Lumières selon la température du CPU", "Lumini în funcție de temperatura CPU"),
    ("Azul en frio y rojo en caliente.", "Blue when cool and red when hot.", "Mėlyna kai vėsu, raudona kai karšta.", "冷时蓝色，热时红色。", "Niebieski gdy chłodno, czerwony gdy gorąco.", "Синій коли холодно, червоний коли гаряче.", "Soğukken mavi, sıcakken kırmızı.", "Blau bei kühl, rot bei heiß.", "Bleu quand c'est froid, rouge quand c'est chaud.", "Albastru când e rece și roșu când e cald."),
    ("Perfiles de OpenRGB", "OpenRGB profiles", "OpenRGB profiliai", "OpenRGB 配置文件", "Profile OpenRGB", "Профілі OpenRGB", "OpenRGB profilleri", "OpenRGB-Profile", "Profils OpenRGB", "Profile OpenRGB"),
    ("Nombre del perfil", "Profile name", "Profilio pavadinimas", "配置文件名称", "Nazwa profilu", "Назва профілю", "Profil adı", "Profilname", "Nom du profil", "Numele profilului"),
    ("Guardar perfil actual", "Save current profile", "Išsaugoti dabartinį profilį", "保存当前配置文件", "Zapisz bieżący profil", "Зберегти поточний профіль", "Mevcut profili kaydet", "Aktuelles Profil speichern", "Enregistrer le profil actuel", "Salvează profilul curent"),
    ("Todos", "All", "Visi", "全部", "Wszystkie", "Усі", "Tümü", "Alle", "Tous", "Toate"),
    ("No hay perfiles guardados", "No saved profiles", "Nėra išsaugotų profilių", "没有已保存的配置文件", "Brak zapisanych profili", "Немає збережених профілів", "Kayıtlı profil yok", "Keine gespeicherten Profile", "Aucun profil enregistré", "Nu există profile salvate"),
    ("Cargar", "Load", "Įkelti", "加载", "Wczytaj", "Завантажити", "Yükle", "Laden", "Charger", "Încarcă"),
    ("No hay dispositivos", "No devices", "Nėra įrenginių", "没有设备", "Brak urządzeń", "Немає пристроїв", "Aygıt yok", "Keine Geräte", "Aucun appareil", "Nu există dispozitive"),
    ("Escribe el nombre del perfil", "Enter the profile name", "Įveskite profilio pavadinimą", "输入配置文件名称", "Wpisz nazwę profilu", "Введіть назву профілю", "Profil adını yaz", "Gib den Profilnamen ein", "Saisissez le nom du profil", "Scrie numele profilului"),
    ("Apagadas", "Off", "Išjungta", "已关闭", "Wyłączone", "Вимкнено", "Kapalı", "Aus", "Éteint", "Oprite"),
    ("Placa base", "Motherboard", "Pagrindinė plokštė", "主板", "Płyta główna", "Материнська плата", "Anakart", "Hauptplatine", "Carte mère", "Placă de bază"),
    ("Memoria RAM", "RAM memory", "Operatyvioji atmintis", "内存", "Pamięć RAM", "Оперативна пам'ять", "RAM belleği", "Arbeitsspeicher", "Mémoire RAM", "Memorie RAM"),
    ("Tarjeta grafica", "Graphics card", "Vaizdo plokštė", "显卡", "Karta graficzna", "Відеокарта", "Ekran kartı", "Grafikkarte", "Carte graphique", "Placă video"),
    ("Tira LED", "LED strip", "LED juosta", "LED 灯带", "Taśma LED", "LED-стрічка", "LED şerit", "LED-Streifen", "Bande LED", "Bandă LED"),
    ("Raton", "Mouse", "Pelė", "鼠标", "Mysz", "Миша", "Fare", "Maus", "Souris", "Mouse"),
    ("Alfombrilla", "Mouse pad", "Pelės kilimėlis", "鼠标垫", "Podkładka", "Килимок для миші", "Mouse pad", "Mauspad", "Tapis de souris", "Covoraș"),
    ("Auriculares", "Headphones", "Ausinės", "耳机", "Słuchawki", "Навушники", "Kulaklık", "Kopfhörer", "Casque", "Căști"),
    ("Soporte de auriculares", "Headphone stand", "Ausinių stovas", "耳机支架", "Stojak na słuchawki", "Підставка для навушників", "Kulaklık standı", "Kopfhörerständer", "Support casque", "Suport pentru căști"),
    ("Bombilla", "Light bulb", "Lemputė", "灯泡", "Żarówka", "Лампочка", "Ampul", "Glühbirne", "Ampoule", "Bec"),
    ("Altavoz", "Speaker", "Garsiakalbis", "音箱", "Głośnik", "Динамік", "Hoparlör", "Lautsprecher", "Enceinte", "Difuzor"),
    ("Virtual", "Virtual", "Virtualus", "虚拟", "Wirtualny", "Віртуальний", "Sanal", "Virtuell", "Virtuel", "Virtual"),
    ("Almacenamiento", "Storage", "Saugykla", "存储", "Pamięć masowa", "Накопичувач", "Depolama", "Speicher", "Stockage", "Stocare"),
    ("Caja", "Case", "Korpusas", "机箱", "Obudowa", "Корпус", "Kasa", "Gehäuse", "Boîtier", "Carcasă"),
    ("Microfono", "Microphone", "Mikrofonas", "麦克风", "Mikrofon", "Мікрофон", "Mikrofon", "Mikrofon", "Micro", "Microfon"),
    ("Accesorio", "Accessory", "Priedas", "配件", "Akcesorium", "Аксесуар", "Aksesuar", "Zubehör", "Accessoire", "Accesoriu"),
    ("Teclado numerico", "Numeric keypad", "Skaitmeninė klaviatūra", "数字键盘", "Klawiatura numeryczna", "Цифрова клавіатура", "Sayısal tuş takımı", "Nummernblock", "Pavé numérique", "Tastatură numerică"),
    ("Portatil", "Laptop", "Nešiojamasis kompiuteris", "笔记本电脑", "Laptop", "Ноутбук", "Dizüstü", "Laptop", "Ordinateur portable", "Laptop"),
    ("Otro", "Other", "Kitas", "其他", "Inny", "Інший", "Diğer", "Andere", "Autre", "Altul"),
]
for _f in _RGB:
    if _f[0] not in T:
        add(*_f[:9])
    RO[_f[0]] = _f[9]

for _clave, _texto in RO.items():
    if _clave in T:
        T[_clave]["ro"] = _texto

# Etiquetas compuestas del selector de temas.
for _nombre_tema in (
    "Cristal oscuro", "Cristal claro", "Gaming morado", "Gaming verde",
    "OLED negro", "OLED antracita", "Dragon rojo", "Halcon naranja",
    "Militar amarillo", "Aura RGB", "Titanio", "Sobrio blanco y negro",
    "Terminal", "Automático", "Nativo claro", "Nativo oscuro",
):
    T["Temas: " + _nombre_tema] = {
        lang: T["Temas"][lang] + ": " + T[_nombre_tema][lang]
        for lang in T["Temas"]
    }
