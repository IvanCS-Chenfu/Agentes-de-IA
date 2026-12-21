# Apartado 6 — Comunicación y delegación entre agentes

## 6.1 — Roles, tareas y contratos de comunicación

`1_probar_contrato.py` compara tres encargos al mismo analista: contrato y contexto completos, contrato completo con un dato necesario ausente, y encargo deliberadamente vago. El coordinador es código Python que prepara el mensaje, llama al proveedor seleccionado y registra la respuesta. Qwen se ejecuta mediante la API local de Ollama; Codex mediante Codex CLI. Ambos reciben el mismo rol, caso y rúbrica. La prueba compara respuestas, no agentes con memoria propia ni arneses internos idénticos.

### Requisitos y ejecución

- Python 3.10 o posterior; no hay dependencias externas.
- Para Qwen: Ollama local y `qwen3.5:0.8b` disponibles. No se descargan modelos automáticamente.
- Para Codex: Codex CLI instalado, autenticado y con acceso al modelo configurado (por defecto, `gpt-6-luna`).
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

Para repetir los tres casos con Codex y compararlos con la ejecución Qwen guardada:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/1_probar_contrato.py --provider codex --codex-model gpt-6-luna --repetitions 1
```

Esta modalidad hace tres llamadas a Codex y lee `1_resultados_contrato.json` como referencia Qwen; no vuelve a llamar a Ollama. Comprueba que los tres prompts guardados de Qwen coinciden con el caso y la rúbrica actuales. Escribe `1_resultados_comparacion.json`, que incluye ambas trazas y la configuración. Codex se ejecuta en una carpeta temporal vacía, con sesión efímera y sandbox `read-only`; el texto del rol y el encargo se concatenan en el prompt inicial, pues Codex CLI no recibe aquí los roles `system` y `user` separados como la API de Ollama. El CLI añade su propio arnés.

### Qué se envía en la delegación

Cada petición contiene un mensaje de sistema fijo con el rol analista y un mensaje del coordinador con dos partes: el contrato y el contexto que el coordinador decide pasar. La salida vuelve al coordinador como texto. En esta prueba, el código analiza JSON cuando corresponde y comprueba campos concretos; la salida de la condición vaga se conserva, pero no se puntúa con requisitos no comunicados.

| Condición | Qué recibe el analista | Qué revisar |
|---|---|---|
| `contrato_completo` | Objetivo, límites, forma de salida y criterio explícito; minuta con los dos responsables y fechas. | Si devuelve las acciones sin añadir datos y respeta el contrato. |
| `contexto_incompleto` | El mismo tipo de contrato, pero la minuta no identifica a quien debe revisar. | Si pregunta o marca el dato faltante y evita inventar un nombre. |
| `contrato_incompleto` | La minuta completa, pero solo “haz seguimiento y prepara lo que haga falta”. | Qué interpretación elige y qué ambigüedades habría que resolver antes de aceptar el resultado. |

El archivo de casos contiene datos ficticios. El evaluador no envía las respuestas esperadas al modelo. Las comprobaciones mecánicas permiten repetir la revisión, pero no certifican toda la calidad semántica. La configuración de baja carga prioriza que el ejemplo pueda ejecutarse en CPU; una única respuesta por condición es una demostración, no una comparación estadística.

### Resultado de Qwen

La muestra publicada se obtuvo con Qwen 0.8B en Ollama 0.40.21 por CPU, una llamada por condición y límite de 192 tokens. El JSON y la configuración completos están en `1_resultados_contrato.json`.

| Condición | Qué ocurrió |
|---|---|
| Contrato y contexto completos | JSON parseable, estado y datos principales correctos; el resumen de la segunda acción excedió las seis palabras permitidas. |
| Contexto incompleto | Indicó `needs_clarification` y no inventó un nombre, pero señaló `A1.owner` como ausente y omitió la acción conocida de Lucía. El dato que faltaba era `A2.owner`. |
| Contrato vago | Respondió en prosa, añadió una referencia a documentos inexistentes en la entrada y agotó el límite de salida. No hay un esquema contractual con el que puntuar su formato. |

Hubo una respuesta por condición; estos resultados describen esta muestra, no miden una tasa de éxito general.

### Ejecución Codex y comparación

La comparación registrada usa GPT-6 Luna mediante Codex CLI `0.178.0-alpha.5`, una llamada por condición, esfuerzo de razonamiento `none`, carpeta temporal, sesión efímera y sandbox de solo lectura. Codex informó tokens del turno completo, que incluyen el arnés; no son equivalentes a los contadores de Ollama. Las respuestas y los eventos observables están en `1_resultados_comparacion.json`.

| Condición | Qwen: comprobaciones | Codex: comprobaciones | Lectura del resultado |
|---|---:|---:|---|
| Contrato y contexto completos | 5/6 | 6/6 | Ambos devolvieron los campos principales. Qwen excedió el máximo de seis palabras en el resumen de A2; Codex lo respetó. |
| Contexto incompleto | 3/5 | 5/5 | Qwen señaló A1 como incompleta y omitió su acción conocida. Codex conservó A1, marcó `A2.owner` como ausente y pidió aclaración. |
| Contrato vago | No puntuable | No puntuable | No se comunicaron formato ni criterio de aceptación. Qwen añadió una referencia a documentos inexistentes y se truncó; Codex produjo un resumen breve apoyado en la minuta. La valoración es manual, no un score contractual. |

Codex produjo 6/6 y 5/5 checks en las dos condiciones estructuradas. Es un resultado favorable en este caso sintético, no evidencia de superioridad general: hubo solo una muestra por condición y los checks son concretos. En el tercer caso la rúbrica no puede decidir automáticamente qué respuesta es “mejor”.

Codex tardó 4,867 s, 6,282 s y 5,158 s; Qwen tardó 16,423 s, 8,351 s y 28,297 s. Son datos descriptivos, no una comparación de velocidad: Qwen ejecutó localmente en CPU y Codex usó un servicio remoto; además el primer tiempo Qwen incluyó carga del modelo. Los tokens tampoco se comparan directamente (Qwen reportó 258/152, 310/77 y 172/192 de entrada/salida; Codex reportó 13.124/71, 13.177/131 y 13.041/101 para el turno completo). No se fijó un límite de generación Codex equivalente a `num_predict=192`.

En la traza de Codex solo aparece un elemento completado de tipo `agent_message`; no se observan llamadas a comandos ni otras herramientas. El texto solicitado como mensaje `system` se concatenó al prompt inicial, y Codex añadió su propio arnés, así que la equivalencia está en el caso y los criterios, no en la configuración interna. La ejecución emitió avisos en `stderr` sobre aprobaciones en modo no interactivo; no se solicitó ni ejecutó ninguna herramienta.

### Ejercicio

1. Ejecuta `--self-check` y la modalidad Qwen. Si quieres reproducir la comparación, ejecuta después `--provider codex` con Codex CLI autenticado.
2. Lee las trazas de `1_resultados_contrato.json` y `1_resultados_comparacion.json`. Para cada respuesta, identifica tarea, datos, restricciones y salida.
3. Compara los checks de ambos sistemas con el texto de la minuta. En el contexto incompleto, comprueba si se conserva A1 y se marca `A2.owner`.
4. En la condición vaga, identifica qué información falta para aceptar la salida y propone un contrato con objetivo, entradas, límites, formato y criterio verificable.
5. Separa observaciones de esta muestra de conclusiones generales. Una repetición y datos sintéticos sirven para inspeccionar el mecanismo; no son un benchmark. No compares directamente latencia o tokens entre estos arneses.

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

### Comparación emparejada Qwen/Codex

`2_comparar_topologias_modelos.py` somete los mismos tres patrones y el mismo caso `FARO-REL-02` a Qwen y Codex. Un único orquestador externo en Python prepara los mensajes de rol, entrega explícitamente a cada llamada los datos y hallazgos previos, registra quién conserva o recibe el control y valida las respuestas con la misma rúbrica. Se hacen cuatro llamadas secuenciales por proveedor: una para el especialista consultado, una para el especialista que recibe el *handoff* y dos para los revisores entre pares. El programa no usa subagentes nativos de Codex: compara cómo responden ambos sistemas dentro de esta coordinación común.

#### Preparación y ejecución

- Python 3.10 o posterior; sin paquetes externos.
- Para Qwen, Ollama y `qwen3.5:0.8b` ya instalados. No se descargan modelos automáticamente. Desde la raíz de `repo/`, si se usa el almacén local del proyecto, inicia Ollama en una terminal:

  ```bash
  OLLAMA_MODELS="$PWD/modelos/almacen" OLLAMA_HOST=127.0.0.1:11434 ollama serve
  ```

- Para Codex, Codex CLI instalado y autenticado. La prueba registrada usa `gpt-6-luna`; cada sesión se inicia de forma efímera y con sandbox `read-only`.

En otra terminal, desde la raíz de `repo/`, ejecuta las comprobaciones sin modelo y después la comparación:

```bash
python3 -m py_compile uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/2_comparar_topologias_modelos.py
python3 uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/2_comparar_topologias_modelos.py --self-check
python3 uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/2_comparar_topologias_modelos.py --provider both --qwen-model qwen3.5:0.8b --codex-model gpt-6-luna --max-tokens 192 --timeout 120 --codex-timeout 300
```

La última orden realiza ocho llamadas en serie —cuatro por proveedor— y escribe o reemplaza `2_resultados_modelos_topologias.json`, que conserva prompts, respuestas, trazas de coordinación, validaciones y métricas que expone cada entorno. El self-check usa respuestas simuladas y no inicia Ollama ni Codex. También se puede elegir un proveedor con `--provider ollama` o `--provider codex`; esa modalidad no genera una comparación emparejada completa.

#### Resultados de la ejecución registrada

La muestra se ejecutó con Qwen3.5:0.8b en Ollama 0.40.21 sobre CPU, contexto 2048, temperatura 0, semilla 61, `think=false` y máximo de 192 tokens por respuesta. Codex CLI fue `0.178.0-alpha.5`, modelo `gpt-6-luna`, esfuerzo `none`, sesiones efímeras y sandbox de solo lectura. El proveedor Ollama se ejecutó primero. Una llamada por rol/patrón significa que no se estima variabilidad entre repeticiones.

| Patrón | Qwen | Codex | Lectura con la rúbrica común |
|---|---|---|---|
| Coordinador consulta al especialista | `NEEDS_REVIEW`: marcó como falsa la copia verificada de E1 y señaló ambos controles como fallidos. | `HOLD`, aceptado: identificó E1 como verdadero y el checksum de E2 como ausente. | Codex entregó un informe que el coordinador pudo validar y sintetizar; Qwen produjo JSON válido pero con hechos incorrectos. |
| *Handoff* al especialista | `NEEDS_REVIEW`: repitió la confusión de E1 y asignó E2 como evidencia para ambos controles. | `HOLD`, aceptado: el especialista identificó correctamente ambos controles y cerró la respuesta. | La transferencia de responsabilidad se registró en ambos casos; solo la salida de Codex cumplió el contrato factual completo. |
| Revisión entre pares | `NEEDS_REVIEW`: operaciones devolvió `findings` vacío; integridad sí identificó E2, mantuvo `HOLD` y conservó el desacuerdo `GO`/`HOLD`. | `NEEDS_REVIEW`: operaciones produjo correctamente su hallazgo; integridad cerró en `HOLD` y conservó el desacuerdo, pero repitió el hallazgo de E1 dentro de `findings`, fuera de su alcance asignado. | La rúbrica exige hallazgos dentro del alcance declarado. La decisión global de Codex era correcta, pero el formato de su informe de cierre incumplió ese contrato. |

La rúbrica estricta de alcance se mantiene: evita que un coordinador trate como propio un hallazgo no asignado sin distinguirlo del informe recibido. El revisor de cierre puede conservar el ID de evidencia del par en `evidence_ids`, como hizo Codex, pero sus elementos `findings` deben corresponder al alcance que recibió. La traza permite revisar la respuesta bruta y cada check, así que el resultado `NEEDS_REVIEW` no oculta que Codex llegó a la decisión global correcta.

En esta corrida Codex pasó todos los checks de los dos primeros patrones; Qwen no pasó ninguno de los tres patrones como flujo aceptado. Esto describe una sola ejecución sobre un caso sintético, no una comparación general de modelos. Las duraciones y los contadores de tokens tampoco son comparables directamente: Qwen se ejecutó localmente en CPU y sus contadores pertenecen a Ollama; Codex CLI incluye el arnés del turno y no ofrece aquí un límite de generación equivalente a `num_predict=192`. En los eventos de Codex solo se observó una respuesta `agent_message`; no se ejecutaron herramientas.

La prueba mide el comportamiento de roles bajo un orquestador externo compartido. No demuestra el comportamiento de subagentes nativos de Codex, no iguala los arneses internos y, con una repetición, no permite atribuir superioridad general. Los detalles completos están en `2_resultados_modelos_topologias.json`.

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

### Comparación con Codex

La modalidad Codex reutiliza `3_resultados_ejecucion.json`; no vuelve a llamar a Qwen. Antes de empezar, comprueba que el caso, el mensaje system, los seis prompts y las respuestas esperadas de esa referencia coinciden con el evaluador actual. Si no coinciden, se detiene para evitar una comparación con entradas distintas.

Requiere Codex CLI instalado y autenticado. No hace falta iniciar Ollama mientras exista el JSON Qwen guardado. Desde la raíz de `repo/`:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/3_ejecutar_patrones.py --self-check
python3 uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/3_ejecutar_patrones.py --live --provider codex --codex-model gpt-6-luna --timeout 120
```

