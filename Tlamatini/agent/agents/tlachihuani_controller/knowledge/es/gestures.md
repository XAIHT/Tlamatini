# Tu propio gesto (Dynamics)

Un **gesto** son dos o más señas, una después de otra, por ejemplo mano abierta y luego puño. Puede cerrar, minimizar, maximizar, restaurar, mover o cambiar el tamaño de la ventana, abrir Inicio, presionar **Page Up** o **Page Down**, o enviar **Alt+Tab** o **Ctrl+Tab**.
Ábrelo: **XT → Show panel → Services… → Runtime → HandGI → Signs…**; **Dynamics** es la segunda mitad de la página.

## Los que ya vienen

- **Minimize Window** (minimizar): mano derecha abierta y luego puño.
- **Maximize-Window** (maximizar): puño derecho y luego mano abierta.
- **Open Start** (abrir Inicio): puño izquierdo y luego mano abierta.
- **Move Window** (mover): garra derecha abierta y luego cerrada.
- **Prev Page** (página anterior): dorso izquierdo y luego mano abierta.
- **Next Page** (página siguiente): dorso derecho y luego mano abierta.
- **Resize Window** (tamaño): las dos manos hacen un marco.

## Haz uno

1. **New gesture**. Escribe un nombre y elige la acción.
2. Para cada seña, elígela en **Left hand** (izquierda) o **Right hand** (derecha) y presiona **Add stage**. Para una mano que no usas elige **Indifferent**.
3. Elige la primera etapa y presiona **Set as start**. Une las etapas en orden con **Connect**. En la última marca **Finish stage**.
4. Pon el tiempo límite: 1.5 segundos es cómodo.
5. Presiona **Accept**. El gesto se guarda **apagado**.
6. Presiona **Practice**. Si la cámara está apagada, presiona **Start camera** en esa ventana. Haz el gesto. La práctica nunca toca tus ventanas. Presiona **Done**.
7. Enciende el gesto (**On**) y presiona **Turn on hand control**.

Buena primera etapa: **Present** para la mano que vas a usar. HandGI espera hasta ver esa mano.

## Opciones especiales para una mano

- **Lock** (etapa final): mientras mantienes la seña, tu mano sostiene la ventana y la ventana la sigue. Es para **Move window** y **Resize window**.
- **Present**: la mano está a la vista, con cualquier seña.
- **Not present**: la mano está fuera de la vista.
- **Indifferent**: esa mano no importa.

Al menos una etapa necesita una seña de verdad.

## Pídele a Tlamatini que lo haga

"Haz un gesto: mano derecha abierta y luego puño derecho, cierra la ventana." Ella escribe el gesto y siempre lo deja apagado. Con un Tlachihuani anterior guarda un archivo; agrégalo con **⋯ → Import gesture…**.

## Si no funciona

- No pasa nada: ¿está encendido el control de la mano? ¿El gesto está en **On**?
- "More than one gesture matched": dos gestos encendidos usan las mismas señas. Apaga uno. Un gesto de cerrar con mano abierta y puño es igual a **Minimize Window**.
- Nunca termina: dale más tiempo, o baja un poco **Sign confidence**.
- Para repetirlo: relaja la mano un cuarto de segundo, o bájala, y vuelve a empezar.

## Alt+Tab con la tecla sostenida

En la etapa final marca **Alt** (o **Ctrl**) en la mano que se queda quieta. Cada vez que la otra mano hace su seña, avanzas un lugar. Relaja la mano quieta para elegir.

HandGI también puede aprender una **seña nueva tuya**: lo explica la guía **teach**.
