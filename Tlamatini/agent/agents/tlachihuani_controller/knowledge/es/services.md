# Los servicios de Tlachihuani y su registro

## Inicia o detén todo

Clic derecho en el icono de XT:

- **Start Services** inicia las cinco partes. HandGI enciende la cámara y Flow Pills abre su ventana.
- **Stop Services** termina las cinco partes de inmediato, incluidos los flujos y el teléfono.

Para cerrar XT y dejar todo funcionando: **Exit Tray…** → **Hide XT and keep running**.

## Solo una parte

**XT → Show panel → Services… → Runtime**. Cada parte tiene sus botones:

- **Remote-Controller**: Start, Stop, Settings….
- **HandGI**: Start, Stop, Pause (o Turn on).
- **Flow Pills**: Open, Stop.
- **Jobs host**, **Torrent engine** y **REST workspace**: las descargas.

O pídeselo a Tlamatini: "inicia Remote-Controller", "reinicia el servicio Jobs". Ella comprueba después el estado real.

## Después de encender la computadora

Los servicios quedan detenidos hasta que presiones **Start Services**. XT puede abrirse solo cuando entras a Windows, pero nunca inicia un servicio.

## Si algo falla

1. **XT → Show panel → Services… → See log**. O pídele a Tlamatini: "lee el registro de Tlachihuani".
2. Busca la última línea con **ERROR** o **WARN**.
3. Reinicia solo esa parte.
4. Si sigue igual, instala otra vez la última versión. Tus ajustes se conservan.

**Access denied** (acceso denegado) al iniciar un servicio: solo puede hacerlo la cuenta de Windows que instaló Tlachihuani.

## Colores del icono de XT

- A color: los servicios principales están listos.
- Gris: están detenidos.