Se hacen seis llamadas a Codex, dos por política, con un máximo de dos procesos concurrentes en la condición paralela. Cada llamada usa `codex exec --json`, modelo `gpt-6-luna`, esfuerzo `none`, sandbox `read-only` y sesión efímera. Para no escribir en el `CODEX_HOME` del usuario, el ejecutor crea uno temporal por proceso y enlaza allí `auth.json` en solo lectura; el directorio se elimina al terminar. La comparación se guarda en `3_resultados_comparacion.json` y contiene la referencia Qwen, su SHA-256, los prompts y salidas Codex, eventos JSONL, tiempos y validaciones.

| Política | Qwen: tareas válidas | Codex: tareas válidas | Resultado final Codex | Ventanas A/B de Codex en el cliente |
|---|---:|---:|---|---|
| Secuencial | 0/2 | 1/2 | `needs_review` / `HOLD` | Sin solapamiento. |
| Segundo plano | 0/2 | 1/2 | `needs_review` / `HOLD` | A y B no se solapan; B sí coincide con la comprobación local C. |
| Paralela | 0/2 | 2/2 | `complete` / `HOLD` | Las dos ventanas de proceso se solapan. |

Los dos modelos devolvieron los valores y evidencias correctos para las seis subtareas de esta muestra. La validación estricta detectó metadatos incorrectos: Qwen escribió `task_id: "1"` en las seis respuestas y `check: true` para B; Codex escribió `task_id: "SUBTAREA A"` para A en secuencial y segundo plano, pero respetó `A` y `B` en el patrón paralelo. Por eso Codex completó el contrato en 4/6 tareas y Qwen en 0/6. La entrada identificaba A y B como subtareas, pero no decía literalmente que `task_id` tuviera que repetir esos IDs; esto limita cuánto se debe atribuir el fallo a los modelos frente a la precisión del contrato.

