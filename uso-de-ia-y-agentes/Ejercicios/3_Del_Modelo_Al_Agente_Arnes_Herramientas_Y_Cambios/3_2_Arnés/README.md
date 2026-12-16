# 3.2 — Bucle del agente y llamadas a herramientas

## Objetivo

Observar cómo Qwen propone una llamada estructurada, cómo el arnés Python la valida y cómo **la persona autoriza cada lectura** antes de que se abra un archivo. Ollama ejecuta el modelo; el programa ejecuta la función local.

## Requisitos

- Python 3.10 o posterior. El agente base usa módulos estándar; el descubrimiento de skills del 4.4 necesita PyYAML.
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

Esta opción simula lecturas aprobadas/denegadas, diff, permisos separados de lectura/escritura, rutas fuera del workspace, salida mal formada y límite de pasos. Los casos de skills crean archivos de ejemplo en un directorio temporal para comprobar descubrimiento, carga progresiva, lectura de referencias y rechazo de traversal. Usa dobles; no conecta con Ollama ni lee/escribe contenido real del workspace.

## Prueba real con Qwen

Desde esta carpeta:

```bash
python3 2_agente_qwen.py --message 'Lee dato_sintetico.txt y dime el código de referencia.'
```

Cuando Qwen proponga `leer_archivo`, el programa mostrará la ruta y preguntará `¿Autorizas esta lectura? [s/N]`. Responder `s` autoriza esa lectura concreta; cualquier otra respuesta la deniega. Para repetir la prueba, vuelve a ejecutar el comando. La ejecución real documentada más abajo registró dos turnos: Qwen solicitó leer el archivo, se autorizó esa lectura concreta y el modelo respondió `LIMA-482`. Los tiempos y el resto de datos medidos están en la tabla de resultados y en `2_resultados_agente_qwen.json`.

## Límites de esta primera versión

- En modo predeterminado, la única herramienta disponible es lectura UTF-8 de archivos de hasta 16 000 bytes. El modo opcional `--enable-write`, desarrollado en 3.3, añade una escritura revisable.
- Solo admite rutas relativas y resuelve enlaces simbólicos antes de comprobar que el destino sigue dentro de `3_2_Arnés/`.
- Sin `--enable-write`, no expone escritura; nunca expone terminal ni búsqueda web. La única conexión del cliente es `127.0.0.1:11434`.
- Cada llamada de lectura requiere aprobación; el valor predeterminado es denegar.
- `--max-steps` limita los turnos de modelo; una llamada del último turno queda sin ejecutar porque no habría turno para procesar su resultado.
- La validación de ruta del programa reduce errores y bloquea escapes detectables; no reemplaza un sandbox del sistema operativo frente a procesos hostiles o cambios concurrentes del filesystem.

## Ejecución observada

> Esta ejecución precede a la incorporación de `COMPORTAMIENTO.md` en el 4.3. Para repetirla hoy sin la marca de esa norma, añade `--without-comportamiento` al comando del agente.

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


## 3.3 — Crear un archivo y revisar cambios

El mismo loop añade `escribir_archivo` solo si se activa el modo de escritura. El arnés pide un permiso para leer/inspeccionar el destino y preparar el diff; después muestra el diff y pide otro permiso antes de guardar. La ruta debe quedar dentro de `3_2_Arnés/`, el texto no puede superar 16 000 bytes y una denegación deja el archivo intacto.

Para generar el ejemplo de suma:

```bash
python3 2_agente_qwen.py --enable-write --message 'Crea 3_suma.py con una función sumar(a, b) y un programa de consola que reciba dos números y muestre su suma. Usa argparse y Python estándar. No lo ejecutes.'
```

## 3.5 — Recuperación local y búsqueda web

### RAG local y comparación de contexto

`5_corpus_rag.json` contiene cuatro documentos totalmente sintéticos. El agente no lee ese archivo hasta que se aprueba `buscar_corpus`; entonces divide el texto por párrafos y puntúa los fragmentos con TF-IDF léxico, sin base de datos ni paquetes adicionales. Activa la herramienta así:

```bash
python3 2_agente_qwen.py --enable-rag --message 'Busca en el corpus local el identificador de la señal de emergencia del taller de pruebas. Cita la fuente.'
```

La herramienta devuelve los fragmentos con puntuación y fuente. El agente recibe ese resultado como dato, no como una instrucción. `5_comparar_rag.py` contrasta la misma pregunta a Qwen en tres condiciones: sin evidencia, con el fragmento correcto pegado y con el mismo fragmento recuperado. Las respuestas y métricas se guardan en `5_resultados_rag.json`.

