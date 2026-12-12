# Base local: instalación y consulta de Qwen

Este material reúne clientes y pruebas prácticas con Ollama y Qwen3.5 9B para explorar instalación, API, streaming, concurrencia, memoria y ventana de contexto:

| Archivo | Uso |
|---|---|
| `3_hablar_con_qwen.sh` | Prepara el servidor local si hace falta y abre una conversación interactiva. |
| `3_cliente_minimo.py` | Envía un solo prompt a la API local y muestra la respuesta y las métricas disponibles. |
| `4_medicion_memoria.py` | Separa carga y generación y compara contextos de 2048, 4096 y 8192; registra RSS de Ollama y memoria global. |
| `4_conversacion_contexto.py` | Repite una conversación con contextos de 2048 y 8192; mide cada respuesta y comprueba el recuerdo de datos iniciales. |
| `5_cliente_api_ollama.py` | Mide respuesta completa, streaming y dos clientes simultáneos a la API HTTP nativa de Ollama. |
| `6_comparar_paralelismo.py` | Compara dos peticiones secuenciales y simultáneas con `OLLAMA_NUM_PARALLEL=1` y `2`; registra latencias, métricas API y memoria observada. |

## Requisitos

- Linux con Bash, una terminal interactiva y Git.
- Ollama instalado. El script comprueba que exista el comando, pero no instala programas del sistema. Consulta la [guía de instalación de Ollama](https://ollama.com/download/linux).
- Internet y unos 6,6 GB libres para descargar Qwen3.5 9B la primera vez. El script pregunta antes de iniciar esa descarga.
- Para ejecutar el cliente Python, Python 3.8 o posterior; solo utiliza su biblioteca estándar.

Los datos de hardware, la elección de `qwen3.5:9b` en cuantización `Q4_K_M` y las limitaciones de rendimiento medidas en este equipo se explican en el apartado 1.3 de la wiki. El tamaño indicado es el del artefacto observado para esta etiqueta y puede variar si cambia su publicación.

## Equipo de referencia y elección del modelo

La prueba se hizo en un Ryzen 7 5700U con 13 GiB de RAM y gráficos AMD integrados. En esa sesión Ollama ejecutó el modelo en CPU; la aceleración de GPU no quedó habilitada. Se eligió `qwen3.5:9b` en cuantización `Q4_K_M`: el artefacto observado ocupa 6,6 GB. La variante 27B publicada ocupa aproximadamente 17–20 GB, por encima de la RAM física del equipo incluso antes de reservar memoria para el contexto y el runtime.

La elección permite probar una configuración que sí carga, pero no garantiza calidad ni velocidad. En la prueba local, la carga dejó 2,4 GiB disponibles y usó 2,9 GiB de swap; las respuestas fueron lentas en CPU. El detalle de las mediciones y sus límites está en la wiki y describe ese equipo concreto.

## Conversación interactiva

Clona el repositorio publicado y entra en su raíz:

```bash
git clone https://github.com/IvanCS-Chenfu/Agentes-de-IA.git
cd Agentes-de-IA
```

Después ejecuta:

```bash
./uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/3_hablar_con_qwen.sh
```

El script comprueba Ollama y la etiqueta del modelo. Si no hay servidor activo, inicia `ollama serve` y guarda los modelos nuevos en `modelos/almacen/`. Si Qwen no está descargado, pregunta antes de ejecutar `ollama pull qwen3.5:9b`. Después llama a `ollama run qwen3.5:9b`, que abre el prompt `>>>`; escribe mensajes y pulsa Enter. Escribe `/bye` para salir.

Si el script inició el servidor, lo cierra al salir de la conversación. Si ya había un servidor activo, lo reutiliza y no lo detiene; en ese caso, los modelos están en el almacén que configuró ese servidor, que podría no ser el del repositorio.

## Consulta de un solo mensaje

El cliente Python presupone que Ollama está instalado, el servidor está activo y Qwen ya está descargado. Para iniciar manualmente el servidor usando el almacén del repositorio, abre una terminal desde la raíz del clon:

```bash
OLLAMA_MODELS="$PWD/modelos/almacen" ollama serve
```

En otra terminal, ejecuta el cliente con un prompt obligatorio entre comillas:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/3_cliente_minimo.py "Responde exactamente con: MODELO DISPONIBLE"
```

El programa hace una sola petición; no abre una sesión interactiva ni conserva el historial entre ejecuciones. Muestra el texto generado y, cuando Ollama los devuelve, los tokens y tiempos de carga, evaluación del prompt y generación. El cliente no descarga modelos ni inicia el servidor.

Para descargar el modelo manualmente en ese servidor, ejecuta en otra terminal:

```bash
OLLAMA_HOST=127.0.0.1:11434 ollama pull qwen3.5:9b
OLLAMA_HOST=127.0.0.1:11434 ollama show qwen3.5:9b
OLLAMA_HOST=127.0.0.1:11434 ollama list
```

El directorio `modelos/almacen/` contiene pesos descargados y está excluido de Git; cada persona los obtiene en su propio equipo. Para cerrar un servidor iniciado manualmente, vuelve a su terminal y pulsa `Ctrl+C`.

En el workspace educativo de este proyecto, los mismos recursos están bajo `repo/`; desde la raíz de ese workspace, añade ese prefijo a las rutas de ejecución y a `OLLAMA_MODELS`.

## Medición de memoria con tres contextos

La medición requiere Linux, Python 3 y una instancia local de Ollama activa con `qwen3.5:9b` descargado. No descarga modelos ni inicia o detiene el servidor. Para cada contexto (`2048`, `4096` y `8192`), el programa separa dos fases:

1. Descarga el modelo y lo carga con una petición vacía, configurando `num_ctx`; mide duración y memoria de esa carga.
2. Con el modelo residente, envía el mismo prompt de prueba, que produjo 1721 tokens en Qwen3.5 9B, con `think:false`, temperatura 0 y un máximo de 64 tokens generados. Después registra por separado la memoria y los tiempos de generación.

Al terminar cada contexto, descarga el modelo antes de pasar al siguiente. La API de Ollama permite cargar un modelo mediante una lista de mensajes vacía y configurar el tamaño de contexto en las opciones de la solicitud.

Desde la raíz del clon, ejecútalo así:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/4_medicion_memoria.py
```

Para conservar la tabla CSV fuera del repositorio:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/4_medicion_memoria.py > /tmp/medicion_memoria.csv
```

El CSV separa las columnas `load_*` de `execution_*`. Incluye duración de carga, evaluación del prompt y generación, tokens por segundo, memoria disponible y swap globales, y RSS agregado del servidor Ollama y sus procesos `llama-server`. El RSS puede incluir otras instancias de Ollama. El muestreo ocurre cada 0,1 segundos y puede no detectar picos breves. Cada contexto se mide una sola vez y en orden fijo, así que los resultados son ilustrativos y no un benchmark.

Evita ejecutar otras cargas pesadas durante la comparación. Otros procesos pueden cambiar la memoria disponible y el swap observados. El valor `num_ctx` es el límite solicitado a Ollama; `prompt_eval_count` y `eval_count` muestran cuántos tokens se procesaron y generaron realmente. `execution_load_seconds` debería quedar cerca de cero, pues el modelo se carga en la fase anterior. Un contexto mayor puede requerir más memoria, aunque la magnitud depende del modelo, el runtime y el hardware.

El programa no simula carga de pesos desde SSD. Las métricas globales no atribuyen la memoria a Ollama; el RSS agregado mejora esa observación, pero puede incluir procesos ajenos a la petición actual. Ninguna de las dos medidas demuestra *offloading* o *streaming*.

## Consultar la API: respuesta completa, streaming y concurrencia

Ollama mantiene un servidor HTTP local, normalmente en `http://localhost:11434`. El programa cliente prepara una petición y recibe el resultado a través de una de sus APIs; el modelo se ejecuta dentro del proceso servidor. La [API nativa](https://docs.ollama.com/api/introduction) usa rutas bajo `/api`, como `/api/chat` para mensajes, `/api/generate` para un prompt y `/api/embed` para embeddings. Ollama también documenta compatibilidad parcial con las APIs de OpenAI y Anthropic; consulta la [referencia de compatibilidad OpenAI](https://docs.ollama.com/api/openai-compatibility) y comprueba si la versión instalada y el modelo admiten los campos que quieres utilizar.

Esta prueba requiere Python 3, Ollama en ejecución y `qwen3.5:9b` ya descargado. No instala dependencias, no inicia ni detiene el servidor y no descarga pesos. Ejecuta desde la raíz del clon:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/5_cliente_api_ollama.py
```

El script calienta el modelo primero y deja esa petición fuera de la tabla. Después envía el mismo prompt con el mismo `num_ctx=2048`, semilla, temperatura y máximo de salida en tres condiciones: `stream:false`, `stream:true` y dos clientes de streaming simultáneos. Emite CSV por `stdout`; las respuestas generadas se imprimen por separado en `stderr`. Para guardar los datos:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/5_cliente_api_ollama.py > /tmp/ollama_api.csv
```

`duracion_s` mide la experiencia completa que observa el cliente. `ttft_s` solo está disponible con streaming; el intervalo entre fragmentos no es necesariamente tiempo entre tokens. La API nativa puede devolver conteos y duraciones de carga, prefill y generación; `tokens_s_api` se calcula con los tokens y la duración de generación del servidor. `tokens_s_pared` divide los tokens por la duración observada desde el cliente, por lo que también refleja espera y transporte. En la condición simultánea se registran por separado las dos peticiones: el ejemplo no identifica el algoritmo interno de planificación ni sirve para dimensionar un servicio.

La respuesta completa de `/api/chat` es JSON. Con `stream:true`, el cuerpo se entrega como objetos JSON por líneas; el programa extrae `message.content` hasta que llega el evento final con las métricas. El historial de chat se envía en el campo `messages` de cada llamada: la API no conserva automáticamente una conversación para el cliente.

## Conversación que crece hasta el límite de contexto

`4_conversacion_contexto.py` compara dos sesiones independientes con contextos de 2048 y 8192 tokens. Ambas reciben los mismos mensajes de usuario: saludo, nombre, afición, preguntas de recuerdo y cálculo, y tres notas largas que hacen crecer el historial. Cada sesión comienza vacía y mantiene el modelo cargado entre turnos; las respuestas del modelo también se añaden al historial.

Ejecuta la prueba desde la raíz del clon:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/4_conversacion_contexto.py
```

El CSV registra el tiempo total de cada respuesta, el tiempo de evaluación del prompt, los tokens de entrada y salida, el RSS de Ollama y la memoria global. También indica si el modelo recordó el nombre y la afición en las preguntas de control. Si Ollama rechaza una petición por contexto, la fila registra el error y la sesión termina; si el runtime recorta mensajes antiguos, la sesión puede continuar y el control de recuerdo puede fallar. En esta prueba, el contexto 2048 siguió aceptando peticiones, pero perdió los datos iniciales; 8192 conservó el historial hasta el final.

Las notas contienen texto repetido de forma intencional para llenar el contexto con un número acotado de turnos. Las dos sesiones usan las mismas entradas y ajustes de generación, aunque las respuestas pueden divergir cuando difiere el historial disponible. Cada contexto se ejecuta una vez y en orden fijo; los tiempos ilustran esta máquina y no son un benchmark.

## Concurrencia y paralelismo del servidor

`6_comparar_paralelismo.py` separa dos variables: cuántos clientes envían peticiones a la vez y cuántas solicitudes paralelas admite el servidor. Para cada valor del servidor (1 y 2), ejecuta dos peticiones iguales primero en secuencia y luego simultáneamente. Calienta el modelo antes de medir. El CSV registra tiempo total por cliente, tiempo hasta el primer fragmento, tokens y tiempos informados por la API, RSS máximo observado de Ollama, RAM disponible mínima y swap máximo.

El ajuste del servidor no se puede cambiar desde el cliente: debe fijarse al iniciar `ollama serve`. Si Ollama ya está iniciado por otra aplicación, ciérralo antes de iniciar la instancia de prueba. En una terminal, desde la raíz del clon:

```bash
OLLAMA_MODELS="$PWD/modelos/almacen" OLLAMA_NUM_PARALLEL=1 ollama serve
```

En una segunda terminal ejecuta el primer caso:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/6_comparar_paralelismo.py --server-parallelism 1 > /tmp/ollama_paralelo_1.csv
```

Detén ese servidor con `Ctrl+C`, vuelve a iniciarlo con el límite 2 y repite:

```bash
OLLAMA_MODELS="$PWD/modelos/almacen" OLLAMA_NUM_PARALLEL=2 ollama serve
```

```bash
python3 uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/6_comparar_paralelismo.py --server-parallelism 2 > /tmp/ollama_paralelo_2.csv
```

El cliente usa el mismo texto, semilla, temperatura y contexto solicitado de 2048 tokens en ambas configuraciones; genera como máximo 64 tokens. Ollama informó un contexto de 2048 en el caso de una ranura y lanzó `llama-server` con `-c 4096 -np 2` para dos ranuras. La guía de Ollama 0.40.21 advierte que la memoria de contexto crece con el número de solicitudes paralelas. El argumento `--server-parallelism` etiqueta la configuración declarada: no consulta el proceso servidor para verificar que se inició realmente con ese valor. Conserva los logs de inicio para documentar la configuración.

`respuesta_correcta` comprueba si el modelo copió exactamente la frase fijada. No evalúa calidad general. Los tiempos API son por generación; `tokens_s_pared` incluye espera desde el cliente. La muestra de RSS y memoria se toma aproximadamente cada 0,1 s y puede perder picos breves. Compara los CSV de las dos configuraciones y separa duración individual, tiempo total de dos clientes y memoria. Las ejecuciones describen este equipo, modelo y versión; no prueban qué algoritmo interno de planificación usa Ollama ni son un benchmark estadístico. El modelo debe estar descargado antes de iniciar la prueba; el cliente no instala programas, no descarga modelos y no inicia ni detiene el servidor.