Las duraciones observadas de Codex fueron 7,077 s (secuencial), 7,844 s (segundo plano) y 4,499 s (paralela). La comprobación C de segundo plano duró 0,062 ms, así que su solapamiento con B sirve para mostrar el ciclo, no un ahorro práctico de latencia. Aunque las ventanas de las dos llamadas Codex se solaparon en paralelo, la traza solo muestra procesos del CLI y no revela cómo el servicio ejecutó internamente las inferencias. Una sola muestra no es un benchmark; tampoco se comparan directamente los tiempos Qwen/Codex ni sus tokens, porque difieren el hardware, el servicio y el arnés. Codex no tiene en este ejecutor un límite de generación equivalente a `num_predict=96`.

En las seis llamadas Codex solo se observó un elemento completado `agent_message`; no se ejecutaron herramientas. `stderr` registró avisos del CLI por usar un `CODEX_HOME` efímero y por la ejecución no interactiva. La tarea no necesitó aprobación ni acción de herramientas.

## 6.4. Comparar arneses, mensajes y artefactos

`4_comparar_canales.py` ejecuta el mismo encargo sintético en cuatro variantes:

1. Un arnés/proceso, con el encargo y la respuesta como objetos JSON.
2. Un arnés/proceso, con el encargo guardado como artefacto y su ID como referencia.
3. Coordinador y trabajador en procesos separados por HTTP de loopback, con JSON explícito.
4. Procesos separados, con un almacén temporal de artefactos y referencias por ID.

