# Mueve y cambia el tamaño de las ventanas con tus manos

## Mover una ventana con la garra

Ya viene como **Move Window**, y está encendido.

1. Haz clic en la ventana que quieres mover.
2. Levanta la mano derecha: pulgar e índice separados, los otros tres dedos arriba. Esa es **Claw open** (garra abierta).
3. Junta el pulgar con el índice. Esa es **Claw closed** (garra cerrada): ya tienes la ventana.
4. Mueve la mano. La ventana la sigue.
5. Separa los dedos para soltarla.

El control de la mano debe estar encendido (**Turn on hand control**, o **Ctrl+Alt+H**).

## Cambiar el tamaño con las dos manos

Ya viene como **Resize Window**.

1. Haz clic en la ventana.
2. Haz dos esquinas con el pulgar y el índice, como quien encuadra una foto: una mano muestra la palma y la otra el dorso.
3. La ventana toma el tamaño que hay entre tus manos. Sepáralas o júntalas.
4. Relaja las manos para soltar.

Los dos marcos deben ser esquinas opuestas: **Front Left Hand Frame** con **Back Right Hand Frame**, o **Back Left Hand Frame** con **Front Right Hand Frame**.

## Haz el tuyo

En **Gestures → Dynamics → New gesture** elige **Move window** y, en la etapa final, marca **Lock** en la mano que sostiene. Para **Resize window** usa dos marcos opuestos y marca **Lock** en las dos.

**Lock** significa: mientras mantienes esa seña, tu mano sostiene la ventana y la ventana la sigue. Cuando relajas la mano, la suelta.

## Haz que se sienta mejor

**Dynamics → Edit**, elige la etapa final y presiona **Left settings…** o **Right settings…**. Cambia una sola cosa a la vez:

- La ventana tiembla con la mano quieta: sube **Noise multiplier**.
- Tarda en seguirte: sube **Speed response** y pon **Inertia** en 0.
- Se suelta muy pronto: sube **Lost in view**.
- Tu mano no llega a la orilla de la pantalla: sube **Horizontal travel** o **Vertical travel**.

Presiona **Accept** en las dos ventanas. **Reset all** regresa todo al principio.

## Milímetros reales

En el grupo **Metric** escribe el ancho y el alto de tu pantalla en milímetros. Después puedes poner pasos y límites de velocidad en milímetros. Déjalos en 0 si no los necesitas.

## Otros gestos para ventanas

**Close window** envía Alt+F4 a la ventana de enfrente. Si el programa pregunta si quieres guardar, contéstale. **Minimize**, **Maximize** y **Restore** también actúan sobre la ventana de enfrente.
