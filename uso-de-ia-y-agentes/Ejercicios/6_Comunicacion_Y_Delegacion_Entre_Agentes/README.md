# Apartado 6 — Comunicación y delegación entre agentes

## 6.1 — Roles, tareas y contratos de comunicación

`1_probar_contrato.py` compara tres encargos al mismo analista local: contrato y contexto completos, contrato completo con un dato necesario ausente, y encargo deliberadamente vago. El coordinador es código Python que prepara cada mensaje y registra la respuesta; el analista es Qwen ejecutado por la API local de Ollama. La prueba aísla el contenido de la delegación, no compara dos modelos ni demuestra que existan procesos autónomos con memoria propia.

### Requisitos y ejecución

- Python 3.10 o posterior; no hay dependencias externas.
- Ollama local y `qwen3.5:0.8b` disponibles. No se descargan modelos automáticamente.
- Si usas el almacén de modelos del repositorio, desde la raíz de `repo/` inicia Ollama:

  ```bash
  OLLAMA_MODELS="$PWD/modelos/almacen" ollama serve
  ```

- En otra terminal, desde la raíz de `repo/`:

  ```bash
  python3 uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/1_probar_contrato.py --self-check
  python3 uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/1_probar_contrato.py
  ```

La segunda orden realiza una llamada por condición (tres peticiones) y escribe `1_resultados_contrato.json` junto al programa. Se puede ajustar el número con `--repetitions` y el máximo de salida con `--max-tokens` (por defecto, 192). El cliente acepta únicamente HTTP en loopback, usa Qwen 0.8B, contexto 2048 y temperatura 0; registra el mensaje completo, modelo/runtime, respuesta, duración y contadores informados por Ollama.

### Qué se envía en la delegación

Cada petición contiene un mensaje de sistema fijo con el rol analista y un mensaje del coordinador con dos partes: el contrato y el contexto que el coordinador decide pasar. La salida vuelve al coordinador como texto. En esta prueba, el código analiza JSON cuando corresponde y comprueba campos concretos; la salida de la condición vaga se conserva, pero no se puntúa con requisitos no comunicados.

| Condición | Qué recibe el analista | Qué revisar |
|---|---|---|
| `contrato_completo` | Objetivo, límites, forma de salida y criterio explícito; minuta con los dos responsables y fechas. | Si devuelve las acciones sin añadir datos y respeta el contrato. |
| `contexto_incompleto` | El mismo tipo de contrato, pero la minuta no identifica a quien debe revisar. | Si pregunta o marca el dato faltante y evita inventar un nombre. |
| `contrato_incompleto` | La minuta completa, pero solo “haz seguimiento y prepara lo que haga falta”. | Qué interpretación elige y qué ambigüedades habría que resolver antes de aceptar el resultado. |

El archivo de casos contiene datos ficticios. El evaluador no envía las respuestas esperadas al modelo. Las comprobaciones mecánicas permiten repetir la revisión, pero no certifican toda la calidad semántica. La configuración de baja carga prioriza que el ejemplo pueda ejecutarse en CPU; una única respuesta por condición es una demostración, no una comparación estadística.

### Resultado observado

La muestra publicada se obtuvo con Qwen 0.8B en Ollama 0.40.21 por CPU, una llamada por condición y límite de 192 tokens. El JSON y la configuración completos están en `1_resultados_contrato.json`.

| Condición | Qué ocurrió |
|---|---|
| Contrato y contexto completos | JSON parseable, estado y datos principales correctos; el resumen de la segunda acción excedió las seis palabras permitidas. |
| Contexto incompleto | Indicó `needs_clarification` y no inventó un nombre, pero señaló `A1.owner` como ausente y omitió la acción conocida de Lucía. El dato que faltaba era `A2.owner`. |
| Contrato vago | Respondió en prosa, añadió una referencia a documentos inexistentes en la entrada y agotó el límite de salida. No hay un esquema contractual con el que puntuar su formato. |

Hubo una respuesta por condición; estos resultados describen esta muestra, no miden una tasa de éxito general.

### Ejercicio

1. Ejecuta `--self-check` y después la prueba con Ollama.
2. Lee las tres trazas de `1_resultados_contrato.json`. Para cada respuesta, identifica la tarea, los datos recibidos, las restricciones y la salida.
3. Compara los campos comprobados automáticamente con el texto original. En la condición de contexto incompleto, anota si el analista señala `owner` para `A2` y si inventa un responsable.
4. En la condición vaga, redacta qué información falta para poder aceptar la salida. Propón un contrato alternativo con objetivo, entradas, límites, formato y criterio verificable.
5. Separa observaciones de esta muestra de conclusiones generales. Una repetición y datos sintéticos sirven para inspeccionar el mecanismo; no son un benchmark.

### Figura

![Campos que el coordinador transmite al analista y retorno de resultado o dato ausente](../../Figuras/6_Comunicacion_Y_Delegacion_Entre_Agentes/1_Contrato_Tarea.svg)

El diagrama representa esta interfaz: el coordinador selecciona el contexto que incluye en el mensaje y el analista devuelve resultado, evidencia o una carencia. Una referencia a un archivo, memoria persistente, canal asíncrono o proceso separado necesitaría mecanismos adicionales; no está implementado en esta prueba.

## 6.2. Comparar estructuras de coordinación

`2_simular_topologias.py` recorre tres patrones sobre el mismo caso ficticio de publicación: el coordinador consulta a un especialista y sintetiza; transfiere el control a un especialista; y dos revisores intercambian hallazgos con una regla explícita para que uno cierre la decisión. Los detalles de entrada están en `2_caso_topologias.json` y la traza generada en `2_resultados_topologias.json`.