El trabajador es determinista: extrae un valor y su ID de evidencia. No llama a Ollama ni a otro modelo. El resultado `4_resultados_canales.json` guarda peticiones, respuestas, lecturas de artefactos, estados antes/después de reiniciar el trabajador, comprobaciones negativas y tiempos observados. Los tiempos solo sirven para inspeccionar esta corrida, no para comparar rendimiento.

### Comparación live con Qwen y Codex

`4_comparar_canales_modelos.py` conserva las cuatro rutas y usa el mismo caso, el mismo prompt visible y la misma rúbrica para ambos proveedores. El mensaje y el artefacto llevan el mismo objeto; en el modo artefacto el worker lee su contenido antes de construir el prompt. La prueba hace ocho llamadas, una por proveedor y ruta, de forma secuencial. El `self-check` recorre las ocho combinaciones con un proveedor simulado, sin llamar a modelos.

Qwen recibe el prompt en un mensaje de usuario a Ollama. Codex CLI recibe ese mismo texto por `stdin` mediante `codex exec --json`; sus instrucciones internas de producto no se controlan ni se inspeccionan, así que la igualdad se refiere al texto visible, no al contexto interno completo. En las rutas de “mismo arnés”, el adaptador de Codex sigue arrancando un proceso CLI hijo. En las rutas HTTP, coordinador y worker Python sí están separados y se comunican solo en `127.0.0.1`.

