# Apartado 2 — Prompts, tokens y ventana de contexto

Recursos prácticos de los subapartados 2.1–2.7. El ejercicio de **2.1** compara dos formulaciones de una misma tarea ficticia en dos entornos: Qwen3.5 9B mediante la API local de Ollama y GPT-6 Luna mediante Codex CLI. Cada texto de prompt se reutiliza literalmente en ambos.

## 2.1 — Comparación de prompts

### Requisitos

- Python 3.10 o posterior (solo biblioteca estándar).
- Ollama activo y `qwen3.5:9b` disponible. Si los pesos están en el almacén del repositorio, inicia Ollama con:

  ```bash
  OLLAMA_MODELS="$PWD/modelos/almacen" ollama serve
  ```

  Ejecuta ese comando desde `repo/` si has clonado el repositorio de recursos. En otra instalación, inicia Ollama como indique su configuración.
- Codex CLI instalado, autenticado y con acceso al modelo `gpt-6-luna`.
- Conectividad al servicio de Codex. El script no solicita ni guarda una API key propia.

### Ejecución

Desde la carpeta raíz `repo/`:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/1_comparar_prompts.py
```

La prueba calienta Qwen fuera de la tabla y realiza cuatro ejecuciones: prompt inicial y mejorado en Ollama; después, ambos prompts en Codex. Guarda los textos, respuestas y metadatos en `1_resultados_comparacion.json`. Para elegir otro destino:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/1_comparar_prompts.py --output /tmp/resultados.json
```

El script no descarga modelos, no envía datos reales y no modifica archivos del proyecto. Ollama recibe en cada llamada un solo mensaje `user`, sin historial ni mensaje `system`. Codex recibe el texto completo por `stdin` como prompt de esa ejecución; trabaja desde una carpeta temporal con sandbox de solo lectura y sesión efímera. Se fija `reasoning_effort=none`.

### Rúbrica manual común

Puntúa cada respuesta con 0, 1 o 2 en factualidad, cobertura del acuerdo y sus datos, tratamiento de incertidumbre y trazabilidad a los IDs `[N1]`–`[N6]`. La puntuación no la produce el propio modelo. Conserva los cuatro textos para poder revisar y repetir el juicio.

### Límite de interpretación

El contraste entre prompt inicial y mejorado dentro de cada entorno muestra qué cambia en esta tarea concreta. La comparación entre Qwen directo y Codex no aísla solo el modelo: Codex añade un arnés e instrucciones propias y Ollama serializa los mensajes con la plantilla de Qwen. Las latencias tampoco son comparables entre ambos caminos.

## 2.2 — Tokens y tokenización

### Requisitos

- Python 3.10 o posterior.
- `tokenizers==0.23.3` (incluido en `2_requirements.txt`).
- Ollama activo y `qwen3.5:9b` disponible.
- Para contar la entrada directa de GPT-6 Luna: una variable `OPENAI_API_KEY` válida. El endpoint de conteo no genera respuesta y OpenAI indica que es gratuito y no consume cuota de inferencia.
- Codex CLI es opcional; solo se ejecuta si se añade `--with-codex`.
- Acceso a Hugging Face la primera vez para descargar `tokenizer.json` (unos 13 MB); el script verifica su SHA-256 y lo guarda en la caché del usuario.

### Preparación y ejecución

