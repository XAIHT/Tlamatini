# Qué es Tlachihuani y dónde está cada cosa

Tlachihuani es el programa compañero de Tlamatini en esta computadora. Tiene cinco partes:

- **Remote-Controller**: usa este Tlamatini desde tu teléfono (Tlamatini-RC). Guía: phone.
- **HandGI**: controla Windows con tus manos frente a la cámara. Guías: signs, gestures, windows, teach, camera.
- **Flow Pills**: corre los flujos de Tlamatini en su propia ventana. Guía: flows.
- **Torrenter** (el servicio Jobs): descargas. Guía: downloads.
- **El servicio Tlachihuani** informa sobre su estado, su funcionamiento y los eventos recientes. XT inicia y detiene los componentes. Consulta la guía **services**.

Los botones de Tlachihuani están en inglés. Aquí aparecen tal como se ven en la pantalla.

## XT, el icono junto al reloj

**XT** es el icono de Tlachihuani abajo a la derecha, junto al reloj. Si no lo ves, presiona la flechita **^**. Si no está ahí, abre **Tlachihuani XT** desde el menú Inicio o el escritorio.

Clic derecho en el icono:

- **Show panel**: la ventana principal. Su botón **Services…** abre todo lo demás.
- **Remote-Controller…**: dispositivos y permisos.
- **Flow Pills…**: la ventana de flujos.
- **Start Services** / **Stop Services**: enciende o termina las cinco partes.
- **Exit Tray…**: **Hide XT and keep running** (ocultar) deja funcionando el teléfono y tus flujos. **End everything and exit** termina todo.

## A dónde ir

- Conectar el teléfono: **Show panel → Services… → xaiht.org**
- Señas de la mano: **Show panel → Services… → Runtime → HandGI → Signs…**
- Flujos: **Flow Pills…**
- Algo falló: **Show panel → Services… → See log**

## Instalar o actualizar

1. Descarga el ZIP y su archivo `.zip.sha256` desde [Releases](https://github.com/XAIHT/Tlachihuani/releases). Comprueba que el SHA-256 del ZIP coincida con el del archivo y elige **Extraer todo**.
2. Si vas a actualizar, guarda tu trabajo y elige **Exit Tray… → End everything and exit**. Quita la versión anterior instalada con el asistente mediante su propio **Uninstaller.exe** o desde Aplicaciones instaladas de Windows. Conserva tus datos.
3. Inicia sesión con la misma cuenta de Windows y ejecuta el nuevo **Installer.exe**. Revisa la versión, el operador y la carpeta de destino. Elige **Install**.

Los servicios se inician cuando lo pides. La versión de XT aparece junto a **Service overview**.

## Lo que Tlamatini puede hacer por ti aquí

Pídeselo en el chat, por ejemplo: "¿mi teléfono está conectado?", "inicia HandGI", "haz un gesto que cierre la ventana", "haz una píldora que escriba un resumen y ábrela en Flow Pills".

Escribe la llave de la computadora en XT y evita poner contraseñas en el chat. Tú decides a quién dar acceso. Los gestos que crea Tlachihuani-Controller quedan apagados.
