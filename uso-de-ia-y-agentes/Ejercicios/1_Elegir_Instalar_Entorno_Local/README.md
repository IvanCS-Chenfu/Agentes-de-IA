# Base local: instalación y consulta de Qwen

Este material ofrece dos formas de conversar con Ollama y un programa para observar el uso de memoria durante la inferencia de Qwen3.5 9B:

| Archivo | Uso |
|---|---|
| `3_hablar_con_qwen.sh` | Prepara el servidor local si hace falta y abre una conversación interactiva. |
| `3_cliente_minimo.py` | Envía un solo prompt a la API local y muestra la respuesta y las métricas disponibles. |
| `4_medicion_memoria.py` | Compara solicitudes con contextos de 2048 y 4096 tokens; registra métricas de Ollama y muestras globales de RAM disponible y swap. |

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

## Medición de memoria con dos contextos

La medición requiere Linux, Python 3 y una instancia local de Ollama activa con `qwen3.5:9b` descargado. No descarga modelos ni inicia o detiene el servidor. El programa hace una solicitud con `num_ctx=2048` y otra con `num_ctx=4096`; ambas usan el mismo prompt, `think:false`, temperatura 0 y un máximo de 96 tokens generados. Antes de cada solicitud descarga el modelo de la memoria de Ollama y vuelve a cargarlo para que ambas mediciones incluyan ese coste. Al final también lo descarga.

Desde la raíz del clon, ejecútalo así:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/4_medicion_memoria.py
```

Para conservar la tabla CSV fuera del repositorio:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/4_medicion_memoria.py > /tmp/medicion_memoria.csv
```

El CSV incluye el contexto solicitado, contadores y duraciones devueltos por la API, tokens generados por segundo, memoria disponible antes, mínimo muestreado y después de cada consulta, y swap usado al inicio, máximo muestreado y al final. Los campos de memoria proceden de `/proc/meminfo` y describen el sistema completo, no solo el proceso de Ollama. El muestreo ocurre cada 0,1 segundos: puede no detectar picos breves. Cada contexto se mide una sola vez, así que los tiempos son ilustrativos y no un benchmark.

Evita ejecutar otras cargas pesadas durante la comparación. Otros procesos pueden cambiar la memoria disponible y el swap observados. El valor `num_ctx` es el límite solicitado a Ollama; `prompt_eval_count` y `eval_count` muestran cuántos tokens se procesaron y generaron realmente. `load_duration` debe reflejar una carga en las dos filas. Cada configuración se mide una vez, en orden fijo, así que los resultados son ilustrativos: la caché del sistema y la carga de fondo aún pueden afectar la segunda medición.

El programa no informa RSS del proceso ni simula carga de pesos desde SSD. Por tanto, sus mediciones ilustran el efecto de dos solicitudes sobre el estado global del equipo, pero no demuestran *offloading* o *streaming*.