Desde la carpeta raíz `repo/`, crea un entorno e instala la dependencia:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/2_requirements.txt
```

Con Ollama disponible, ejecuta:

```bash
python uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/2_visualizar_tokens.py
```

El script calienta Ollama antes de medir, pero excluye ese calentamiento de los cinco ejemplos. Guarda el texto, las piezas e IDs de Qwen, métricas de la API de Ollama y, si se activan, los conteos de la API directa de OpenAI y el uso de Codex en `2_resultados_tokenizacion.json`. Para comparar las entradas directas de ambas APIs o añadir la referencia auxiliar de Codex:

```bash
python uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/2_visualizar_tokens.py --with-openai-count
python uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/2_visualizar_tokens.py --with-codex
python uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/2_visualizar_tokens.py --output /tmp/tokens.json
```

`--with-openai-count` envía los cinco textos al endpoint `POST /v1/responses/input_tokens` de forma directa, sin instrucciones, herramientas, historial ni generación de respuestas. Requiere `OPENAI_API_KEY`; el script nunca guarda ni imprime su valor. Para que `OPENAI_API_KEY` llegue al proceso, expórtala en la terminal que ejecutará Python. La documentación de OpenAI indica que el conteo es gratuito y no consume cuota normal de inferencia.

`--with-codex` es una medición auxiliar distinta: ejecuta cinco turnos y usa la cuota o facturación aplicable, además de incluir el arnés de Codex. No hace falta para comparar los conteos de las dos APIs. Los ejemplos son sintéticos. Las peticiones locales de Ollama usan temperatura 0, semilla 42, `num_ctx=4096` y una salida de un token; no se evalúa calidad de respuestas.

### Qué mide cada número

- **Tokenizer Qwen:** piezas del texto literal aislado, sin añadir tokens especiales (`add_special_tokens=False`). El tokenizer JSON oficial queda fijado por SHA-256.
- **Ollama `prompt_eval_count`:** tokens de la petición completa procesada por el modelo; incluye el formato de chat y los marcadores que intervengan en esa petición. No es el conteo del texto literal aislado.
- **API GPT-6 Luna `input_tokens`:** conteo directo de la entrada de la Responses API, incluido su formato de mensaje. El cuerpo contiene solo el texto de muestra, sin instrucciones, herramientas ni historial. Se usa el endpoint gratuito de conteo; no se llama a generación.
- **Codex `input_tokens`:** dato opcional de contexto, no parte de la comparación principal. Cuenta el turno completo de Codex, con su arnés e instrucciones; `cached_input_tokens` detalla la parte en caché según la métrica del turno.

El script registra tiempos de pared y métricas de Ollama para inspección, pero una sola pasada en este equipo no constituye un benchmark. Para una repetición más controlada, conserva versión, modelo, hardware, contexto y configuración junto al JSON.

## 2.3 — Ventana de contexto frente a contexto gestionado

### Requisitos

- Python 3.10 o posterior (solo biblioteca estándar).
- Ollama activo y `qwen3.5:9b` disponible.
- Para la comparación completa, Codex CLI instalado, autenticado y con acceso a `gpt-6-luna`. Con `--without-codex` se ejecutan solo los dos casos de Qwen.

### Ejecución

Desde la carpeta raíz `repo/`:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/3_comparar_contexto.py
```

El script calienta Qwen y después envía dos peticiones independientes, cada una con un solo mensaje `user`: una contiene solo la pregunta; la otra contiene la misma pregunta y el informe completo. Genera un marcador aleatorio para cada ejecución, inserta ese valor en `3_documento_sintetico.md` y guarda el informe en un workspace temporal para que Codex lo lea con un comando de solo lectura. El JSON registra entradas, respuestas, coincidencias, tokens que informa cada servicio y prueba observable de la lectura del archivo.

Para repetir solo los dos casos locales, o guardar la ejecución en otra ruta:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/3_comparar_contexto.py --without-codex
python3 uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/3_comparar_contexto.py --output /tmp/contexto.json
```

Codex se ejecuta en sandbox de solo lectura y en una carpeta temporal; no accede al resto del repositorio. La llamada usa el modelo y la autenticación configurados en Codex CLI, y puede consumir la cuota o facturación aplicable. La opción `--without-codex` evita esa ejecución. El documento y el marcador son ficticios; no se envían datos reales.

### Interpretación

- En el primer caso el valor aleatorio no se envía: se espera que Qwen responda `NO DISPONIBLE`. Si lo adivina, el criterio exacto de coincidencia sigue marcando que no recuperó la evidencia.
- En el segundo, el cliente incluye todo el informe en el mensaje `user`. El modelo puede encontrar el dato porque ahora forma parte de su entrada.
- En el tercero, Codex recibe el nombre del archivo, ejecuta una lectura y usa el resultado para contestar. La lectura aparece en los eventos de ejecución JSONL. La ventana del modelo sigue siendo finita: el arnés es quien obtiene y aporta el contenido.

El contexto local se fija en 4096 tokens para esta prueba breve. El ejercicio compara disponibilidad de evidencia, no pretende volver a medir saturación de contexto ni comparar latencias entre CPU local y servicio remoto. Codex informa tokens del turno entero, incluido su arnés, por lo que ese valor no equivale al `prompt_eval_count` de Ollama.

## 2.4 — Compactación, caché de prompts y caché KV

### Requisitos y ejecución

- Python 3.10 o posterior (solo biblioteca estándar).
- Ollama activo y el modelo `qwen3.5:9b` disponible. Si los pesos están en el almacén del repositorio, inicia Ollama desde la raíz de `repo/` con `OLLAMA_MODELS="$PWD/modelos/almacen" ollama serve`.

Ejecuta desde la raíz de `repo/`:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/4_medicion_compactacion_cache.py
```

