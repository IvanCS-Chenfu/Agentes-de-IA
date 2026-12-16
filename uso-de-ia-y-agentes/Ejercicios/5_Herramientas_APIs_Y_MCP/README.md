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