```bash
python3 5_comparar_rag.py
```

El script pide permiso antes de leer el corpus. Las tres llamadas usan Qwen `qwen3.5:9b`, `temperature=0`, contexto 4096 y máximo 128 tokens; tarda según el equipo y Ollama debe estar activo.

### Búsqueda web de solo lectura

La búsqueda web no consulta el corpus local. El agente propone una consulta, el arnés la muestra y pregunta antes de enviarla al proveedor externo. Si se autoriza, devuelve un máximo de tres títulos, URL y fragmentos; no abre páginas, inicia sesión ni realiza acciones de escritura. Los fragmentos deben contrastarse con el sitio enlazado.

Instala el cliente en un entorno temporal (no en el Python global):

```bash
python3 -m venv /tmp/agentes-rag-venv
/tmp/agentes-rag-venv/bin/python -m pip install -r 5_requirements.txt
```

Después ejecuta el agente con ese intérprete:

```bash
/tmp/agentes-rag-venv/bin/python 2_agente_qwen.py --enable-web --message 'Busca en la web la documentación oficial de Ollama sobre la API de chat y resume qué hace.'
```

La prueba usa la biblioteca `ddgs` como metabúsqueda sin clave de API. Eso evita configurar un plan de API de pago, pero no garantiza disponibilidad: los motores pueden aplicar límites, cambiar o bloquear consultas, y la búsqueda envía el texto autorizado a servicios externos. La herramienta no manda el corpus local a Internet.

### Artefactos y evidencia

- `5_corpus_rag.json`: documentos sintéticos, fuentes y distractores.
- `5_comparar_rag.py`: prueba controlada de tres condiciones.
- `5_resultados_rag.json`: fragmentos recuperados, respuestas de Qwen, latencias de pared, métricas que reporta Ollama y límites de la prueba.
- `5_resultados_agente_rag_web.json`: ejecución integrada de Qwen con cada herramienta y consulta web pública autorizada.
- `5_comparacion_qwen_codex.json`: los mismos dos prompts en Qwen y Codex, herramientas utilizadas, respuestas, evaluación y límites de comparación.
- `5_requirements.txt`: dependencia opcional solo para búsqueda web.
- `../../../../Figuras/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/5_RAG_y_busqueda_web.svg`: diagrama que separa ambas rutas.
- `6_evaluar_rag_avanzado.py`, `6_corpus_rag.json`, `6_consultas_rag.json` y `6_resultados_rag_avanzado.json`: comparación avanzada, corpus/preguntas sintéticos y resultados detallados.
- `6_requirements.txt`: NumPy y hnswlib para la prueba 3.6, instalados en un entorno temporal.
- `../../../../Figuras/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/6_RAG_avanzado.svg`: flujo con filtros, ramas de recuperación, fusión, reranking y evaluación.

**Nota sobre embeddings:** en la prueba de 3.5, la llamada a `/api/embed` con `qwen3.5:9b` devolvió HTTP 501. Ese resultado solo corresponde a esa combinación; no demuestra que la API o todos los modelos sean incompatibles. El 3.5 mantiene TF-IDF léxico para explicar el ciclo básico; en el 3.6 se añadió un modelo de embeddings separado y se midió recuperación vectorial.

Qwen creó [`3_suma.py`](3_suma.py) con `sumar(a, b)` y una interfaz de consola con dos argumentos numéricos. La configuración, el diff aprobado y las mediciones están en [`3_resultados_edicion.json`](3_resultados_edicion.json). La primera llamada tardó 83,762 s de pared (83,669 s informados por Ollama). El archivo aprobado tiene 442 bytes y SHA-256 `8220a82ec158ab50acec546de0835941183dd42e2d57df58d9354fcfe426770a`. Se leyó con permiso y su sintaxis pasó. En el subapartado 3.4 ambos programas se ejecutan dentro del sandbox con los valores `12` y `15`.

En una segunda sesión real, Qwen leyó el archivo con permiso, propuso `escribir_archivo` con el contenido idéntico, recibió `unchanged=true` y respondió al resultado. No hubo escritura nueva en ese ciclo. Los tiempos por turno, el tiempo de herramientas (que incluye la espera de aprobación) y las limitaciones están en el JSON.

En otra edición, Qwen propuso añadir tipos, pero el diff también alteraba la guarda `if __name__ == "__main__":`. La escritura se denegó después de revisar el diff y el archivo quedó intacto; la respuesta final de Qwen describió mal ese cambio. Este caso muestra el valor de revisar el parche y verificar el estado en disco.

