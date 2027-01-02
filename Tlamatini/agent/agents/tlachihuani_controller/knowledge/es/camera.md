# La cámara de HandGI

Ábrela: **XT → Show panel → Services… → Runtime → HandGI → Camera…**.

## Encender y detener

- **Start** enciende HandGI y la cámara.
- **Pause hand control** detiene las acciones y mantiene la cámara encendida. **Ctrl+Alt+H** activa o pausa el control.
- **Turn the camera off** apaga la cámara y deja HandGI abierto. **Turn the camera on** vuelve a encenderla.
- **Stop** cierra HandGI y la cámara.

## Opciones

- **Show the picture like a mirror**: la imagen como espejo, más fácil de seguir. La mano izquierda y la derecha conservan su nombre.
- **Show the volume on the screen when a sign changes it**: muestra el volumen cuando una seña lo cambia.
- **Show the gesture and FPS banner**: un cuadro abajo a la izquierda dice qué hace cada mano. Verde: reconocido. Rojo: la acción no se pudo hacer. Ámbar: en pausa o corrigiendo. Azul: solo práctica.
- **Turn hand control on as soon as HandGI starts** activa el control por gestos al iniciar.

En la versión 1.15.1, los usuarios nuevos empiezan con el control en pausa y el indicador oculto.

## Si no funciona

- **No encuentra la cámara**: conéctala y presiona **Look for cameras again**.
- **La cámara está en uso**: cierra el programa que la usa (una videollamada, la app Cámara) e inténtalo otra vez.
- **Windows la bloquea**: Configuración de Windows → Privacidad y seguridad → Cámara, y permite las aplicaciones de escritorio.
- **No reconoce tu mano**: más luz, una mano a la vez, la muñeca dentro de la imagen, y mira **Try it…**.
- **Si va lento**, cierra los programas que consumen muchos recursos. La selección automática da prioridad a las tarjetas NVIDIA compatibles y, cuando es necesario, compara otros chips gráficos con el procesador. HandGI también funciona solo con el procesador.

HandGI filtra las motas claras u oscuras que aparecen por toda la imagen durante el reconocimiento. La vista previa se mantiene intacta. Si la imagen está oscura, ilumina la mano de frente.

HandGI nunca guarda ni envía imágenes tuyas.
