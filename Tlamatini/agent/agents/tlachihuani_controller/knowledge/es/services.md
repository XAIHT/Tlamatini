# Los servicios de Tlachihuani y su registro

## Inicia o detén todo

Clic derecho en el icono de XT:

- **Start Services** intenta iniciar las cinco partes. HandGI puede encender la cámara al iniciarse. Flow Pills abre su ventana sin ejecutar flujos.
- **Stop Services** pide que se detengan los cinco componentes. Los flujos activos terminan. XT permanece abierto y puede seguir en contacto con xaiht.org, pero los mensajes del teléfono necesitan que Remote-Controller esté en ejecución.

Para ocultar XT y dejar todo funcionando, elige **Exit Tray…** → **Hide XT and keep running**.

## Solo una parte

**XT → Show panel → Services… → Runtime**. Cada parte tiene sus botones:

- **Remote-Controller**: Start, Stop, Settings….
- **HandGI**: Start, Stop, Pause (o Turn on).
- **Flow Pills**: Open, Stop.
- **Jobs host**, **Torrent engine** y **REST workspace**: las descargas.

O pídeselo a Tlamatini: "inicia Remote-Controller", "reinicia el servicio Jobs". Ella comprueba después el estado real.

## Después de encender la computadora

Los servicios se inician cuando lo pides. Si XT se abre automáticamente al entrar a Windows, solo comprueba su estado.

## Si algo falla

1. **XT → Show panel → Services… → See log**. O pídele a Tlamatini: "lee el registro de Tlachihuani".
2. Busca la última línea con **ERROR** o **WARN**.
3. Reinicia solo esa parte.
4. Si sigue igual, consulta **Instalar o actualizar** en la guía **start** antes de reinstalar.

Si aparece **Access denied** (acceso denegado), comprueba que usas la cuenta de Windows elegida como operador al instalar. Puede ser distinta de la cuenta de administrador que autorizó la instalación.

## Colores del icono de XT

- El icono a color indica que el servicio principal funciona, la API de Jobs y Remote-Controller están listos y XT está en reposo.
- El gris puede indicar inicio, apagado, disponibilidad parcial o un fallo. Consulta **Runtime** para revisar HandGI y Flow Pills por separado.
