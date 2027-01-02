# Conecta tu teléfono (Tlamatini-RC), un paso a la vez

Esto se hace una sola vez. Necesitas esta computadora, tu teléfono y tu cuenta de Google.
Lo más fácil: abre **xaiht.org/guide** (o presiona **Guíame** en xaiht.org). Muestra una imagen a la vez y sigue sola.

## Los pasos

1. **En la computadora, abre Tlamatini**, inicia sesión en la cuenta que quieres usar y déjalo abierto.
2. **Abre XT** (Tlachihuani, el icono junto al reloj). Presiona **Show panel → Services… → Runtime → Remote-Controller → Start**.
3. **Dale acceso remoto a tu cuenta de Tlamatini.** En Tlamatini abre **Paneles → Tlachihuani · Remote-Controller**, escribe tu contraseña de Tlamatini y presiona **Habilitar esta cuenta**.
4. **Crea la llave.** Entra en xaiht.org con Google. Primero el administrador del sitio debe aprobar tu cuenta de Google. Abre **Tlamatini-RC**. En **Agregar una computadora** escribe un nombre y presiona **Crear llave**. Cópiala. Solo se muestra una vez.
5. **Dale la llave a XT.** En XT: **Show panel → Services… → xaiht.org → Connect…**. Pega la llave y presiona **Connect**. Espera a que diga **Online**.
6. **Elige qué cuenta se puede usar desde el teléfono.** Ahí mismo presiona **Accounts…**, marca tu cuenta de Tlamatini y presiona **Save account access**.
7. **En el teléfono** abre xaiht.org, entra con la misma cuenta de Google y abre **Tlamatini-RC**. Elige tu computadora y tu cuenta, escribe "hola" y envía.

La llave conecta XT con el sitio. En el paso 6 eliges a qué cuentas locales da acceso. Mantén la llave en privado. Nunca la mandes por un chat, ni siquiera a Tlamatini.

## Qué significan los mensajes de XT

- **Not connected**: no hay llave. Haz los pasos 4 y 5.
- **Connecting…**: espera un momento.
- **Offline · retrying** significa que XT no pudo completar la solicitud. XT lo vuelve a intentar automáticamente. Revisa tu conexión y **See log**.
- **Access not accepted** incluye el motivo.
  - Si dice “waiting for Tlamatini-RC approval”, pide al administrador del sitio que apruebe tu cuenta de Google. XT conserva tu llave.
  - Si dice “did not accept this computer's key”, la llave se quitó o es incorrecta. Repite los pasos 4, 5 y 6.
  - Si dice “has been revoked”, se retiró el acceso. Consulta al administrador y repite los pasos 4, 5 y 6.
  - Si dice “Start Remote-Controller in XT”, XT necesita terminar de retirar los permisos anteriores antes de volver a conectarse. Repite el paso 2.

## Cuando el teléfono no funciona

- Mantén la computadora activa, con Tlamatini, XT y Remote-Controller en ejecución.
- La lista de cuentas del teléfono está vacía: repite los pasos 3 y 6.
- La computadora aparece **Sin conexión** en el teléfono: revisa el paso 5.
- Para ocultar XT sin cortar el teléfono usa **Exit Tray… → Hide XT and keep running**.

## Varias personas

Cada persona crea su llave con su propia cuenta de Google y la agrega con **Connect…**. Nunca compartas una llave. XT mantiene hasta ocho conexiones y permite hasta 16 cuentas de Tlamatini por conexión. Si hay dos llaves del mismo usuario del sitio, XT conserva la conexión más reciente cuando identifica ambas. Repite el paso 6 con la nueva llave.

## Quitar el acceso

- **Disconnect** (en XT): esta computadora olvida esa llave.
- **Quitar** (en xaiht.org): la llave deja de servir de inmediato. Úsalo si perdiste una computadora.
- Para quitar una cuenta de esta conexión, desmárcala en **Accounts…** y presiona **Save account access**.
- **Erase old accounts…** aparece en **Accounts…** cuando hay una cuenta lista y otra sin conexión y sin permiso para esta conexión. Revisa los nombres antes de confirmar. Esta acción borra para siempre los permisos remotos de las cuentas indicadas en todas las conexiones, sus solicitudes, respuestas y tareas programadas en esta PC. Tus chats de Tlamatini se conservan.