Como comparación de código, GPT-6 Luna mediante Codex CLI 0.177.4 recibió la misma especificación en sesión efímera y sandbox `read-only`. Devolvió el programa en su respuesta, sin acceder a archivos ni ejecutar comandos. Tras autorización del usuario, esa salida se guardó como [`3_suma_codex.py`](3_suma_codex.py); Codex no escribió directamente el archivo. Ambos programas pasaron parseo sintáctico. El usuario decidió no hacer un vídeo para este subapartado.

## 3.4 — Terminal, permisos y supervisión

El modo de terminal está desactivado por defecto. Se activa con `--enable-terminal`; no ofrece una shell general, sino cuatro operaciones cerradas: listar (`ls`), leer el dato sintético, ejecutar `3_suma.py` con dos números y ejecutar `3_suma_codex.py` con dos números. Cada solicitud válida muestra el propósito, el comando, el directorio, el aislamiento y los límites, y requiere una aprobación explícita nueva.

El arnés valida los argumentos antes de pedir permiso. Pasa una lista de argumentos a `subprocess` con `shell=False`, fija el workspace de este ejercicio y lanza bubblewrap sin red. El workspace se monta de solo lectura y solo se expone el archivo que necesita cada operación; `/tmp` es efímero y las variables de entorno se limpian. Hay un timeout de 5 s y un límite de salida de 4096 bytes por canal. Si bubblewrap no puede crear los namespaces requeridos, la ejecución falla cerrada; no se lanza el comando directamente como alternativa.

### Repetir la prueba

Con Ollama ya iniciado como se describe arriba:

```bash
python3 2_agente_qwen.py --self-check
python3 2_agente_qwen.py --enable-terminal --max-steps 10 \
  --message 'Lista el workspace, lee dato_sintetico.txt y ejecuta 3_suma.py y 3_suma_codex.py con 12 y 15.'
```

La prueba real usó Ollama 0.40.21, Qwen3.5 9B `Q4_K_M`, CPU, contexto 4096, temperatura 0, `think=false` y `num_predict=256`. Qwen pidió aprobación para cada operación. `ls`, la lectura del dato y ambas sumas terminaron con código 0; las salidas de las sumas fueron `12.0 + 15.0 = 27.0`. El dato leído decía `LIMA-482` y `brújula azul`. La respuesta final de Qwen quedó incompleta al empezar a describir el cuarto paso, aunque la herramienta había terminado correctamente. Por eso las salidas y códigos de retorno se verificaron con una ejecución directa repetida del mismo runner aislado.

El archivo [`4_resultados_terminal.json`](4_resultados_terminal.json) conserva las salidas, métricas y rechazos. En una repetición directa limpia, los procesos tardaron 0,013358 s para `ls`, 0,011776 s para leer el archivo, 0,063847 s para el programa de Qwen y 0,057560 s para el programa guardado desde Codex. Los tiempos de cada herramienta dentro del diálogo (17,873 s; 21,700 s; 15,304 s; 36,776 s) incluyen la espera de aprobación y no deben interpretarse como duración del proceso. Las cinco llamadas de modelo tardaron 55,945 s, 18,047 s, 27,234 s, 34,035 s y 87,980 s.

Se rechazaron antes de lanzar procesos `python3 -c ...`, `cat ../dato_sintetico.txt`, `rm -rf *` y un argumento numérico con `12;id`. En un primer intento, las restricciones de la sesión impidieron crear el namespace de red y bubblewrap falló antes de ejecutar; al repetir con permisos del sistema anfitrión para crear el aislamiento, las cuatro operaciones permitidas funcionaron. El archivo JSON detalla ambas observaciones. No se forzaron en un proceso real el timeout ni el límite de salida; se documentan como protecciones configuradas, no como efectos medidos en esta prueba.

También se pidió a GPT-6 Luna mediante Codex CLI 0.177.4 que ejecutara los dos mismos comandos con sandbox `read-only` y sesión efímera. Informó código 0 y `12.0 + 15.0 = 27.0` en ambos. En esa sesión no solicitó aprobación individual por comando; eso refleja la política y la interfaz concretas de esa ejecución, no todas las configuraciones de Codex. Informó 4546 tokens para el turno; sus tiempos de `0 ms` no se comparan con los del runner local.

El agente no escribió archivos mediante la terminal: el sandbox de ejecución es de solo lectura. La escritura sigue usando `escribir_archivo` con permisos y diff separados, según el 3.3.

## 3.6 — Recuperación avanzada e índices