El programa calienta el modelo antes de medir y guarda las respuestas, entradas, conteos de prompt, tokens de caché si el servidor los expone, duraciones y muestras de memoria en `4_resultados_compactacion_cache.json`. El marcador secreto cambia en cada ejecución. El diálogo es sintético; no usa información real ni llama a servicios externos.

Puedes variar el límite de contexto o el destino del JSON:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/4_medicion_compactacion_cache.py --context 4096
python3 uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/4_medicion_compactacion_cache.py --output /tmp/compactacion.json
```

### Qué compara

- **Historial creciente:** pregunta por el mismo código tras 4, 8 y 12 turnos; mide tokens, prefill, generación y latencia.
- **Posición:** mueve el dato relevante al principio, al medio o al final de un historial del mismo tamaño.
- **Caché observable:** repite exactamente la petición completa y registra `prompt_eval_cached_count` cuando está disponible. Si no aparece, el tiempo de respuesta no basta para afirmar que hubo reutilización.
- **Compactación:** Qwen resume el diálogo completo; después recibe solo el resumen y la pregunta. Se guardan tanto el coste de resumir como la respuesta posterior para revisar si conservó el dato.

En Linux se muestrean `MemAvailable`, swap y el RSS agregado de los procesos Ollama visibles. Son métricas del sistema/proceso, no bytes atribuibles a la caché KV. La API puede revelar reutilización de tokens del prompt sin exponer el tamaño de la KV cache.

El test no convierte la posición de evidencia en una conclusión universal ni vuelve a probar saturación del contexto. La prueba multiagente para repartir una búsqueda y comparar su coste queda en el subapartado 6.2.

## 2.5 — Generación, parámetros y salidas estructuradas

### Requisitos y ejecución

- Python 3.10 o posterior (solo biblioteca estándar).
- Ollama activo y `qwen3.5:9b` disponible. Si los pesos están en el almacén del repositorio, inicia Ollama desde la raíz de `repo/` con `OLLAMA_MODELS="$PWD/modelos/almacen" ollama serve`.

Desde la raíz de `repo/`, ejecuta:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/5_comparar_generacion_json.py
```

El programa calienta el modelo y hace tres repeticiones por condición. Guarda cada respuesta y las métricas de Ollama en `5_resultados_generacion_json.json`. El JSON incluye también un control didáctico creado por el cliente: un objeto sintáctica y estructuralmente válido pero con un total falso, para mostrar que el validador lo rechaza por semántica. Ese control no es una respuesta del modelo. La salida se puede guardar en otra ruta y se pueden ajustar las repeticiones, el contexto y el límite de generación:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/5_comparar_generacion_json.py --repeats 2 --output /tmp/generacion.json
```

### Qué compara y qué valida

- **JSON pedido en el prompt:** el mismo texto pide un objeto JSON; el runtime no recibe un modo de formato.
- **Modo JSON:** Ollama recibe `format: "json"`, sin restringir los campos permitidos.
- **Esquema JSON:** Ollama recibe los campos, tipos y política de propiedades adicionales del esquema.
- **Temperatura:** dentro de la condición de esquema, se compara `0` con `0.8`. Se mantienen `top_p=0.9` y `top_k=40`; cada ejecución guarda su semilla.
- **Validación:** el cliente cuenta si la respuesta se puede parsear, si los campos y tipos esperados están presentes y si coinciden con la respuesta conocida y las reglas de cálculo del pedido ficticio.

El calentamiento se excluye de las mediciones de las condiciones. La tabla de resultados muestra una tarea pequeña y repetida en Qwen3.5 9B; no es una evaluación general ni un benchmark. Que JSON Schema se envíe al servidor no elimina la validación del cliente: el código vuelve a comprobar lo recibido.

Codex no se incluye en la comparación numérica. En esta ruta de Codex CLI no quedan expuestos `temperature`, `top_p` y `top_k` como controles equivalentes, por lo que emparejar valores sería ficticio y mezclaría diferencias del arnés con las del modelo.

## 2.6 — Visión: misma imagen para Qwen y Codex

### Requisitos

- Python 3.10 o posterior (solo biblioteca estándar).
- Ollama activo y `qwen3.5:9b` disponible con capacidad `vision` declarada.
- Codex CLI instalado, autenticado y con acceso a `gpt-6-luna`. Esta llamada usa la cuota o facturación aplicable a Codex; el programa no configura una API key independiente.
- Conectividad al servicio de Codex.

Desde la raíz de `repo/`, ejecuta:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/6_comparar_vision.py
```

