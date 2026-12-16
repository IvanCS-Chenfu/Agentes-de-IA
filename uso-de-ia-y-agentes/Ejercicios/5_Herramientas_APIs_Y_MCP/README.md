# Apartado 5 — Herramientas, APIs y MCP

## 5.1 — Herramienta de consulta que llama a una API local

`1_probar_herramienta_api_local.py` muestra el ciclo completo de una herramienta con Ollama y un conjunto de artículos ficticios:

1. El arnés envía al modelo el esquema de `consultar_progreso_articulo`.
2. El modelo puede devolver una llamada estructurada con `articulo_id`. Esa respuesta **solo solicita** la operación; no ejecuta Python ni hace por sí misma una petición HTTP.
3. El arnés reconoce el nombre registrado, valida el argumento y comprueba el permiso explícito `--allow-tool`.
4. El arnés llama a la función Python `consultar_progreso_articulo`.
5. Esa función envía un `GET` autenticado a la API HTTP de demostración, que corre en `127.0.0.1` dentro del mismo proceso.
6. El arnés devuelve el resultado acotado al modelo; el modelo redacta la respuesta final.

En esta implementación el agente **solicita una herramienta**, el arnés **ejecuta una función del programa**, y esa función **consulta una API**. No se lanza un programa nuevo para cada llamada.

La API solo conoce datos sintéticos. Crea una credencial aleatoria en memoria para esta ejecución; la usa el cliente HTTP, no se adjunta a mensajes del modelo, no se imprime y no se guarda en el JSON. El servidor escucha únicamente en la interfaz de loopback y se cierra al terminar.

### Requisitos y ejecución

- Python 3.10 o posterior, sin dependencias externas.
- Ollama local y `qwen3.5:9b` disponible para comparar el modelo sin datos/herramientas y con la herramienta.
- Si los modelos están en el almacén del repositorio, desde la raíz de `repo/` inicia Ollama:

  ```bash
  OLLAMA_MODELS="$PWD/modelos/almacen" ollama serve
  ```

- En otra terminal, desde la raíz de `repo/`, ejecuta la prueba con permiso explícito:

  ```bash
  python3 uso-de-ia-y-agentes/Ejercicios/5_Herramientas_APIs_Y_MCP/1_probar_herramienta_api_local.py --allow-tool
  ```

  El JSON guarda las respuestas, las llamadas estructuradas observadas, el resultado de la API y las métricas que Ollama expone. No conserva la credencial. Se puede cambiar el modelo con `--model NOMBRE` o el destino con `--output /ruta/resultado.json`.

- Los casos deterministas se pueden probar sin Ollama:

  ```bash
  python3 uso-de-ia-y-agentes/Ejercicios/5_Herramientas_APIs_Y_MCP/1_probar_herramienta_api_local.py --self-check
  ```

El *self-check* comprueba permiso denegado, esquema/formato inválido, consulta correcta, artículo inexistente, credencial incorrecta y que la respuesta no revele la credencial. No prueba la decisión del modelo de solicitar la herramienta.

### Datos de demostración

`1_articulos_sinteticos.json` contiene dos registros inventados. Para `ART-104`, la API devuelve 800 palabras totales, 530 escritas y 270 pendientes. El segundo registro permite comprobar el caso de cero palabras pendientes.

La comparación con Qwen es exploratoria: una llamada por condición y una sola tarea no demuestran una ventaja general. La respuesta directa puede abstenerse o equivocarse; se debe revisar el texto guardado y contrastarlo con el dato de la API.

También se observó Codex CLI por separado: se copió el mismo JSON sintético a un directorio temporal aislado y, en sandbox de solo lectura, Codex usó `rg` y `cat` para leerlo y respondió 270. Es evidencia de que ese producto usó su herramienta de terminal/lectura; **no** es una consulta a la API HTTP del ejercicio ni una comparación equivalente de los modelos. El registro de esa observación y de sus límites se conserva en `1_resultados_herramienta_api.json`.

## 5.2 — MCP con Qwen y Codex

Esta prueba hace visible qué aporta MCP: un cliente compatible descubre una herramienta publicada por un servidor, recibe la solicitud del modelo y llama a esa herramienta siguiendo el protocolo. El servidor lee los datos sintéticos del 5.1 y expone una única operación, de solo lectura.

### Requisitos

