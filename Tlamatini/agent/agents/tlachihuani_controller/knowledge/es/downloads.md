# Descarga con Torrenter

Torrenter descarga archivos en segundo plano, aunque cierres su ventana.

## Empezar

1. **XT → Start Services**.
2. Abre **Tlamatini → Paneles → Descargas de Torrenter**. O en XT: **Show panel → Services… → Runtime → REST workspace → Open**.

## Descarga algo

1. Presiona **Add torrent** y elige el archivo .torrent o pega el enlace magnet.
2. Presiona **Inspect metadata** y elige los archivos.
3. Presiona **Download selected files**.

Los archivos terminados quedan en **Descargas → Torrenter** (Downloads).

## Mientras descarga

- **Pause** y **Resume**: por un rato.
- **Stop** y **Start**: conserva lo que ya descargó.
- **Cancel**: lo termina para siempre.
- **Remove record**: lo quita de la lista y conserva los archivos.
- **Erase files…**: borra los archivos. XT te pregunta antes: **Show panel → Services… → Access → File erasure → Review erasure**. Tienes unos dos minutos.

## Cerrar XT y conservar las descargas

Clic derecho en el icono de XT → **Exit Tray…** → **Hide XT and keep running**. No elijas **End everything and exit** ni **Stop Services**: terminan las descargas.

## Si no avanza

- Los "seeds" son computadoras que tienen el archivo. Con 0 conectados, espera o busca otro torrent.
- Revisa que Torrenter esté funcionando: pídele a Tlamatini "status services".

Descarga solo lo que tienes derecho a descargar.

En Tlamatini, las descargas las hace el agente **Torrenter**. Tlachihuani-Controller solo inicia y detiene su servicio y lo explica.
