# 3.2 — Bucle del agente y llamadas a herramientas

## Objetivo

Observar cómo Qwen propone una llamada estructurada, cómo el arnés Python la valida y cómo **la persona autoriza cada lectura** antes de que se abra un archivo. Ollama ejecuta el modelo; el programa ejecuta la función local.

## Requisitos

- Python 3.10 o posterior (solo se usan módulos de la biblioteca estándar).
- Ollama 0.40.21 o posterior en ejecución.
- `qwen3.5:9b` disponible en Ollama. En este proyecto, el almacén compartido es `../modelos/almacen/`; el valor de `OLLAMA_MODELS` debe estar definido al iniciar el servidor.

## Comprobaciones simuladas

```bash
python3 2_agente_qwen.py --self-check
```

Esta opción prueba aprobación, denegación, ruta fuera del workspace, salida mal formada y límite de pasos usando dobles. No conecta con Ollama ni lee archivos reales.

## Prueba real con Qwen

Desde esta carpeta:

```bash
python3 2_agente_qwen.py --message 'Lee dato_sintetico.txt y dime el código de referencia.'
```

Cuando Qwen proponga `leer_archivo`, el programa mostrará la ruta y preguntará `¿Autorizas esta lectura? [s/N]`. Responder `s` autoriza esa lectura concreta; cualquier otra respuesta la deniega. Para repetir la prueba, vuelve a ejecutar el comando. La ejecución real documentada más abajo registró dos turnos: Qwen solicitó leer el archivo, se autorizó esa lectura concreta y el modelo respondió `LIMA-482`. Los tiempos y el resto de datos medidos están en la tabla de resultados y en `2_resultados_agente_qwen.json`.

## Límites de esta primera versión

- La única herramienta real es lectura UTF-8 de archivos de hasta 16 000 bytes.
- Solo admite rutas relativas y resuelve enlaces simbólicos antes de comprobar que el destino sigue dentro de `3_2_Arnés/`.
- No expone escritura, terminal, búsqueda web ni acceso a red desde las herramientas. La conexión del cliente se fija a `127.0.0.1:11434`.
- Cada llamada de lectura requiere aprobación; el valor predeterminado es denegar.
- `--max-steps` limita los turnos de modelo; una llamada del último turno queda sin ejecutar porque no habría turno para procesar su resultado.
- La validación de ruta del programa reduce errores y bloquea escapes detectables; no reemplaza un sandbox del sistema operativo frente a procesos hostiles o cambios concurrentes del filesystem.

## Ejecución observada

La ejecución real se hizo con Qwen3.5 9B `Q4_K_M`, Ollama 0.40.21, CPU, contexto 4096, `temperature=0`, `think=false` y la petición «Lee `dato_sintetico.txt` y dime el código de referencia».

| Etapa | Observación |
|---|---|
| Primera respuesta del modelo | 45,812 s de pared; Ollama informó `total_duration=45,703 s`. Qwen pidió `leer_archivo(path="dato_sintetico.txt")`. |
| Permiso y herramienta | Se aprobó esa lectura concreta. El archivo tenía 199 bytes; el tiempo total de la herramienta fue 58,246 s, **incluida la espera de aprobación**, por lo que no equivale al tiempo de lectura. |
| Respuesta final del modelo | 8,862 s de pared; Ollama informó `total_duration=8,846 s`. Respondió `LIMA-482`. |

La primera llamada fue la primera inferencia tras iniciar Ollama y puede incluir carga/calentamiento; la respuesta final reutilizó el modelo ya cargado y parte del contexto. Es una ejecución ilustrativa, no un benchmark. El programa muestra la latencia por turno, pero esta versión no guarda ni desglosa todas las métricas de carga, prefill y generación.

`2_resultados_agente_qwen.json` conserva esta ejecución y los casos simulados. Las respuestas de `--self-check` usan dobles y no constituyen una segunda ejecución real con el modelo.

## Qué registrar

El programa muestra el tiempo de pared de cada respuesta del modelo, la métrica `total_duration` de Ollama cuando existe, el número de mensajes, la herramienta propuesta, el permiso y el tiempo total de la herramienta (que incluye la espera de la persona). No se deben comparar los tiempos de inferencia con los de aprobación.