- Python 3.11 o posterior.
- Dependencia fijada `mcp==2.3.0` en `2_requirements.txt`.
- Ollama local y `qwen3.5:9b` para la comparación con Qwen. Si los pesos están en el almacén del repositorio, desde `repo/` se puede iniciar Ollama así:

  ```bash
  OLLAMA_MODELS="$PWD/modelos/almacen" ollama serve
  ```

Instala el SDK en un entorno virtual (ejemplo para Linux/macOS):

```bash
python3 -m venv .venv-mcp
. .venv-mcp/bin/activate
python -m pip install -r uso-de-ia-y-agentes/Ejercicios/5_Herramientas_APIs_Y_MCP/2_requirements.txt
```

### Pruebas

Desde la raíz de `repo/`:

```bash
python uso-de-ia-y-agentes/Ejercicios/5_Herramientas_APIs_Y_MCP/2_comparar_mcp.py --inspect
python uso-de-ia-y-agentes/Ejercicios/5_Herramientas_APIs_Y_MCP/2_comparar_mcp.py --self-check
python uso-de-ia-y-agentes/Ejercicios/5_Herramientas_APIs_Y_MCP/2_comparar_mcp.py --allow-tool
```

`--inspect` inicia el servidor local por STDIO, ejecuta el descubrimiento MCP y muestra versión de protocolo, capacidades y esquema. `--self-check` hace llamadas sin invocar un LLM: verifica un registro conocido, el caso de cero pendientes y el rechazo de identificadores incorrectos o inexistentes. La última orden compara Qwen sin acceso a la herramienta y con ella. `--allow-tool` concede al arnés permiso para ejecutar la única llamada de lectura. El JSON guarda prompts/respuestas, la herramienta descubierta y solicitada, el resultado que devolvió MCP, versión del protocolo y métricas disponibles.

El servidor es un proceso Python que implementa MCP mediante el SDK; no es un servicio web ni un programa que el modelo lance directamente. El transporte STDIO conecta el cliente y el servidor por los flujos estándar del proceso. El modelo Qwen no habla MCP: el arnés Python sí. El arnés transforma el esquema descubierto por MCP al formato de herramientas de Ollama, entrega esa lista al modelo, valida la solicitud y hace `tools/call` mediante el cliente MCP. Después devuelve al modelo el resultado estructurado.

### Conectar el mismo servidor a Codex

Codex ya implementa su propio host y cliente MCP. Una forma de registrarlo para uso ordinario es desde la raíz de `repo/` (con la ruta real de Python y del servidor):

```bash
codex mcp add articulos -- python3 \
  "$PWD/uso-de-ia-y-agentes/Ejercicios/5_Herramientas_APIs_Y_MCP/2_servidor_mcp_articulos.py" \
  --data "$PWD/uso-de-ia-y-agentes/Ejercicios/5_Herramientas_APIs_Y_MCP/1_articulos_sinteticos.json"
codex mcp list
```

La prueba guardada aquí usó `codex exec` con configuración MCP pasada solo a esa ejecución, `--ephemeral`, un workspace temporal vacío y sandbox `read-only`. No se añadió el servidor a la configuración personal. Se habilitó solo `consultar_progreso_articulo`; Codex lo descubrió, llamó con `ART-104`, recibió 270 pendientes y respondió 270. El modo de aprobación `writes` permitió esta herramienta marcada como de solo lectura. Comprueba siempre el servidor y las herramientas antes de conectarlos.

### Resultado observado

En la muestra del 16 de diciembre de 2026:

| Condición | Qué ocurrió | Respuesta |
|---|---|---:|
| Qwen directo, sin MCP ni datos | Interpretó `ART-104` como una referencia legal, no llamó a herramientas y agotó 100 tokens. | No determinó el dato |
| Qwen en arnés con cliente MCP | Descubrió la herramienta, pidió `consultar_progreso_articulo({"articulo_id":"ART-104"})`; el cliente hizo una llamada MCP y devolvió el resultado. | 270 palabras |
| Codex CLI con servidor MCP | Codex descubrió y llamó la herramienta con el mismo argumento; el servidor devolvió el mismo registro sintético. | 270 palabras |

Qwen: `qwen3.5:9b`, Ollama 0.40.21, CPU, temperatura 0, contexto 2048 y máximo 100 tokens. El servidor acordó protocolo `2026-07-28` con el cliente del SDK `mcp==2.3.0`. El registro de respuestas y métricas se encuentra en `2_resultados_mcp.json`.