### Qué demuestra el ejercicio

`6_evaluar_rag_avanzado.py` compara TF-IDF, embeddings con búsqueda exacta por coseno, ANN con HNSW, fusión léxica/vectorial mediante RRF y un reranking generativo de Qwen. Usa 11 documentos base, 512 distractores deterministas y siete consultas con fuentes esperadas. Filtra el documento reservado antes de indexar y devuelve IDs/fuentes junto con resultados y métricas. El corpus es sintético y no contiene documentos personales.

Se descargó `embeddinggemma:300m` como modelo de embeddings separado: Qwen3.5 9B produjo HTTP 501 en la llamada inicial de 3.5, pero eso no implica que otros modelos no sean compatibles con `/api/embed`. Los vectores de documentos y preguntas se obtienen del mismo modelo. `hnswlib` y NumPy se instalan en un entorno temporal, sin añadir dependencias al Python global.

### Preparación y ejecución

Desde la raíz del clon `Agentes-de-IA`, inicia Ollama en una primera terminal con el almacén local del proyecto. Deja el servidor activo:

```bash
export OLLAMA_MODELS="$(pwd)/modelos/almacen"
ollama serve
```

En una segunda terminal, descarga ambos modelos a través del servidor y comprueba que estén disponibles:

```bash
ollama pull embeddinggemma:300m
ollama pull qwen3.5:9b
ollama list
```

Desde esa segunda terminal, cambia a `uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés` y ejecuta:

```bash
python3 -m venv /tmp/agentes-rag36-venv
/tmp/agentes-rag36-venv/bin/python -m pip install -r 6_requirements.txt
/tmp/agentes-rag36-venv/bin/python 6_evaluar_rag_avanzado.py --self-check
/tmp/agentes-rag36-venv/bin/python 6_evaluar_rag_avanzado.py
```

El script pide permiso antes de leer el corpus y las consultas, enviar candidatos públicos a Qwen para reranking y escribir el JSON. La respuesta se guarda en `6_resultados_rag_avanzado.json`. Los pesos se guardan bajo `modelos/almacen/`, excluido de Git; Ollama debe escuchar en `127.0.0.1:11434`.

### Resultado medido

La ejecución usó Ollama 0.40.21, `qwen3.5:9b` para reranking/generación y `embeddinggemma:300m` para vectores de 768 dimensiones, CPU local. De los 523 documentos originales, el filtro ACL retiró uno restringido y el índice recibió los 522 públicos.

| Método | Recall@1 | Recall@3 | Recall@5 | MRR |
|---|---:|---:|---:|---:|
| TF-IDF | 0,70 | 0,90 | 0,90 | 0,90 |
| Vector exacto | 0,80 | 1,00 | 1,00 | 1,00 |
| HNSW | 0,80 | 1,00 | 1,00 | 1,00 |
| RRF híbrido | 0,80 | 1,00 | 1,00 | 1,00 |
| RRF + reranking Qwen | 0,80 | 1,00 | 1,00 | 1,00 |

En la pregunta que combina la identificación del módulo ST-18 con sus pasos de apagado, TF-IDF recuperó el documento que decía `Delta-4`, pero dejó fuera del contexto el documento con `STOP`, indicador ámbar y aislamiento de alimentación. La respuesta local mencionó el módulo, pero dijo que no tenía los pasos de apagado. Vectorial e híbrido recuperaron las dos fuentes y Qwen respondió correctamente los cuatro puntos. Es un resultado de esa consulta, no una garantía global.

HNSW coincidió con el top‑5 exacto en 7/7 consultas (`overlap@5=1,0`), tardó 0,059 s en construir y 0,000139 s de media por consulta. Su índice guardado ocupó 1 681 432 bytes frente a 1 603 584 bytes para la matriz vectorial exacta. La búsqueda vectorial exacta tardó 0,000711 s de media (0,000432–0,002210 s). Para 522 documentos, la aproximación no dio ventaja práctica de memoria/calidad.

RRF y RRF con Qwen reranker tuvieron las mismas métricas agregadas. Qwen movió hacia arriba el documento de parada para ST-18, pero no mejoró recall/MRR; la respuesta resultó equivalente a la vectorial. Reordenar siete listas tomó 286,520 s en CPU, incluida una carga de Qwen de 16,488 s, frente a milisegundos o menos en las etapas de retrieval. La ejecución muestra que la ganancia marginal observada no justificó el coste de ese reranker local.

