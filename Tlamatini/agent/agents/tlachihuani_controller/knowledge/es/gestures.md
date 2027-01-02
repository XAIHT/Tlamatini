# Tu propio gesto (Dynamics)

Un **gesto** tiene de 1 a 100 etapas. Puede cerrar, minimizar, maximizar, restaurar, mover o cambiar el tamaño de la ventana activa, abrir Inicio, presionar **Page Up** o **Page Down**, o enviar **Alt+Tab** o **Ctrl+Tab**.
Ábrelo: **XT → Show panel → Services… → Runtime → HandGI → Signs…**; **Dynamics** es la segunda mitad de la página.

## Gestos incluidos en la versión 1.15.1

Los usuarios nuevos empiezan con siete gestos encendidos y el control en pausa. En cada secuencia de una mano, la otra queda en **Indifferent**.

- **Minimize Window** (minimizar) usa la derecha. Present → Open hand (mano abierta) → Closed fist (puño).
- **Maximize-Window** (maximizar) usa la derecha. Present → Closed fist → Open hand.
- **Open Start** (abrir Inicio) usa la izquierda. Present → Closed fist → Open hand.
- **Move Window** (mover) usa la derecha. Claw open (garra abierta) → Claw closed (garra cerrada) con **Lock**.
- **Prev Page** (página anterior): dorso izquierdo y luego mano abierta.
- **Next Page** (página siguiente): dorso derecho y luego mano abierta.
- **Resize Window** (cambiar el tamaño) empieza con ambas manos en Present. Haz **Front Left Hand Frame** y **Back Right Hand Frame** al mismo tiempo, ambas con **Lock**.

El octavo gesto, **Move Window 2**, viene apagado. Usa la derecha. Open hand → Claw closed con **Lock**.

## Haz uno

1. **New gesture**. Escribe un nombre y elige la acción.
2. Elige una seña o condición para **Left hand** (izquierda) y **Right hand** (derecha). Elige **Indifferent** para la mano que no uses. Presiona **Add stage**.
3. La primera etapa es el inicio. Déjala seleccionada y añade la siguiente para que se conecten automáticamente. Repite según lo necesites. Comprueba **Finish stage** en la última. Usa **Connect** para unir etapas existentes y **Set as start** para cambiar el inicio.
4. Elige un límite de tiempo entre 0,1 y 300 segundos. Prueba con 1,5 segundos para empezar.
5. Presiona **Accept**. El gesto se guarda **apagado**.
6. Presiona **Practice**. Si la cámara está apagada, presiona **Start camera** en esa ventana. Haz el gesto. La práctica nunca toca tus ventanas. Presiona **Done**.
7. Enciende el gesto (**On**) y presiona **Turn on hand control**.

Buena primera etapa: **Present** para la mano que vas a usar. HandGI espera hasta ver esa mano.

## Opciones especiales para una mano

- **Lock** (etapa final): mientras mantienes la seña, tu mano sostiene la ventana y la ventana la sigue. Es para **Move window** y **Resize window**.
- **Present** significa que HandGI detecta la mano, con o sin una seña reconocida.
- **Not present**: la mano está fuera de la vista.
- **Indifferent**: esa mano no importa.

Cada ruta desde el inicio hasta una etapa final debe incluir al menos una seña con nombre.

## Pídele a Tlamatini que lo haga

Prueba a pedirle a Tlamatini que cree un gesto para cerrar una ventana al abrir la mano derecha y luego formar un puño. El gesto nuevo queda apagado. Si tienes un archivo de gesto, usa **⋯ → Import gesture…**.

## Si no funciona

- No pasa nada: ¿está encendido el control de la mano? ¿El gesto está en **On**?
- Si varios gestos pueden terminar al mismo tiempo, HandGI bloquea la acción. Modifica o apaga uno. Un gesto de cerrar con la derecha puede coincidir con **Minimize Window**.
- Nunca termina: dale más tiempo, o baja un poco **Sign confidence**.
- Para repetirlo: relaja la mano un cuarto de segundo, o bájala, y vuelve a empezar.

## Alt+Tab con la tecla sostenida

Elige **Alt+Tab** o **Ctrl+Tab**. En la etapa final marca la tecla correspondiente, **Alt** o **Ctrl**, en una mano. Mantén su seña o condición **Present** y repite la seña con la otra mano para avanzar. Para elegir, suelta la seña que mantiene la tecla pulsada. Si usas **Present**, retira esa mano de la imagen.

HandGI también puede aprender una **seña nueva tuya**: lo explica la guía **teach**.