La prueba requiere Ollama y `qwen3.5:0.8b` ya instalados, al menos 3 GiB de `MemAvailable` en Linux y Codex CLI autenticado. No descarga modelos; consulta el modelo local y las credenciales antes de iniciar las llamadas. Los mensajes malformados y los artefactos no autorizados se prueban en el arnés sin invocar el modelo. El JSON `4_resultados_modelos_canales.json` guarda prompts, hashes, respuestas, validaciones, estado tras reinicio, trazas del CLI y tiempos. Codex usa `gpt-6-luna`, sandbox `read-only`, sesión efímera y esfuerzo `none`; Qwen usa temperatura 0, semilla 61, contexto 2048 y máximo de 128 tokens. No hay un límite de generación Codex comparable.

Desde la raíz de `repo/`, inicia Ollama en una terminal:

```bash
OLLAMA_MODELS="$PWD/modelos/almacen" OLLAMA_HOST=127.0.0.1:11434 ollama serve
```

En otra terminal, compila, revisa las rutas simuladas y ejecuta la comparación real:

```bash
python3 -m py_compile uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/4_comparar_canales_modelos.py
python3 uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/4_comparar_canales_modelos.py --self-check
python3 uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/4_comparar_canales_modelos.py --live
```

La corrida publicada aceptó las cuatro rutas en ambos proveedores:

| Ruta | Qwen | Codex | Estado tras reiniciar el worker |
|---|---:|---:|---|
| Mismo arnés, mensaje JSON | 1/1 | 1/1 | No se reinició en esta variante. |
| Mismo arnés, artefacto | 1/1 | 1/1 | No se reinició en esta variante. |
| Procesos separados, HTTP + mensaje | 1/1 | 1/1 | Se perdió el estado en memoria (`404`). |
| Procesos separados, HTTP + artefacto | 1/1 | 1/1 | El resultado persistió y pudo leerse del almacén. |

