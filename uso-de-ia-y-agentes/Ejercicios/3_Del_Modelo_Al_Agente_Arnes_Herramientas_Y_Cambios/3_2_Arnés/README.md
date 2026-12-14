# 3.2 — Bucle del agente y llamadas a herramientas

## Objetivo

Observar cómo Qwen propone una llamada estructurada, cómo el arnés Python la valida y cómo **la persona autoriza cada lectura** antes de que se abra un archivo. Ollama ejecuta el modelo; el programa ejecuta la función local.

## Requisitos

- Python 3.10 o posterior (solo se usan módulos de la biblioteca estándar).
- Ollama 0.40.21 o posterior en ejecución.
- `qwen3.5:9b` disponible en Ollama. En el repositorio, el almacén local compartido está en `modelos/almacen/` desde la raíz; esa carpeta no contiene los pesos en Git y debe existir en el equipo que ejecuta la prueba.

## Iniciar Ollama y ejecutar el cliente

El programa Python no carga los pesos por sí mismo: envía peticiones a Ollama en `127.0.0.1:11434`. Hay que iniciar el servidor con `OLLAMA_MODELS` apuntando al almacén local del repositorio. Desde la raíz de un clon del repositorio `Agentes-de-IA`, abre una primera terminal y ejecuta:

```bash
export OLLAMA_MODELS="$(pwd)/modelos/almacen"
ollama serve
```

Deja esa terminal abierta. En la prueba de este workspace, el comando equivalente fue:

```bash
env OLLAMA_MODELS=/home/chenfu/Wiki/repositorios/Agentes-de-IA/repo/modelos/almacen ollama serve
```

La ruta absoluta puede ser distinta en otro equipo. Lo importante es que termine en `modelos/almacen`, que contiene el almacén local usado por el proyecto. Si ya hay otro servidor Ollama escuchando en el puerto `11434`, detén ese proceso y reinícialo con la variable apuntando al almacén correcto; cambiarla en la terminal de Python no reconfigura un servidor que ya está en marcha.

Abre una segunda terminal. Desde la raíz del clon, cambia a esta carpeta y comprueba que Ollama ofrece el modelo:

```bash
cd uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés
ollama list
```

Después ejecuta una comprobación simulada o la conversación real:

```bash
python3 2_agente_qwen.py --self-check
python3 2_agente_qwen.py --message 'Lee dato_sintetico.txt y dime el código de referencia.'
```

En la prueba real, el primer `POST /api/chat` hizo que Ollama cargara `qwen3.5:9b` para inferencia si no estaba ya residente. No se usó `ollama run`: el cliente Python habla con la API local, recibe la solicitud estructurada de herramienta, pregunta permiso y vuelve a llamar a la API con el resultado de lectura.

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