Es una demostración de integración, no una prueba estadística ni una comparación justa de modelos: Codex y Qwen usan clientes/arneses y runtimes distintos; solo se observó una consulta por condición. La respuesta directa de Qwen quedó truncada por el límite de generación. La latencia registrada depende del sistema y la carga; no atribuye causalidad a MCP. MCP estandariza cómo se descubre y llama la operación, pero no garantiza calidad, autorización ni seguridad. Las anotaciones del servidor son metadatos declarativos; el host conserva el control y el servidor valida el identificador.

## 5.3 — Routing y cascada mediante APIs de modelos

`3_router_modelos.py` compara llamadas directas al modelo pequeño y al mayor con una cascada. El router llama a la API local de Ollama por HTTP en `127.0.0.1`; **no usa MCP**. MCP normaliza conexiones host–servidor, mientras que este ejercicio selecciona qué modelo de Ollama recibe la petición.

### Requisitos y ejecución

Se necesitan Ollama y los dos modelos de texto de la misma familia. Sus pesos se descargan localmente y no se publican en Git. Para limitar la memoria, inicia el runtime con una sola carga residente. Si usas el almacén local del repositorio, desde `repo/`:

```bash
OLLAMA_MODELS="$PWD/modelos/almacen" OLLAMA_MAX_LOADED_MODELS=1 ollama serve
```

En otra terminal, instala ambos modelos en ese runtime y verifica que estén disponibles:

```bash
ollama pull qwen3.5:0.8b
ollama pull qwen3.5:9b
ollama list
```

Después, desde `repo/`:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/5_Herramientas_APIs_Y_MCP/3_router_modelos.py --self-check
python3 uso-de-ia-y-agentes/Ejercicios/5_Herramientas_APIs_Y_MCP/3_router_modelos.py --max-loaded-models 1
```

El cliente restringe el endpoint a loopback, usa temperatura 0, contexto 2048 y hasta 96 tokens de salida. Primero ejecuta la condición modelo pequeño, luego modelo mayor y por último la cascada. Guarda versiones/digests, respuestas, llamadas y métricas de Ollama en `3_resultados_routing.json`. Las tareas y respuestas de referencia están en `3_tareas_routing.json`.

### Qué verifica la cascada

El conjunto contiene ocho problemas aritméticos ficticios con resultado entero. Para hacer visible una puerta de calidad reproducible, el ejemplo compara la respuesta con la clave exacta incluida en los datos. **La clave es un oráculo experimental**: sirve para evaluar el techo de la cascada en esta tarea cerrada, no es un verificador disponible en una aplicación general. Un sistema real necesita señales independientes adecuadas a la tarea, como tests, validación de esquema o comprobaciones de evidencia, y debe permitir abstenerse.

La medición no tiene costo monetario de API: ambos modelos corren localmente. Se registran duración de pared y tokens generados como señales de uso. La condición de una sola carga hace que la cascada pague los cambios de modelo; esa latencia pertenece a esta configuración y no es una ley general del routing.

### Resultado observado

Ollama 0.40.21 ejecutó Qwen3.5:0.8b y Qwen3.5:9b por CPU, con `OLLAMA_MAX_LOADED_MODELS=1`, temperatura 0 y una pasada por tarea. El total experimental fue de 30 llamadas contando las tres condiciones.

| Condición | Correctas | Llamadas de la condición | Tokens generados | Tiempo total de pared |
|---|---:|---:|---:|---:|
| Modelo pequeño para todo | 2/8 | 8 | 70 | 17,75 s |
| Modelo mayor para todo | 5/8 | 8 | 65 | 59,86 s |
| Cascada pequeña → mayor | 5/8 | 14 (6 escalados) | 119 | 169,39 s |

El pequeño acertó las dos tareas simples y falló las seis multietapa. El router escaló esas seis; el modelo mayor corrigió tres y también falló tres. En esta muestra la cascada igualó la exactitud del modelo mayor, con más llamadas, tokens y latencia debido a las cargas alternadas. Una pasada sobre ocho tareas no es un benchmark y no demuestra qué política funcionará en tareas reales.

![Flujo del router por API y la cascada de modelos pequeños a grandes](../../Figuras/5_Herramientas_APIs_Y_MCP/3_Enrutamiento_Cascada.svg)
