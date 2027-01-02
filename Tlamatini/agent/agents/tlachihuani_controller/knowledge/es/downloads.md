# Descarga con Torrenter

Torrenter descarga archivos en segundo plano, aunque cierres su ventana.

## Empezar

1. En XT, elige **Show panel → Services… → Runtime → Torrent engine → Start** para iniciar solo el servicio de descargas y el motor. **Start Services** también inicia los demás componentes y puede encender la cámara de HandGI.
2. Abre Tlamatini y elige el espacio de descargas de Torrenter en el menú de paneles. Desde XT, **Runtime → REST workspace → Open** pide iniciar sesión. **Access → Open downloads** aprovecha tu sesión si ya está abierta.

## Descarga algo

1. Presiona **Add torrent** y elige el archivo .torrent o pega el enlace magnet.
2. Presiona **Inspect metadata** y elige los archivos. Si hay un archivo seleccionado, tiene prioridad sobre el enlace magnet. Quita la selección antes de inspeccionar un enlace.
3. Presiona **Download selected files**.

Busca en **Descargas → Torrenter → carpeta de la cuenta → identificador de la descarga**. En **Verified output** verás la ruta y las sumas de verificación. Si Windows no permite guardar en Descargas, se puede usar la carpeta **content_generated** de Tlamatini si está configurada. Consulta los errores de entrega en **General**.

## Mientras descarga

- **Pause** y **Resume**: por un rato.
- **Stop** y **Start**: conserva lo que ya descargó.
- **Cancel** cancela una transferencia incompleta y conserva los archivos. Para descargarla de nuevo, vuelve a agregarla.
- **Remove record**: lo quita de la lista y conserva los archivos.

## Borrar archivos definitivamente

1. Conserva el registro. Selecciona solo esa descarga, detén la transferencia y espera a que termine la entrega. Elige **Erase files…** y deja abierto el espacio de descargas.
2. Antes de que pasen dos minutos, abre **XT → Show panel → Services… → Access → File erasure → Review erasure**. La lista incluye los archivos de trabajo seleccionados y las copias entregadas que Torrenter puede comprobar que creó. Revisa la carpeta de destino, que puede ser `content_generated`. Se conservan las copias antiguas sin ese registro y los archivos que ya estaban en la carpeta.
3. Revisa el identificador de la descarga, la ruta completa de cada archivo y su tamaño en bytes. Elige **Authorize erasure** solo si quieres borrar todas las copias de la lista. Comprueba el resultado en el espacio de descargas.

Torrenter revisa toda la lista antes de borrar el primer archivo. Si detecta cambios en un archivo o en el destino, se detiene. Si el borrado se interrumpe, puede que ya se hayan eliminado algunos archivos. Actualiza el espacio de descargas y revisa una nueva vista previa antes de volver a intentarlo.

## Ocultar XT y seguir descargando

Clic derecho en el icono de XT → **Exit Tray…** → **Hide XT and keep running**. **End everything and exit** y **Stop Services** interrumpen las transferencias. Al reiniciar el motor, las descargas incompletas que estaban en curso se reanudan automáticamente si marcaste **Resume on host startup**. En caso contrario, elige **Resume**.

## Si no avanza

- Los "seeds" son computadoras que tienen el archivo. Con 0 conectados, espera o busca otro torrent.
- Revisa que Torrenter esté funcionando: pídele a Tlamatini "status services".

Descarga solo lo que tienes derecho a descargar.

En Tlamatini, las descargas las hace el agente **Torrenter**. Tlachihuani-Controller puede ayudarte a consultar los servicios, reiniciar Jobs o abrir la revisión de borrado. Tú autorizas el borrado en XT.