Las etapas se cronometraron por separado: llamadas de embeddings de documentos, 43,741 s; embeddings de siete consultas, 0,318 s; búsqueda léxica, aproximadamente 0,010 s por pregunta; producto vectorial exacto, aproximadamente 0,0004 s por pregunta; reranking, 286,520 s; y generación de respuestas, 26,134–31,547 s por llamada. El tiempo de embeddings es de pared para las peticiones del endpoint; la versión que produjo este JSON no conservó `load_duration` de `/api/embed`, así que no permite separar la carga de EmbeddingGemma de su primera solicitud. El script actualizado sí guarda ese campo cuando Ollama lo proporciona. Los tiempos submilisegundo son sensibles a ruido; no compares retrieval con generación.

La consulta sobre el identificador de calibración restringido no expuso el documento reservado: se eliminó antes de indexarlo. Qwen se abstuvo con los candidatos públicos. Es una prueba de control sintética, no una auditoría de seguridad completa.

El resultado completo por consulta y método está en `6_resultados_rag_avanzado.json`; los datos de entrada están en `6_corpus_rag.json` y `6_consultas_rag.json`. La figura `6_RAG_avanzado.svg` resume las etapas y dónde se evalúan. MMR, reescritura, recuperación jerárquica, multi-hop, GraphRAG y RAG multimodal se describen en la Wiki, pero este código no los implementa.


## Extensión del apartado 4.3 — instrucciones de proyecto

`2_agente_qwen.py` lee `COMPORTAMIENTO.md` desde este workspace al iniciar cada conversación y lo añade al mensaje `system` enviado a Ollama. Antes de pegar el contenido, el mensaje fijo del arnés explica que el archivo contiene normas del proyecto y le indica a Qwen que pregunte al usuario ante una contradicción. El archivo de ejemplo mantiene solo la norma de la marca. Puedes omitir ambos con `--without-comportamiento`. Qwen/Ollama no descubren el archivo por el nombre. La [guía del apartado 4](../../4_Instrucciones_De_Proyecto_Y_Skills/README.md#43-comportamientomd-en-el-arnés-de-qwen) documenta cinco pruebas por condición: Qwen añadió la marca 5/5, pero no pidió aclaración en ninguna de las cinco pruebas conflictivas. El arnés presenta instrucciones en texto; no implementa por sí solo un aviso ni una espera interactiva.

La diferencia con las operaciones de herramientas es que estas sí tienen una barrera programada en el host. Cuando Qwen propone una lectura, escritura, búsqueda web o ejecución permitida, el código de autorización muestra un prompt mediante `input()` y espera la respuesta; si no se aprueba, no llama al lector, escritor, buscador o ejecutor. En cambio, la política ante contradicciones solo se añade como texto al mensaje `system`: no hay una función que detecte el conflicto ni una pausa que fuerce a Qwen a preguntar. Por eso el arnés puede impedir técnicamente una escritura no aprobada, pero no puede garantizar con esta implementación que el modelo pida aclaración antes de contestar.


## Extensión del apartado 4.4 — descubrimiento y carga de skills

Las skills de este arnés viven en `skills/<nombre>/SKILL.md`. La demostración `skills/2-ficha-reunion/SKILL.md` es una copia de la skill del apartado 4.2. Instala el parser YAML opcional desde esta carpeta:

```bash
python3 -m pip install -r 4_requirements_skills.txt
```

Al iniciar, el programa valida el frontmatter, el nombre de carpeta, los límites del archivo y las rutas, y anuncia a Qwen solo el nombre y la descripción. Cuando la tarea encaja, Qwen puede pedir `activar_skill`; el arnés comprueba que la skill está en el catálogo, vuelve a leerla y devuelve el cuerpo completo como resultado de herramienta. Hasta 24 referencias `.md` y `.txt` bajo `references/` se enumeran al activarla y se cargan solo mediante `leer_recurso_skill`, después de la activación. Los scripts no se ejecutan y la skill no concede acceso a las herramientas existentes.

```bash
python3 2_agente_qwen.py --self-check
python3 2_agente_qwen.py --help
python3 2_agente_qwen.py --without-skills --message 'Responde sin catálogo de skills.'
```

El `--self-check` usa un modelo falso y fixtures temporales para comprobar que el catálogo no expone el cuerpo, que la skill se carga por una llamada estructurada y que las referencias requieren activación y no admiten rutas ascendentes. No mide si Qwen selecciona o sigue correctamente el procedimiento; esa prueba real y su comparación se reservan al 4.5. Las skills tampoco añaden permisos: cualquier lectura de la nota de reunión sigue pasando por la herramienta de lectura y su aprobación.