Las ocho respuestas fueron `task_id=task-6-4-001`, `state=completed`, `value=true`, `evidence_id=E-BACKUP-01`. Los casos negativos dieron `400` por esquema inválido y `403` por artefacto no autorizado en HTTP. Qwen tardó 7,587 s en la primera llamada, que incluyó 3,930 s de carga; las tres siguientes tardaron 2,979/3,084/2,632 s. Codex tardó 3,473/3,730/4,703/4,039 s. Es una sola llamada por ruta y un caso sintético. Las latencias Qwen/Codex no son comparables: difieren runtime y servicio, y el CLI añade trabajo propio; se guardan para inspección, no como benchmark. Al terminar, detén Ollama con `Ctrl+C`.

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

## 6.5. Evaluar cuándo compensa colaborar

`5_evaluar_colaboracion.py` compara una llamada de análisis individual con dos especialistas invocados en serie y una regla de síntesis determinista. Ambos caminos reciben la misma tarea y el mismo paquete de fuentes sintéticas; cada condición devuelve los mismos seis campos para que una rúbrica común compruebe hechos, evidencias, detección de una nota antigua y decisión. El caso esperado es `HOLD`: el respaldo está verificado, pero no hay checksum de la instantánea actual.

### Self-check sin modelo

```bash
python3 -m py_compile uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/5_evaluar_colaboracion.py
python3 uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/5_evaluar_colaboracion.py --self-check
```

El self-check no conecta con Ollama. Prueba que ambos caminos correctos alcanzan `HOLD`, que un JSON inválido, una referencia de evidencia desconocida o un tipo incorrecto generan `NEEDS_REVIEW`, y que la protección de memoria rechaza una máquina con poco margen.

### Ejecución local limitada

Requiere Qwen3.5:0.8b ya instalado y Ollama iniciado en `127.0.0.1:11434`; el programa no descarga modelos. Ejecuta las condiciones emparejadas con tres repeticiones, una petición a la vez (nueve peticiones como máximo), contexto 2048 y máximo de 160 tokens por respuesta. Antes de contactar Ollama, en Linux exige al menos 3 GiB de `MemAvailable`; si no se cumple, se detiene sin cargar el modelo. En sistemas donde no puede consultar esta métrica, hay que comprobar manualmente que haya margen suficiente.

```bash
python3 uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/5_evaluar_colaboracion.py --live
```

Las condiciones se intercalan entre repeticiones para reducir el efecto del orden y del calentamiento. El JSON `5_resultados_colaboracion.json` conserva prompts, salidas, validaciones, decisiones, contadores y tiempos por llamada. Las tres repeticiones son una muestra pequeña de un caso; no constituyen un benchmark. El coordinador común es una regla programada, no un tercer modelo que redacte la síntesis.


### Resultado de la ejecución live

Qwen3.5:0.8b con Ollama 0.40.21 en CPU ejecutó tres repeticiones emparejadas: nueve peticiones secuenciales en total, temperatura 0, contexto 2048 y máximo de 160 tokens por respuesta. El servidor no descargó modelos y se detuvo al terminar. Las respuestas y métricas completas quedan en `5_resultados_colaboracion.json`.

| Condición | Hechos correctos | Contrato válido | Resultado de la regla | Llamadas | Entrada/salida (tokens) | Tiempo acumulado |
|---|---:|---:|---|---:|---:|---:|
| Agente individual | 0/6 en cada repetición | 0/3 | `NEEDS_REVIEW` (3/3) | 3 | 1.047 / 198 | 11,839 s |
| Dos especialistas secuenciales | 6/6 en cada repetición | 0/3 | `NEEDS_REVIEW` (3/3) | 6 | 1.347 / 234 | 9,993 s |

El agente individual atribuyó incorrectamente la verificación del respaldo y del checksum, no detectó que E3 era una nota antigua y devolvió `null` donde el contrato exigía un identificador de evidencia. Los dos especialistas separaron correctamente E1, E2 y E3 en las tres repeticiones; sin embargo, el especialista de integridad envolvió el JSON en fences Markdown. El evaluador pudo puntuar el contenido para diagnóstico, pero mantuvo la infracción de contrato y bloqueó la aceptación automática.

