# Conecta tu teléfono (Tlamatini-RC), un paso a la vez

Esto se hace una sola vez. Necesitas esta computadora, tu teléfono y tu cuenta de Google.
Lo más fácil: abre **xaiht.org/guide** (o presiona **Guíame** en xaiht.org). Muestra una imagen a la vez y sigue sola.

## Los pasos

1. **En la computadora, abre Tlamatini** y déjalo abierto.
2. **Abre XT** (Tlachihuani, el icono junto al reloj). Presiona **Show panel → Services… → Runtime → Remote-Controller → Start**.
3. **Dale acceso remoto a tu cuenta de Tlamatini.** En Tlamatini abre **Paneles → Tlachihuani · Remote-Controller**, escribe tu contraseña de Tlamatini y presiona **Habilitar esta cuenta**.
4. **Crea la llave.** En xaiht.org entra con Google. Abre **Tlamatini-RC**. En **Agregar una computadora** escribe un nombre y presiona **Crear llave**. Cópiala. Solo se muestra una vez. La primera vez, el administrador debe aprobar tu cuenta de Google.
5. **Dale la llave a XT.** En XT: **Show panel → Services… → xaiht.org → Connect…**. Pega la llave y presiona **Connect**. Espera a que diga **Online**.
6. **Elige qué cuenta se puede usar desde el teléfono.** Ahí mismo presiona **Accounts…**, marca tu cuenta de Tlamatini y presiona **Save account access**.
7. **En el teléfono** abre xaiht.org, entra con la misma cuenta de Google y abre **Tlamatini-RC**. Elige tu computadora y tu cuenta, escribe "hola" y envía.

La llave abre esta computadora. Nunca la mandes por un chat, ni siquiera a Tlamatini.

## Qué significan los mensajes de XT

- **Not connected**: no hay llave. Haz los pasos 4 y 5.
- **Connecting…**: espera un momento.
- **Offline · retrying**: esta computadora no tiene internet, o xaiht.org no respondió. XT lo vuelve a intentar solo.
- **Access not accepted** trae abajo una frase que dice por qué:
  - "waiting for Tlamatini-RC approval": el administrador todavía no aprueba tu cuenta de Google. No hay nada más que hacer; espera. Tu llave se conserva.
  - "did not accept this computer's key": la llave se quitó o no es correcta. Crea otra (pasos 4 y 5).
  - "has been revoked": el administrador retiró el acceso. Habla con él y repite los pasos 4, 5 y 6.

## Cuando el teléfono no funciona

- La computadora debe estar despierta, con Tlamatini y XT abiertos.
- La lista de cuentas del teléfono está vacía: repite los pasos 3 y 6.
- La computadora aparece **Sin conexión** en el teléfono: revisa el paso 5.
- Para ocultar XT sin cortar el teléfono usa **Exit Tray… → Hide XT and keep running**.

## Varias personas

Cada persona crea su llave con su propia cuenta de Google y la agrega con **Connect…**. XT mantiene hasta ocho al mismo tiempo y una nunca desconecta a otra. Nunca compartas una llave. Una conexión puede usar hasta 16 cuentas de Tlamatini.

## Quitar el acceso

- **Disconnect** (en XT): esta computadora olvida esa llave.
- **Quitar** (en xaiht.org): la llave deja de servir de inmediato. Úsalo si perdiste una computadora.
- Desmarca una cuenta en **Accounts…**: esa cuenta ya no se puede usar desde el teléfono.
- Los permisos y cuentas viejos se borran solos. Para hacerlo ahora: **Accounts… → Erase old accounts…**. No se puede deshacer.
