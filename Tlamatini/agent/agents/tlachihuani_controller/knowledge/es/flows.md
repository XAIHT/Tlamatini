# Corre flujos en Flow Pills

Flow Pills corre los flujos que haces en Tlamatini, cada uno por separado, en su propia ventana.
Ábrelo: **XT → Flow Pills…**.

## Dos tipos de archivo

- **.flw**: un flujo de agentes del **Agentic Control Panel** de Tlamatini.
- **.fpmt**: una píldora, una lista de peticiones del **Prompt Flow Panel** de Tlamatini.

## Corre uno

1. Presiona **Open…** (Ctrl+O) o suelta el archivo en la ventana. Abrirlo nunca lo corre.
2. Presiona **Run** (F5).
3. Míralo: **RUNS** muestra cada ejecución y **LOGS** lo que dice cada agente.
4. **Pause** y **Resume** cuando lo necesites. **Stop** es Mayús+F5.

Si una píldora te pregunta algo, abajo aparece la barra **Reply**: escribe la respuesta y presiona Enter, o elige **Yes** o **No**.

## Haz una píldora con Tlamatini

Dile qué debe hacer, por ejemplo: "haz una píldora que me pregunte un tema, escriba un resumen y luego lo traduzca". Ella guarda el archivo .fpmt y lo abre en Flow Pills sin correrlo. Con **Ask Execs** encendido, te pregunta antes de correr uno.

Una píldora puede: enviar una petición, esperar unos segundos, hacerte una pregunta, decidir **Yes** o **No** y limpiar su historial. `{{last_output}}` pone la respuesta anterior en la siguiente petición.

Una píldora no puede usar Paso a paso (Multi-Turn) ni ACPX en Flow Pills. Para trabajo con herramientas, haz un flujo .flw.

## Lo que necesita

- Tlamatini instalado, porque los agentes y los modelos son suyos. No tiene que estar abierto, excepto para flujos con **Terminater**.
- Para las píldoras, los modelos de Ollama de Tlamatini.

## Límites

Hasta 256 flujos al mismo tiempo (puedes poner de 1 a 4096). Con poca memoria, los demás esperan. Cada flujo de agentes necesita unos 192 MB. Para cambiarlo, edita `max_runs` y `reserve_mb` en %LOCALAPPDATA%\XAIHT\Tlachihuani\FlowPills\settings.json.

## Cerrar la ventana

Si algo está corriendo pregunta: **Keep running** (seguir), **Stop and close** (detener y cerrar) o **Cancel**.

## Si rechaza un flujo

El mensaje dice por qué: un agente que este Tlamatini no tiene, una píldora con Multi-Turn o un archivo dañado. Corrígelo en Tlamatini, guárdalo y vuelve a abrirlo.