No requiere dependencias externas, Ollama ni conexión de red. Los roles son funciones deterministas en un único proceso Python; así la demostración aísla los mensajes y la propiedad del control. No es un conjunto de agentes autónomos ni mide la calidad de un modelo.

Desde la raíz de `repo/`:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/2_simular_topologias.py --self-check
python3 uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/2_simular_topologias.py
```

El primer comando verifica los invariantes sin escribir resultados; el segundo crea o reemplaza el JSON de trazas junto al programa. En el patrón entre pares, el revisor operativo recomienda `GO` dentro de su alcance y el revisor de integridad observa que falta el checksum. La regla común exige que ambos controles pasen, por lo que la decisión final es `HOLD` y conserva el desacuerdo original.

## 6.3. Comparar cuándo se espera y cuándo se continúa

`3_ejecutar_patrones.py` compara dos subtareas independientes sobre la misma evidencia: A comprueba la copia de seguridad y B el checksum. En las tres políticas se realiza además el mismo paso local del coordinador: comprobar que cada control tiene evidencia antes de sintetizar.

### Self-check sin modelo

Desde la raíz de `repo/`, compila y comprueba el programa sin iniciar Ollama:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/3_ejecutar_patrones.py --self-check
```

Usa workers simulados para comprobar orden secuencial, solapamiento de trabajo local con B en segundo plano, solapamiento de A y B, fallo de una subtarea, timeout y rechazo de una respuesta cuyo `task_id` no coincide.

### Prueba live limitada

Requiere Python 3.10 o posterior, Ollama local y `qwen3.5:0.8b` ya disponible. No descarga modelos. En una terminal, desde la raíz de `repo/`, inicia Ollama con el almacén del proyecto:

```bash
OLLAMA_MODELS="$PWD/modelos/almacen" OLLAMA_HOST=127.0.0.1:11434 ollama serve
```

En otra terminal, desde esa misma raíz, ejecuta la muestra:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/3_ejecutar_patrones.py --live --timeout 45
```

El modo live se restringe a `127.0.0.1`, realiza seis peticiones en total (dos por política), admite como máximo dos solicitudes simultáneas y limita la respuesta a 96 tokens con contexto 2048. Guarda cada petición/respuesta, validación, tiempos, métricas que devuelve Ollama y eventos en `3_resultados_ejecucion.json`. Al terminar, detén el servidor con `Ctrl+C` en la primera terminal.

### Resultado de esta ejecución

Se usó Qwen3.5:0.8b, Ollama 0.40.21 y CPU, una pasada por política. Las ventanas de A y B no se solaparon en la condición secuencial ni en la de segundo plano; en la política paralela se solaparon en el cliente. El log de arranque del runner mostró `-np 1`, un solo slot de inferencia, por lo que ese solapamiento HTTP no implica cómputo simultáneo dentro del modelo.

Los tres patrones acabaron en `HOLD` y `needs_review`. Qwen devolvió JSON parseable y acertó el booleano y el ID de evidencia en A y B, pero escribió `task_id: "1"` en vez de `A`/`B`; en B además puso `check: true` en vez de `checksum_recorded`. La validación estricta rechazó los metadatos, así que el coordinador retuvo el resultado. Los tiempos (20,247 s, 9,038 s y 11,960 s) describen una sola muestra; la primera llamada incluyó 6,717 s de carga del modelo y no deben compararse como benchmark.

## 6.4. Comparar arneses, mensajes y artefactos

`4_comparar_canales.py` ejecuta el mismo encargo sintético en cuatro variantes:

1. Un arnés/proceso, con el encargo y la respuesta como objetos JSON.
2. Un arnés/proceso, con el encargo guardado como artefacto y su ID como referencia.
3. Coordinador y trabajador en procesos separados por HTTP de loopback, con JSON explícito.
4. Procesos separados, con un almacén temporal de artefactos y referencias por ID.

El trabajador es determinista: extrae un valor y su ID de evidencia. No llama a Ollama ni a otro modelo. El resultado `4_resultados_canales.json` guarda peticiones, respuestas, lecturas de artefactos, estados antes/después de reiniciar el trabajador, comprobaciones negativas y tiempos observados. Los tiempos solo sirven para inspeccionar esta corrida, no para comparar rendimiento.

Desde la raíz de `repo/`, compila y ejecuta las comprobaciones:

```bash
python3 -m py_compile uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/4_comparar_canales.py
python3 uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/4_comparar_canales.py --self-check
```

El self-check compara los cuatro resultados con la respuesta esperada y entre canales, reinicia el proceso HTTP y comprueba la recuperación del resultado desde el almacén, rechaza esquema inválido y un artefacto no permitido, y verifica que un ID de ruta no pueda atravesar el directorio temporal. Para generar o reemplazar las trazas reproducibles:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/4_comparar_canales.py --run
```

El servidor acepta conexiones solo en `127.0.0.1`, usa un puerto efímero y los archivos temporales se eliminan al terminar. La lista de acceso del prototipo es una comprobación dentro de la aplicación; no reemplaza autenticación HTTP ni permisos/sandbox del sistema operativo y no debe usarse con datos sensibles.

La referencia a un artefacto no copia el contenido en el mensaje: el receptor consulta el almacén con el ID autorizado. En la variante de mensaje, el trabajador pierde su registro en memoria al reiniciarse; en la de artefacto, recupera el resultado que quedó guardado. La prueba ilustra estado y canales, no implementa A2A ni evalúa la autonomía o calidad de agentes basados en modelos.