El script comprueba la capacidad de visión del modelo en `/api/tags`, calienta Qwen con una petición de texto que queda excluida y luego envía la imagen y pregunta a ambos sistemas. El JSON `6_resultados_vision.json` guarda el hash de la imagen y del prompt, los dos textos de respuesta, la puntuación que debe rellenarse manualmente y los datos reportados por cada cliente. La imagen es sintética y se conserva en `uso-de-ia-y-agentes/Figuras/2_Prompts_Tokens_Y_Ventana_De_Contexto/6_Imagen_Prueba_Vision.png`.

La misma imagen llega por canales diferentes: en Ollama el cliente lee los bytes, los codifica en Base64 y los coloca en `messages[0].images`; en Codex CLI se copia a un directorio temporal y se adjunta con `--image`, mientras el texto del prompt se pasa por `stdin`. La carpeta temporal de Codex contiene solo la imagen, y la ejecución usa `--ephemeral` y sandbox de solo lectura.

La rúbrica de `6_pregunta_vision.json` asigna tres puntos posibles y se aplica manualmente; no se usa un modelo como juez. En la ejecución guardada ambos obtuvieron 3/3: identificaron la taza amarilla, el cactus verde en la maceta y el libro azul, y señalaron el cactus como objeto central. La imagen se revisó visualmente para que la clave dijera «libro», no «cuaderno».

En esta pasada, Qwen informó 141,31 s de pared (129,31 s de prefill/procesamiento de entrada y 11,42 s de generación; carga tras calentar: 0,15 s). Codex tardó 5,88 s de pared. No es un benchmark: la primera ruta es Qwen local en CPU y la segunda es Codex remoto con su arnés; además, las métricas de tokens tienen alcances distintos. El resultado solo caracteriza esta pregunta e imagen.

Para cambiar el contexto de Qwen, el límite de salida o el destino del JSON:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/6_comparar_vision.py --context 8192 --max-tokens 160 --output /tmp/vision.json
```

## 2.7 — Una generación frente a tres muestras

### Requisitos y ejecución

- Python 3.10 o posterior (solo biblioteca estándar).
- Ollama activo y `qwen3.5:9b` disponible.
- Para la comparación con Codex: Codex CLI instalado, autenticado y con acceso a `gpt-6-luna`. Las llamadas consumen la cuota o facturación aplicable.

Desde la raíz de `repo/`, ejecuta:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/7_comparar_compute.py
```

El script calienta Qwen y excluye esa llamada. Para ejecutar solo Ollama, añade `--without-codex`. El resultado queda en `7_resultados_compute.json`; se puede cambiar su ruta con `--output`. `--resume` permite completar el sistema que falta en un JSON donde el otro ya tiene sus ocho tareas y tres candidatas por tarea.

### Qué compara

El conjunto fijo tiene ocho problemas numéricos con respuesta exacta. Para cada problema se generan tres respuestas. La **condición N=1** usa la primera; la **condición N=3** selecciona un entero solo si al menos dos de las tres respuestas coinciden. Si no hay mayoría estricta, se registra que no hubo respuesta seleccionada. La respuesta esperada puntúa las condiciones después de la selección; no se envía al modelo ni se usa para escoger la mayoría.

Qwen usa temperatura 0,7, top-p 0,9, top-k 40 y semillas 42, 43 y 44; N=1 reutiliza el primer candidato de N=3 para emparejar la comparación. Codex recibe tres llamadas independientes con el mismo prompt y esfuerzo `none`, pero esta ruta CLI no expone semilla ni temperatura equivalentes. Por eso las condiciones se comparan dentro de cada sistema; las métricas y latencias de Ollama y Codex se presentan por separado.

El JSON conserva las tres salidas literales por problema, el número que pudo parsearse, el resultado seleccionado, el acierto, las llamadas, tokens y tiempos. También registra los tokens de prompt que Ollama informa como leídos de caché: las llamadas repetidas pueden reutilizar prefijos, y esa caché no se desactiva en esta medición.

La tarea es una demostración pequeña, no un benchmark. Más muestras elevan el número de llamadas y el coste; la votación puede no alcanzar mayoría o puede elegir una respuesta equivocada. Los tokens de Codex incluyen el turno completo y su arnés, así que no equivalen a los conteos de Ollama ni permiten comparar costes o velocidades entre sistemas.