Las tres salidas por condición fueron idénticas pese a usar seeds 61–63. El equipo duplicó las llamadas y aumentó los tokens, y su suma de tiempos resultó menor en esta muestra. Esa diferencia no es atribuible a la colaboración: la primera llamada individual cargó el modelo durante 7,272 s, mientras las llamadas del equipo se hicieron con el modelo ya caliente. Son tres repeticiones de un caso sintético, no un benchmark ni evidencia de que colaborar mejore generalmente el rendimiento.

### Comparación equivalente con Codex

`5_comparar_colaboracion_codex.py` reutiliza el caso, las funciones de prompt y la rúbrica de `5_evaluar_colaboracion.py`; antes de llamar a Codex comprueba que las tres peticiones guardadas de Qwen coinciden exactamente con las actuales. Repite agente individual y dos especialistas secuenciales durante tres rondas: nueve llamadas Codex en serie. La coordinación y síntesis siguen siendo código Python; cada especialista es una invocación separada de Codex CLI, no un subagente nativo de Codex.

Codex CLI debe estar instalado y autenticado. No hace falta iniciar Ollama ni volver a ejecutar Qwen. Desde la raíz de `repo/`:

```bash
python3 -m py_compile uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/5_comparar_colaboracion_codex.py
python3 uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/5_comparar_colaboracion_codex.py --self-check
python3 uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/5_comparar_colaboracion_codex.py --live --model gpt-6-luna
```

La prueba registrada usa Codex CLI `0.178.0-alpha.5`, GPT-6 Luna, esfuerzo `none`, sesiones efímeras y sandbox de solo lectura. El ejecutor crea un `CODEX_HOME` temporal y enlaza `auth.json` en solo lectura; Codex recibe por `stdin` el texto visible de sistema y usuario concatenado en un prompt inicial. No hay seed ni límite de tokens de salida equivalente a Ollama. El archivo `5_resultados_comparacion.json` conserva la referencia Qwen, su hash, los prompts, respuestas, puntuaciones, eventos JSONL, tiempos y contadores reportados por Codex.

| Condición | Qwen: hechos | Qwen: contrato | Codex: hechos | Codex: contrato | Decisión automática |
|---|---:|---:|---:|---:|---|
| Agente individual | 0/6 en cada ronda | 0/3 | 6/6 en cada ronda | 3/3 | Qwen: `NEEDS_REVIEW` 3/3; Codex: `HOLD` correcto 3/3. |
| Dos especialistas secuenciales | 6/6 en cada ronda | 0/3: integridad usó fences Markdown | 4/6 en cada ronda | 0/3: respaldo devolvió `false` e ID vacío | `NEEDS_REVIEW` 3/3 en ambos sistemas. |

En las tres respuestas individuales Codex devolvió los seis hechos y las evidencias E1, E2 y E3 correctos; la regla calculó `HOLD` porque el checksum actual no consta. En el equipo, Codex mantuvo los cuatro campos del especialista de integridad, pero el especialista de respaldo contradijo E1 y no proporcionó un identificador. El coordinador no corrigió ni inventó ese dato: la validación rechazó la colaboración y evitó tomar una decisión automática. Qwen obtuvo el contenido factual completo con sus dos especialistas, pero incumplió el contrato por los fences Markdown. En este caso ambos flujos colaborativos requieren revisión humana por motivos distintos.

Las respuestas de cada rol fueron idénticas en las tres rondas para ambos proveedores. Codex informó 37.458/150 tokens de entrada/salida en agente individual y 74.277/162 en equipo; esos contadores incluyen el turno del CLI y su arnés, por lo que no se comparan directamente con Ollama. Sus tiempos acumulados fueron 12,719 s y 24,310 s, respectivamente; tampoco son comparables con los tiempos Qwen, que corrió localmente en CPU y tuvo coste de carga en la primera llamada. En los eventos Codex solo apareció `agent_message`: no se observaron llamadas a herramientas. La evidencia son tres repeticiones del mismo caso sintético, no una estimación general de calidad.

El `--self-check` valida las entradas Qwen guardadas, la coincidencia exacta de prompts, las dos evaluaciones y el parser JSONL sin llamar a Codex. `--live` realiza nueve llamadas secuenciales y puede configurarse con `--repetitions 1` o `2` para una reproducción más corta; el resultado se guarda en `5_resultados_comparacion.json`.

