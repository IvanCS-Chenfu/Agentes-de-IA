# 🧠 Fundamentos y entrenamiento — Hardware y familias de modelos

> Esta hoja continúa el tema de fundamentos: primero conecta memoria y cómputo con los modelos locales; después compara modelos de decisión, predicción del entorno y acción según su objetivo y evidencia.

⬅️ [Fundamentos y entrenamiento de modelos de IA](Fundamentos-y-entrenamiento-de-modelos-de-IA) · ➡️ [Uso de IA y agentes](Uso-de-IA-y-agentes)

## 📑 Índice de esta hoja

- [5. Hardware, eficiencia y práctica local](#5-hardware-eficiencia-y-práctica-local)

  - [5.1. CPU, GPU, RAM, VRAM y transferencia de datos](#51-cpu-gpu-ram-vram-y-transferencia-de-datos)

  - [5.2. Eficiencia e inferencia local](#52-eficiencia-e-inferencia-local)

  - [5.3. Entrenamiento didáctico en el portátil](#53-entrenamiento-didáctico-en-el-portátil)

- [6. Más allá del LLM generativo](#6-más-allá-del-llm-generativo)

  - [6.1. Modelos de decisión: Jev y clasificadores](#61-modelos-de-decisión-jev-y-clasificadores)

  - [6.2. JEPA y world models](#62-jepa-y-world-models)

  - [6.3. Modelos de acción: VLA y LAM](#63-modelos-de-acción-vla-y-lam)

  - [6.4. Large Physics Models (LPM)](#64-large-physics-models-lpm)

- [7. Límites, evidencia y lectura crítica](#7-límites-evidencia-y-lectura-crítica)

  - [7.1. Error, incertidumbre, sesgos y seguridad](#71-error-incertidumbre-sesgos-y-seguridad)

  - [7.2. Cómo leer una novedad técnica](#72-cómo-leer-una-novedad-técnica)

- [Trabajo Final — Informe reproducible y mapa de modelos](#trabajo-final--informe-reproducible-y-mapa-de-modelos)

## 5. Hardware, eficiencia y práctica local

¿Qué limita ejecutar o entrenar un modelo en un portátil? Importan tamaño de pesos, memoria para activaciones y cachés, ancho de banda, backend de cómputo, contexto y carga simultánea. El modelo puede caber en disco y aun así no caber en la memoria disponible al ejecutarlo.

### 🧠 Mapa del apartado

```mermaid
flowchart LR
    M["Memoria y arquitectura"] --> C["Modelo que cabe"] --> R["Runtime y backend"] --> I["Inferencia medida"]
    C --> T["Entrenamiento viable"] --> E["Evaluación reproducible"]
    I --> E
    click M "#51-cpu-gpu-ram-vram-y-transferencia-de-datos" "Memoria y hardware"
    click C "#51-cpu-gpu-ram-vram-y-transferencia-de-datos" "Estimación de memoria"
    click R "#52-eficiencia-e-inferencia-local" "Runtime y eficiencia"
    click I "#52-eficiencia-e-inferencia-local" "Inferencia"
    click T "#53-entrenamiento-didáctico-en-el-portátil" "Práctica local"
    click E "#53-entrenamiento-didáctico-en-el-portátil" "Medición"
```

### 5.1. CPU, GPU, RAM, VRAM y transferencia de datos

Un modelo usa memoria para pesos, entradas, estados intermedios, cachés y, durante entrenamiento, gradientes y estados del optimizador. Por eso el tamaño de descarga no equivale a la memoria total de ejecución.

#### Qué hace cada pieza

- **CPU:** ejecuta instrucciones de propósito general y coordina procesos; puede calcular inferencia, aunque muchos modelos producen tokens más lentamente que en un acelerador.
- **GPU:** contiene muchas unidades que ejecutan operaciones numéricas en paralelo; es eficaz en multiplicaciones matriciales si el software y la precisión elegida aprovechan el dispositivo.
- **RAM:** memoria principal disponible para procesos, sistema operativo y, en muchos portátiles, memoria gráfica compartida.
- **VRAM:** memoria de una GPU dedicada o asignación gráfica; su capacidad y ancho de banda limitan qué pesos y contexto pueden quedar acelerados.
- **Almacenamiento:** conserva pesos y checkpoints, pero no sustituye memoria de ejecución a velocidad comparable.

En una APU, la GPU integrada comparte memoria física con la CPU; reservar más memoria a gráficos puede reducir la disponible para procesos. También existe coste al transferir tensores entre CPU y GPU. La compatibilidad del backend depende de GPU, controlador, runtime, versión y operación.

#### Estimar memoria sin prometer una cifra exacta

Para pesos de (N) parámetros a (b) bits, una aproximación inicial es (N\times b/8) bytes. Por ejemplo, 4 mil millones de parámetros a 4 bits ocupan aproximadamente 2 GB decimales solo para los valores empaquetados; metadatos, escalas, tablas, formato, runtime y cachés elevan el uso real. En ciertos formatos de cuantización, el tamaño no es exactamente (N\times b/8).

Durante entrenamiento, además de pesos hay activaciones para retropropagación, gradientes y estados del optimizador; el coste puede superar varias veces el de inferencia. Batch, longitud de secuencia, precisión y estrategia distribuida influyen mucho.

#### Caso del portátil de este proyecto

La inspección autorizada encontró Ubuntu 24.04, AMD Ryzen 7 5700U, aproximadamente 14 GiB de RAM visibles por el sistema y gráficos integrados AMD Lucienne; no apareció GPU dedicada. Había unos 6.3 GiB disponibles en ese momento, valor que fluctúa con las aplicaciones. El dispositivo debe tratarse como CPU-first para la práctica. La documentación de Ollama enumera determinadas GPU AMD para ROCm, pero no esta integrada; menciona Vulkan para compatibilidad adicional, cuya aceleración habrá que probar en el equipo.

Esto hace razonable inferencia de modelos pequeños cuantizados con contexto moderado, pero no entrenamiento de modelos grandes. La medición real decidirá configuración y viabilidad; no deducimos velocidad solo de CPU/GPU nominal.

> TODO — Hoja de medición: registrar RAM disponible, modelo, formato, contexto, backend y memoria máxima observada; comparará una estimación con el uso real y explicará cualquier diferencia.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo reconocerlo o corregirlo |
|---|---|
| Creer que si los pesos caben en disco, cabrán en RAM. | Añadir cachés, buffers y memoria del sistema al cálculo y medir con el contexto real. |
| Sumar RAM y VRAM como si fueran intercambiables. | Revisar arquitectura, memoria compartida y restricciones del backend. |
| Suponer que cualquier GPU acelera cualquier modelo. | Verificar GPU, controlador, runtime, formato y operaciones compatibles. |
| Usar parámetros como único indicador de capacidad. | Considerar cuantización, arquitectura, contexto, rendimiento y calidad de tarea. |

#### 💡 Resumen

El tamaño del archivo da una estimación inicial, no el consumo completo. Entrenar exige mucha más memoria que inferir. En el portátil observado se priorizará CPU y se verificará Vulkan antes de atribuir aceleración a la iGPU.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Entrenamiento didáctico](#53-entrenamiento-didáctico-en-el-portátil) | Convierte estas restricciones en una configuración medible. |
| [Selección de modelo y runtime local](Uso-de-IA-y-agentes#13-elegir-instalar-y-comprobar-la-base-local) | Aplica la estimación al agente del tema 2. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Ollama: GPU support](https://github.com/ollama/ollama/blob/main/docs/gpu.mdx) | Lista y condiciones actuales de backends AMD y Vulkan. |
| [NVIDIA: CUDA C++ Programming Guide — memory hierarchy](https://docs.nvidia.com/cuda/cuda-c-programming-guide/) | Jerarquía de memoria y ejecución GPU como ejemplo documentado. |
| [PyTorch: CUDA semantics](https://pytorch.org/docs/stable/notes/cuda.html) | Memoria CUDA, tensores y transferencias en el framework. |

### 5.2. Eficiencia e inferencia local

La inferencia procesa entradas y produce salidas. En un LLM autorregresivo, cada token nuevo depende de los anteriores. La eficiencia depende del número de operaciones, movimiento de datos, longitud de contexto, tamaño de lote, cuantización y runtime.

#### Cuantización y precisión

La cuantización almacena o calcula valores en formatos de menor precisión. Puede reducir memoria y mejorar velocidad si el hardware lo soporta; introduce error numérico y no asegura una degradación uniforme. Una variante cuantizada requiere evaluación de la tarea prevista.

La precisión reducida usada durante inferencia no es lo mismo que modificar los datos del modelo o entrenarlo desde cero. El runtime puede mantener algunas capas o cachés en otra precisión.

#### Batch, contexto y caché KV

Un batch procesa varias secuencias juntas y puede mejorar utilización, a cambio de más memoria. Durante generación, la caché **key-value (KV)** conserva claves y valores de tokens previos para no recalcularlos; su memoria crece con longitud de contexto, capas, cabezas KV, precisión y concurrencia. Reducir contexto o limitar secuencias concurrentes puede ser importante en un portátil.

La acumulación de gradientes combina varios microbatches para aproximar un batch efectivo mayor en entrenamiento, pero no reduce todos los costes ni equivale exactamente a todo esquema con la misma muestra.

#### Medir, no adivinar

Registrar tokens por segundo, latencia al primer token, tiempo total, memoria máxima, temperatura y consumo energético cuando se disponga de medición permite comparar configuraciones. Se deben fijar entradas, salidas, backend, contexto y concurrencia. Las pruebas deben repetirse porque la carga de CPU, temperatura y almacenamiento afectan al resultado.

> TODO — Medición: ejecutar una solicitud fija con contexto corto en CPU y, si un backend compatible está disponible, probar Vulkan; registrar latencia, tokens/s y memoria. Enseñará el rendimiento del equipo concreto, no un ranking universal.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo reconocerlo o corregirlo |
|---|---|
| Creer que cuantizar conserva siempre la calidad. | Comparar salidas y métricas con el modelo de referencia. |
| Pensar que un contexto máximo anunciado es gratis. | Medir KV cache y longitud efectiva en memoria. |
| Comparar tokens/s con prompts o runtimes distintos. | Mantener entradas, generación, versión y backend constantes. |
| Confundir acumulación de gradientes con entrenamiento sin memoria. | Recordar que parámetros y estados del optimizador todavía ocupan memoria. |

#### 💡 Resumen

Cuantización, batch y caché cambian compromisos entre memoria, velocidad y calidad. Medir condiciones equivalentes es esencial para saber qué configuración conviene.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [CPU y memoria](#51-cpu-gpu-ram-vram-y-transferencia-de-datos) | Presenta los recursos en que se ejecuta la inferencia. |
| [Evaluación de sistemas](Evaluacion-y-automatizacion#71-comparación-reproducible-de-capacidades) | Amplía la medición técnica a calidad e intervención humana. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Dettmers et al., “LLM.int8()”](https://arxiv.org/abs/2208.07339) | Cuantización y compromisos para modelos de lenguaje. |
| [Hugging Face Transformers: KV cache](https://huggingface.co/docs/transformers/en/kv_cache) | Función y gestión de la caché durante generación. |
| [Ollama FAQ: context window](https://github.com/ollama/ollama/blob/main/docs/faq.mdx#how-do-i-specify-the-context-window-size) | Configuración del contexto en Ollama. |

### 5.3. Entrenamiento didáctico en el portátil

La práctica central será entrenar un modelo de lenguaje pequeño desde cero y observar el ciclo completo. El objetivo es aprender a preparar datos, establecer una línea base, seguir pérdida y medir recursos; no producir un asistente competitivo ni un LLM de frontera.

#### Diseño experimental

El experimento debe fijar un corpus pequeño con procedencia clara, un tokenizador o representación apropiada, tamaño del modelo, longitud de secuencia, batch, optimizador, tasa de aprendizaje, número máximo de pasos y criterio de parada. Se reservan ejemplos para validación y prueba antes del entrenamiento.

Los registros deben permitir repetir el experimento: versiones de librerías, sistema, CPU/GPU usada, configuración, semilla cuando sea aplicable, tiempo por paso, memoria, pérdida y muestras generadas. Se conserva un checkpoint razonable y se documentan límites térmicos y energéticos.

#### Interpretar resultados

Se comparan pérdida de entrenamiento y validación, así como ejemplos generados antes/después. La pérdida que baja en ambas sugiere que el objetivo se aprende en ese corpus; una separación creciente puede señalar sobreajuste. Una salida gramatical en un conjunto tan pequeño no demuestra conocimiento general.

Una comparación CPU/GPU solo se hace si existe backend compatible y se informa qué parte se ejecutó en cada dispositivo. No se debe cambiar a la vez modelo, precisión y tamaño de batch si se pretende atribuir causalidad a una sola variable.

> TODO — Código principal: crear un entrenamiento pequeño reproducible que guarde configuración, pérdidas, tiempos, memoria y muestras; enseñará el ciclo entre datos, gradiente, checkpoint y evaluación.

> TODO — Figura: graficar pérdida de entrenamiento/validación y recursos observados desde los registros. Hará visibles convergencia, sobreajuste y coste.

> TODO — Vídeo: guion para que el usuario muestre una ejecución y explique los registros, el límite de escala y una decisión experimental. La grabación la realizará el usuario.

La posible ampliación de ajustar un modelo preentrenado se decidirá cuando se concrete el modelo y las condiciones prácticas; no es necesaria para el objetivo principal.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo reconocerlo o corregirlo |
|---|---|
| Presentar el experimento como «entrenar un ChatGPT». | Declarar tamaño, corpus y capacidades que quedan fuera de alcance. |
| Usar la prueba para elegir cada hiperparámetro. | Separar validación y prueba; conservar un conjunto final reservado. |
| Guardar solo la gráfica final. | Registrar configuración y datos de origen que permiten reproducirla. |
| Comparar CPU/GPU con cargas distintas. | Mantener igual lote, modelo, precisión, longitud y muestras. |

#### 💡 Resumen

El experimento busca comprender y medir, no competir por calidad. La reproducibilidad exige registros y particiones; las conclusiones deben limitarse al corpus y al equipo observados.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Datos y preentrenamiento](Fundamentos-y-entrenamiento-de-modelos-de-IA#41-datos-preparación-y-preentrenamiento) | Explica los pasos de preparación y optimización. |
| [Trabajo Final](#trabajo-final--informe-reproducible-y-mapa-de-modelos) | Integra el experimento con un análisis comparativo. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Karpathy, *nanoGPT*](https://github.com/karpathy/nanoGPT) | Ejemplo educativo de entrenamiento de un Transformer pequeño; el repositorio y su configuración deben fijarse al implementar la práctica. |
| [PyTorch: saving and loading models](https://pytorch.org/tutorials/beginner/saving_loading_models.html) | Persistencia de checkpoints y estados de modelo. |

### 💡 Ideas clave

- La capacidad local depende de todo el sistema, no solo del número de parámetros.
- Los formatos pequeños facilitan ejecución, pero deben evaluarse para la tarea.
- Un experimento didáctico vale por lo que permite observar y reproducir, no por competir con modelos industriales.

## 6. Más allá del LLM generativo

No toda IA útil responde con prosa. Para comparar familias conviene preguntar: ¿qué observan?, ¿qué salida producen?, ¿qué señal de aprendizaje usan?, ¿cómo se mide el éxito? Nombres como JEPA, *world model*, VLA y LAM se solapan parcialmente y no forman categorías mutuamente excluyentes.

### 🧠 Mapa del apartado

```mermaid
flowchart LR
    X["Observación"] --> C["Representación"]
    C --> D["Decisión acotada"]
    C --> F["Predicción de estado futuro"]
    F --> A["Acción y nueva observación"]
    C --> P["Predicción física"]
    D --> V["Evaluación según tarea"]
    F --> V
    A --> V
    P --> V
    click D "#61-modelos-de-decisión-jev-y-clasificadores" "Decisión"
    click F "#62-jepa-y-world-models" "Predicción del entorno"
    click A "#63-modelos-de-acción-vla-y-lam" "Acción"
    click P "#64-large-physics-models-lpm" "Predicción física"
    click V "#7-límites-evidencia-y-lectura-crítica" "Evaluación crítica"
```

### 6.1. Modelos de decisión: Jev y clasificadores

Un clasificador asigna una entrada a una o varias clases; un modelo de decisión puede puntuar opciones o elegir una acción acotada. Son útiles cuando el resultado debe pertenecer a un conjunto definido y puede evaluarse contra criterios explícitos. No todo sistema etiquetado como «decision model» es equivalente.

#### Salida acotada y calibración

Un clasificador puede emitir logits, probabilidades o una clase. Un umbral transforma puntuaciones en una decisión, por ejemplo, derivar una solicitud a revisión humana si la confianza estimada cae bajo cierto nivel. La confianza solo es útil si está calibrada para la población y tarea; un softmax alto no garantiza corrección.

Una categoría «ninguna de las anteriores» evita forzar una elección cuando las opciones no cubren la entrada. También se puede abstener o solicitar revisión. Hay que medir falsos positivos, falsos negativos, cobertura de abstención y coste de cada error.

#### Jev como caso de estudio

Jev se presenta en su fuente del proveedor como un modelo de decisiones estructuradas y acotadas que puede formar parte de un sistema agéntico. Es una afirmación del proveedor, no una taxonomía académica independiente ni una prueba de superioridad general. La comparación debe identificar versión, tarea, acceso, entradas, etiquetas, métricas y baseline. No se deben tratar marca/producto y familia científica como sinónimos.

#### TODO

> TODO — Código/conjunto de prueba: comparar reglas, clasificador sencillo, modelo generativo y Jev solo si el acceso está disponible y se acuerdan condiciones. Medirá acierto, abstención, latencia y coste en casos etiquetados, sin declarar un ganador de antemano.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo reconocerlo o corregirlo |
|---|---|
| Confundir puntuación con probabilidad fiable. | Comprobar calibración y tasa de error por grupos/casos. |
| Obligar al sistema a elegir entre opciones incorrectas. | Añadir abstención o «ninguna» y evaluar su coste. |
| Tomar una página de proveedor como validación independiente. | Etiquetar la procedencia y buscar evaluación reproducible. |
| Comparar productos con acceso y prompts distintos. | Alinear tarea, datos, herramientas y presupuesto o documentar diferencias. |

#### 💡 Resumen

Las decisiones acotadas pueden facilitar control y evaluación. Un modelo solo debe escoger entre opciones cuando el conjunto de opciones y el costo del error estén definidos.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Prompts y éxito](Uso-de-IA-y-agentes#21-instrucciones-prompts-y-salidas-comprobables) | Convierte decisiones en criterios observables. |
| [Jev, clasificadores y routers](Hardware-y-familias-de-modelos#61-modelos-de-decisión-jev-y-clasificadores) | Usa decisiones como paso dentro de un agente. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Typesafe AI: Introducing System One Models and Jev](https://typesafe.ai/blog/introducing-system-one-models-and-jev) | Qué afirma el proveedor sobre Jev; debe leerse como fuente primaria comercial, no como evaluación independiente. |
| [Guo et al., “On Calibration of Modern Neural Networks”](https://arxiv.org/abs/1706.04599) | Diferencia entre confianza expresada y calibración empírica. |

### 6.2. JEPA y *world models*

JEPA significa *Joint Embedding Predictive Architecture*: una familia de objetivos que predice representaciones de partes o estados ausentes a partir de otras observaciones, en lugar de reconstruir necesariamente cada píxel o palabra. Un *world model* es un término más amplio para un modelo interno que representa o predice aspectos de un entorno y puede apoyar planificación; los usos varían por comunidad.

#### Predicción en espacio latente

En I-JEPA, una imagen de contexto alimenta un codificador y un predictor estima embeddings de regiones objetivo; se entrena una representación que captura regularidades sin requerir reconstrucción pixel a pixel del objetivo. El diseño de objetivos y mecanismos de estabilidad determina qué propiedades aprende.

V-JEPA extiende ideas de predicción de representaciones a vídeo. V-JEPA 2 reporta tareas de percepción y planificación en robótica en investigación; el artículo y la configuración experimental deben consultarse para entender los datos, evaluaciones y límites. No equivale por ello a un agente general listo para cualquier robot.

#### Estado, dinámica y planificación

Un modelo de dinámica puede aproximar cómo evoluciona un estado al aplicar una acción: (s_{t+1}\approx f(s_t,a_t)). El planificador puede comparar secuencias de acciones usando predicciones del modelo. Si el estado está mal representado o la dinámica no generaliza, el plan puede fallar. Un mundo físico real añade incertidumbre, latencia y contactos no vistos.

JEPA puede contribuir a aprender representaciones predictivas; no toda JEPA incluye acciones o planificación, y no todo *world model* usa JEPA. Se comparan por entradas, salidas, objetivo, acoplamiento con acciones y evaluación.

#### TODO

> TODO — Diagrama y simulación: predecir estados futuros simples (por ejemplo, posición de un punto) y contrastar predicción en estado visible con una representación latente conceptual. Mostrará cómo un error de dinámica se propaga al plan.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo reconocerlo o corregirlo |
|---|---|
| Usar JEPA y world model como sinónimos. | Identificar objetivo de representación, predicción y si hay dinámica/acción. |
| Creer que predecir un embedding equivale a predecir píxeles. | Describir qué salida produce y cómo se valida. |
| Interpretar una demo como competencia robótica general. | Revisar tareas, simuladores, robots, datos y resultados medidos. |
| Suponer que un planificador compensa cualquier modelo imperfecto. | Evaluar error de modelo y distribución de estados visitados. |

#### 💡 Resumen

JEPA describe una estrategia de aprendizaje predictivo en representaciones. *World model* abarca modelos internos del entorno y puede incluir dinámica y planificación. Sus intersecciones dependen del sistema concreto.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Modelos VLA y LAM](#63-modelos-de-acción-vla-y-lam) | Conecta percepción con acciones observables. |
| [ROS 2 y Gazebo](https://github.com/IvanCS-Chenfu/Gazebo/wiki) | Ofrecen contexto futuro para simulación y robótica. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Assran et al., “Self-Supervised Learning from Images with a Joint-Embedding Predictive Architecture”](https://arxiv.org/abs/2301.08243) | Diseño y objetivo de I-JEPA. |
| [Meta: V-JEPA 2 world-model benchmarks](https://ai.meta.com/blog/v-jepa-2-world-model-benchmarks/) | Afirmaciones y tareas reportadas por el equipo de V-JEPA 2. |
| [Ha y Schmidhuber, “World Models”](https://arxiv.org/abs/1803.10122) | Ejemplo de representación comprimida, dinámica y uso para control. |

### 6.3. Modelos de acción: VLA y LAM

Un modelo VLA (*vision-language-action*) combina observación visual, instrucción lingüística y predicción de acciones, a menudo en robótica. LAM (*large action model*) se usa de manera menos uniforme: puede referirse a modelos que eligen o emiten acciones en interfaces digitales o entornos físicos. Las etiquetas pueden solaparse y no bastan para entender un sistema.

#### De percepción a acción

Un ciclo de control recibe una observación, interpreta la meta, selecciona una acción y vuelve a observar el estado resultante. En un robot, la salida puede convertirse en comandos de bajo nivel o secuencias de acciones; se requieren límites físicos, controladores, sensores y parada segura. En una interfaz digital, la acción podría ser pulsar un botón o rellenar un formulario; hay que verificar que la interfaz cambió como se esperaba.

RT-2 es un ejemplo de investigación que combina visión-lenguaje y acción robótica y representa acciones como tokens para transferir conocimiento de tareas web a control. No es un estándar universal de VLA. Algunos sistemas separan el modelo semántico de un controlador determinista.

#### Datos y evaluación

Demostraciones, teleoperación, trayectorias y datos de estados pueden enseñar políticas de acción. El éxito requiere más que una respuesta plausible: finalización de la tarea, precisión temporal, robustez a perturbaciones, seguridad y recuperación tras error. Una política puede funcionar en un laboratorio y fallar con iluminación, disposición o latencia distintas.

#### TODO

> TODO — Tabla y simulación conceptual: comparar un caso de interfaz digital y uno robótico en observaciones, acciones, riesgos y evidencia de éxito; simular observar → actuar → observar en un entorno ficticio. Aclarará que las etiquetas VLA/LAM no determinan por sí solas el nivel de control.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo reconocerlo o corregirlo |
|---|---|
| Tratar VLA y LAM como categorías excluyentes. | Describir entradas, salidas y uso, no solo el nombre. |
| Confundir producir una acción con ejecutarla con seguridad. | Identificar runtime, actuador, permisos, límites y verificación posterior. |
| Evaluar por la descripción verbal de la acción. | Comprobar el estado real de la interfaz o del entorno. |
| Generalizar desde una demostración controlada. | Revisar número de tareas, entornos, perturbaciones y tasa de fallos. |

#### 💡 Resumen

Los sistemas de acción cierran el ciclo entre observar y cambiar un entorno. Su evaluación debe medir resultados y fallos en el entorno de ejecución, además de la calidad de la salida del modelo.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Estado, planificación, acción y observación](Codex-y-agente-local#31-bucle-del-agente-y-llamadas-a-herramientas) | Explica el ciclo agéntico en sistemas digitales. |
| [JEPA y world models](#62-jepa-y-world-models) | Aporta predicción del entorno que puede apoyar planificación. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Brohan et al., “RT-2: Vision-Language-Action Models Transfer Web Knowledge to Robotic Control”](https://arxiv.org/abs/2307.15818) | Diseño y evaluaciones reportadas de RT-2. |
| [Wang et al., “Large Action Models: From Inception to Implementation”](https://arxiv.org/abs/2412.10047) | Propuesta y uso del término LAM en esa investigación. |

### 6.4. Large Physics Models (LPM)

En esta wiki, **LPM** significa *Large Physics Models*, como se acordó en la planificación. La literatura utiliza la etiqueta para propuestas de modelos de gran escala orientados a tareas de física; hay que especificar el artículo o sistema concreto, porque las capacidades y la definición pueden cambiar.

#### Qué predice y cómo se comprueba

Un sistema de física puede recibir condiciones iniciales, geometría, materiales, campos o datos observados y predecir trayectorias, propiedades o resultados de simulación. La salida puede ser una magnitud, campo, secuencia o explicación. Una explicación textual convincente no sustituye conservación de energía, simetrías, unidades, incertidumbre ni comparación con mediciones.

Las leyes físicas pueden incorporarse como datos, restricciones, arquitectura, pérdida o verificación posterior. Cada opción tiene supuestos y costos. La validación debe comparar con simulaciones o medidas independientes, intervalos de validez, errores dimensionales y comportamiento fuera de los casos entrenados.

#### Estado de la evidencia

La fuente inicial de la planificación es un trabajo de investigación sobre Large Physics Models. Sus resultados y definición se presentarán como lo que ese paper propone y evalúa; no se inferirá que exista un modelo abierto descargable, que sea un simulador universal o que el entrenamiento pueda reproducirse en un portátil sin comprobarlo.

#### TODO

> TODO — Caso numérico: usar una ecuación sencilla de movimiento y datos simulados para comparar una salida textual con una predicción calculada y verificable. Enseñará la diferencia entre plausibilidad verbal y consistencia física; no simulará entrenar un LPM.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo reconocerlo o corregirlo |
|---|---|
| Interpretar “Large Physics Model” como una definición única. | Citar el trabajo concreto y describir entradas, salida y objetivo. |
| Tomar coherencia verbal como validez física. | Verificar unidades, restricciones y resultados numéricos. |
| Suponer que un modelo predice mejor que un solver tradicional. | Compararlo con baselines adecuados y costos de cómputo. |
| Confundir una propuesta de investigación con un producto reproducible. | Comprobar pesos, código, licencia, datos e instrucciones. |

#### 💡 Resumen

Un LPM se evalúa por las magnitudes físicas que predice y la evidencia disponible, no por el nombre ni por la calidad de su explicación textual. La etiqueta y las capacidades deben vincularse a una fuente concreta.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Cómo leer una novedad técnica](#72-cómo-leer-una-novedad-técnica) | Proporciona un protocolo para valorar esta clase de afirmaciones. |
| [Trabajo Final](#trabajo-final--informe-reproducible-y-mapa-de-modelos) | Integra predicción física como una familia comparada. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Barman et al., “Large Physics Models: Towards a collaborative approach with Large Language Models and Foundation Models”](https://arxiv.org/abs/2501.05382) | Hoja de ruta colaborativa propuesta para desarrollar y evaluar LPM; no presenta un modelo único listo para descargar. |

### 💡 Ideas clave

- El objetivo y la salida explican mejor una familia que su etiqueta comercial.
- Predecir representaciones, elegir una clase, generar texto y actuar son operaciones distintas.
- Las demostraciones y afirmaciones deben leerse a la luz de tareas, datos y validación disponibles.

## 7. Límites, evidencia y lectura crítica

¿Cómo se reconocen límites de un modelo y se juzgan afirmaciones nuevas? Se necesita mirar errores, distribución, calibración, riesgos y procedimientos de evaluación. Un benchmark no reemplaza la pregunta de si el sistema es adecuado para un uso particular.

### 🧠 Mapa del apartado

```mermaid
flowchart LR
    A["Afirmación"] --> B["Fuente y versión"] --> C["Método y datos"] --> D["Comparadores y métricas"] --> E["Reproducción y límites"]
    F["Uso previsto y riesgos"] --> D
    F --> E
    click A "#72-cómo-leer-una-novedad-técnica" "Evaluar afirmaciones"
    click B "#72-cómo-leer-una-novedad-técnica" "Fuente y versión"
    click C "#72-cómo-leer-una-novedad-técnica" "Método"
    click D "#71-error-incertidumbre-sesgos-y-seguridad" "Métricas y riesgos"
    click E "#72-cómo-leer-una-novedad-técnica" "Límites y reproducción"
    click F "#71-error-incertidumbre-sesgos-y-seguridad" "Uso y riesgos"
```

### 7.1. Error, incertidumbre, sesgos y seguridad

Los modelos fallan por datos incompletos, entradas diferentes a las conocidas, objetivos mal especificados, errores de implementación o uso fuera del alcance. El modo de fallo depende de si el sistema clasifica, genera, predice estados o controla acciones.

#### Incertidumbre y distribución

La incertidumbre puede surgir por falta de información, ambigüedad, ruido o diferencia entre el dominio de entrenamiento y el de uso. Algunas técnicas estiman incertidumbre, pero una puntuación no cubre automáticamente todos los modos de fallo. Conviene definir cuándo el sistema responde, se abstiene, pide aclaración o pasa el caso a revisión.

#### Sesgo y seguridad contextual

Un benchmark agregado puede ocultar diferencias entre grupos o casos raros. Se identifican grupos relevantes para el uso, se evalúan resultados desglosados cuando sea adecuado y se consideran privacidad, seguridad y consecuencias de error. Una métrica justa en un conjunto puede no garantizar justicia en otro contexto.

Las acciones externas requieren controles adicionales: permisos mínimos, sandbox, revisión de cambios y mecanismo de parada. Para este curso, los ejercicios usan datos ficticios y acciones reversibles mientras se aprende el flujo.

#### TODO

> TODO — Tabla de fallos: recopilar errores reproducibles del modelo pequeño y de casos de estudio, con evidencia, impacto y criterio de mitigación. Enseñará a describir un límite en lugar de resumirlo como «la IA se equivoca».

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo reconocerlo o corregirlo |
|---|---|
| Llamar aleatoria a toda incertidumbre. | Separar ambigüedad, variabilidad de muestreo y cambio de distribución. |
| Usar la exactitud promedio para ocultar fallos graves. | Añadir métricas por clase/grupo y severidad de error. |
| Asumir que un benchmark cubre seguridad operacional. | Evaluar tareas, usuarios y efectos concretos del despliegue. |
| Dar permisos amplios para compensar errores del agente. | Aplicar privilegio mínimo, confirmación y límites de alcance. |

#### 💡 Resumen

El error debe describirse según origen, impacto y condiciones. La evaluación debe mirar poblaciones y riesgos del uso previsto; abstención, revisión y permisos limitados son partes del diseño.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Privacidad, inyección y permisos](Evaluacion-y-automatizacion#72-privacidad-contenido-hostil-y-límites-de-acción) | Lleva los controles al agente y a sus herramientas. |
| [Calidad y recursos](Evaluacion-y-automatizacion#71-comparación-reproducible-de-capacidades) | Mide resultados y esfuerzo humano. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [NIST AI Risk Management Framework](https://www.nist.gov/itl/ai-risk-management-framework) | Gestión de riesgos y validez según contexto de uso. |
| [Suresh y Guttag, “A Framework for Understanding Sources of Harm throughout the Machine Learning Life Cycle”](https://arxiv.org/abs/1901.10002) | Fuentes de daño a lo largo del ciclo de vida de sistemas de ML. |

### 7.2. Cómo leer una novedad técnica

Una afirmación técnica puede referirse a una arquitectura, un producto, una demostración, un benchmark o una comparación. Antes de repetirla como hecho, se identifica quién la hizo, qué evidencia presenta y qué condiciones permitirían reproducirla.

#### Ficha de lectura

1. **Afirmación exacta:** ¿qué tarea o capacidad se dice mejorar?
2. **Fuente y fecha:** ¿paper, documentación, proveedor, nota de prensa o reproducción independiente?
3. **Sistema y versión:** ¿qué pesos, código, prompt, runtime y herramientas se usaron?
4. **Datos y evaluación:** ¿hay contaminación, selección de casos o conjunto público? ¿qué mide el benchmark?
5. **Comparadores:** ¿se usa la misma configuración y presupuesto para baseline y sistema nuevo?
6. **Costo y límites:** ¿hardware, latencia, muestras fallidas, intervalos, restricciones y licencia?
7. **Reproducción:** ¿terceros confirman el resultado y se publicaron artefactos suficientes?

Una demo demuestra que se observó una ejecución, no su tasa de éxito general. Un paper ayuda a conocer método y evaluación, aunque también puede tener limitaciones. El proveedor es fuente primaria sobre su propio producto, pero los resultados comparativos necesitan contexto e idealmente evaluación independiente.

#### Actualizar una wiki viva

Para modelos emergentes se guarda la fecha de consulta y se separa evidencia de interpretación. Una formulación prudente identifica qué equipo reportó qué resultado y enlaza al método; evita titulares sin matices como «resuelve X». Cuando cambian versiones, se vuelve a revisar compatibilidad y las tablas de comparación.

> TODO — Análisis guiado: elegir una afirmación pública sobre Jev, JEPA, VLA o LPM, completar la ficha y contrastar fuente primaria con evidencia reproducible disponible. Enseñará a distinguir promesa, demostración y resultado medido.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo reconocerlo o corregirlo |
|---|---|
| Repetir una cifra del resumen sin leer método. | Abrir método, apéndice y protocolo de evaluación. |
| Comparar benchmarks con versiones o condiciones diferentes. | Indicar versión y comprobar que la tarea es comparable. |
| Presentar una limitación como prueba de que todo el sistema es inútil. | Ajustar la conclusión a la evidencia medida. |
| Usar una fuente de proveedor como confirmación independiente. | Etiquetar la relación de la fuente y buscar replicación externa. |

#### 💡 Resumen

La lectura crítica conecta afirmación, sistema, método, comparación y reproducción. La conclusión debe ser tan amplia como la evidencia y no más.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Evaluación durante el desarrollo](Fundamentos-y-entrenamiento-de-modelos-de-IA#43-evaluación-durante-el-desarrollo) | Aplica métricas y datos reservados a una novedad. |
| [Mejora basada en evidencia](Evaluacion-y-automatizacion#71-comparación-reproducible-de-capacidades) | Usa fallos medidos para modificar el agente. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Pineau et al., “Improving Reproducibility in Machine Learning Research”](https://jmlr.org/papers/v22/20-303.html) | Prácticas de transparencia y reproducibilidad en investigación ML. |
| [NIST AI RMF Playbook](https://airc.nist.gov/airmf-resources/playbook/) | Preguntas prácticas para gobernar, mapear, medir y gestionar riesgos. |

### 💡 Ideas clave

- «Funciona» necesita una tarea, un contexto y un criterio de éxito.
- Los resultados del proveedor, los papers y las replicaciones tienen roles distintos como evidencia.
- Versiones, costos y errores forman parte de la interpretación, no son detalles secundarios.

## Trabajo Final — Informe reproducible y mapa de modelos

> Este trabajo integra el ciclo de aprendizaje con una comparación razonada de modelos: qué entrenaste, qué observaste y qué enfoque elegirías para tareas distintas.

## 📌 Ficha rápida

| Campo | Información |
|---|---|
| Requisitos | Apartados [1–7](Fundamentos-y-entrenamiento-de-modelos-de-IA) de este tema y mediciones del equipo. |
| Entregable | Modelo didáctico entrenado, informe reproducible, gráficas derivadas de registros y mapa razonado de familias. |

## Objetivo

Entrenar un modelo diminuto, evaluarlo con datos reservados y documentar sus límites. Después, elaborar un mapa que relacione tareas concretas con generación, decisión, predicción de estados o acción. La finalidad no es declarar un modelo ganador, sino justificar qué señales y evidencia necesita cada problema.

## Conceptos integrados

- Separación entre datos de entrenamiento, validación y prueba.
- Representación, pérdida, gradiente y predicción autorregresiva.
- Relación entre hardware, memoria, precisión y rendimiento.
- Diferencia entre LLM generativo, clasificación/decisión, JEPA/*world models*, VLA/LAM y LPM según entrada, salida y objetivo.
- Evaluación de errores, calidad de evidencia y límites.

## Resultado esperado

El informe documentará corpus y licencia, configuración, versiones, equipo, tiempo, memoria, curvas de pérdida, muestras, métricas y errores. Separará observaciones verificadas de hipótesis. El mapa comparará casos y señalará datos requeridos, acciones, riesgos y validación adecuada.

## Desarrollo

1. Definir una tarea pequeña y un criterio de éxito verificable.
2. Congelar un corpus reducido y reservar datos de prueba antes del ajuste.
3. Entrenar el modelo pequeño dentro del presupuesto acordado; guardar configuración y registros.
4. Evaluar con baseline y ejemplos predefinidos; documentar fallos representativos.
5. Trazar una comparación por tarea y no solo por nombre de familia.
6. Concluir qué se aprendió, qué no permite afirmar el experimento y qué cambiaría en una nueva iteración.

> TODO — Código integrado: automatizar el experimento y guardar registros de forma reproducible. Se definirá y aprobará durante la fase práctica.

> TODO — Figuras: producir gráficas de pérdida, tiempo y memoria a partir de los registros reales. No se crearán gráficas con datos ficticios que parezcan mediciones.

> TODO — Vídeo: guion para que el usuario explique configuración, una salida, un error y las limitaciones. La ejecución y grabación serán suyas.

## Posibles ampliaciones

- Comparar una cuantización o una configuración de batch manteniendo el resto fijo.
- Añadir un pequeño caso de recuperación de documentos sin reentrenar los pesos.
- Replicar una afirmación de investigación si el código, los datos y el equipo lo permiten.

## Cierre

El proyecto debe dejar claro qué se midió y qué queda fuera de lo medido. Al pasar al tema [Uso de IA y agentes](Uso-de-IA-y-agentes), estas distinciones ayudan a elegir componentes sin exigir que el lector haya terminado este tema.

## 📚 Fuentes

| Fuente | Decisión o concepto respaldado |
|---|---|
| [Goodfellow et al., *Deep Learning*](https://www.deeplearningbook.org/) | Fundamentos de optimización y generalización. |
| [Vaswani et al., “Attention Is All You Need”](https://arxiv.org/abs/1706.03762) | Arquitectura Transformer. |
| [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework) | Evaluación contextual de riesgos. |

---

## 🧭 Navegación

- ⬅️ [Fundamentos y entrenamiento de modelos de IA](Fundamentos-y-entrenamiento-de-modelos-de-IA)
- ➡️ [Uso de IA y agentes](Uso-de-IA-y-agentes)
- 🏠 [Inicio de esta wiki](Home)