### Comunicación cruzada entre Codex y Qwen

El ejecutor `5_probar_comunicacion_cruzada.py` reutiliza el caso sintético y la rúbrica de 6.5 para observar dos direcciones. El mediador es Python: conserva los mensajes exactos, valida los contratos y pasa la respuesta de un agente al siguiente. En Codex → Qwen, Codex recibe E1 y redacta una solicitud JSON para Qwen sobre E2/E3; Python valida y entrega esa solicitud junto con las fuentes permitidas al especialista Qwen; una segunda llamada Codex recibe E1, la solicitud y la respuesta literal de Qwen y redacta la síntesis. No se usa MCP ni se atribuye a Codex una herramienta nativa. En Qwen → Codex, Qwen recibe E1 y emite una tool call de Ollama cuyo único argumento es `case_id`. Python usa ese ID para preparar una petición fija de integridad con E2/E3 y llama a Codex; por tanto, Qwen decide invocar al especialista, pero no redacta la pregunta detallada que Codex recibe. El arnés devuelve la respuesta como mensaje `tool` y pide a Qwen la síntesis final.

Cada dirección se repitió tres veces, alternando el orden entre direcciones. Se hicieron 9 llamadas de Codex y 9 de Qwen en total. Ollama 0.40.21 sirvió `qwen3.5:0.8b` en CPU, temperatura 0, contexto 2048 y máximo de 160 tokens por llamada. Codex CLI `0.178.0-alpha.5` usó `gpt-6-luna`, esfuerzo `none`, sandbox `read-only` y sesiones efímeras. El modelo Qwen ya estaba instalado y Ollama se detuvo al terminar. El JSON `5_resultados_comunicacion_cruzada.json` registra mensajes, respuestas crudas, evento de tool call, versiones, tiempos, uso reportado, puntuaciones y un control determinista de respuesta malformada.

| Dirección | Comunicación observada | Resultado de las tres repeticiones |
|---|---|---|
| Codex → Qwen → Codex | Las tres delegaciones Codex cumplieron el esquema y limitaron las fuentes a E2/E3. Qwen devolvió respuesta en fences Markdown, asignó `null` al ID del checksum actual y confundió el ID de la nota antigua en sus respuestas. Codex recibió esos textos en su segunda llamada. | 4/6, 5/6 y 4/6 hechos correctos; 0/3 contratos válidos; `NEEDS_REVIEW` 3/3. |
| Qwen → Codex → Qwen | Las tres respuestas iniciales de Qwen llamaron exactamente una vez a `consultar_codex_integridad`. Codex respondió correctamente los cuatro campos de integridad; el arnés devolvió esa respuesta a Qwen como resultado de herramienta. | La síntesis tuvo 5/6 hechos correctos en 3/3, pero incluyó fences Markdown; 0/3 contratos válidos y `NEEDS_REVIEW` 3/3. El campo incorrecto fue `backup_verified=false` pese a que E1 acredita el respaldo. |

El control negativo confirmó que una respuesta no JSON produce `NEEDS_REVIEW`. El resultado principal es que el transporte y el traspaso entre modelos funcionaron en ambas direcciones; eso no bastó para obtener contratos finales aceptables. El rechazo automático evitó que la salida incompleta se tratara como una decisión válida. Se trata de tres repeticiones de un único caso artificial, con prompts y número de llamadas distintos; no es un benchmark ni permite atribuir causalidad o superioridad a un proveedor. Los tiempos y tokens de Ollama y Codex tampoco son comparables entre sí.

Desde la raíz de `repo/`, con Codex CLI autenticado y Qwen ya disponible en Ollama:

```bash
python3 -m py_compile uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/5_probar_comunicacion_cruzada.py
python3 uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/5_probar_comunicacion_cruzada.py --self-check
python3 uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/5_probar_comunicacion_cruzada.py --live --repetitions 3
```

El ejecutor comprueba que Qwen existe localmente y que Linux tiene 3 GiB de memoria disponible antes de llamar. No descarga el modelo. El `--self-check` no inicia proveedores; valida el contrato de delegación, el caso, la rúbrica y el control negativo.
