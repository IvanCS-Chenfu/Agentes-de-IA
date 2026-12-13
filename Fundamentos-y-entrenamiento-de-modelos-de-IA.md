# 🧠 Fundamentos y entrenamiento de modelos de IA

> Sigue el camino desde los datos hasta la respuesta de un modelo, aprende las matemáticas que explican ese proceso y entiende la anatomía y el entrenamiento de un LLM.

## 📌 Ficha rápida

| Campo | Información |
|---|---|
| Nivel | Inicial → avanzado; las nociones matemáticas se introducen cuando hacen falta. |
| Requisitos | Ninguno. Python, álgebra lineal, cálculo y probabilidad se presentan progresivamente. |
| Resultado | Explicar qué se ajusta al entrenar, cómo se representa una entrada, cómo se obtiene una predicción y cómo se evalúa sin confundir los datos conocidos con la generalización. |

## 🧭 Antes de leer

Un modelo es una función parametrizada que transforma entradas en salidas. El entrenamiento elige o ajusta sus parámetros a partir de datos y un objetivo; la inferencia usa los parámetros aprendidos para producir una salida. Una aplicación añade interfaz, reglas, memoria o herramientas. Un **agente** es un programa que coordina un modelo y otros componentes para avanzar hacia una meta. En [Uso de IA y agentes](Uso-de-IA-y-agentes) se construyen esos sistemas; no es necesario completar este tema para empezar allí.

La primera versión explica los conceptos y muestra fragmentos breves. Los códigos de práctica, las figuras y los vídeos completos quedan pendientes para la fase posterior.

## 📑 Índice maestro del tema

- [1. Qué aprende una IA](#1-qué-aprende-una-ia)

  - [1.1. Tareas, datos, etiquetas y generalización](#11-tareas-datos-etiquetas-y-generalización)

  - [1.2. Modelo, objetivo, entrenamiento e inferencia](#12-modelo-objetivo-entrenamiento-e-inferencia)

- [2. Matemáticas que explican el aprendizaje](#2-matemáticas-que-explican-el-aprendizaje)

  - [2.1. Vectores, matrices, embeddings y similitud](#21-vectores-matrices-embeddings-y-similitud)

  - [2.2. Probabilidad, pérdida, gradiente y optimización](#22-probabilidad-pérdida-gradiente-y-optimización)

- [3. Anatomía de un LLM](#3-anatomía-de-un-llm)

  - [3.1. Tokenización y embeddings de texto](#31-tokenización-y-embeddings-de-texto)

  - [3.2. Atención y Transformer](#32-atención-y-transformer)

  - [3.3. Predicción y generación](#33-predicción-y-generación)

- [4. Cómo se entrena y se adapta un modelo](#4-cómo-se-entrena-y-se-adapta-un-modelo)

  - [4.1. Datos, preparación y preentrenamiento](#41-datos-preparación-y-preentrenamiento)

  - [4.2. Ajuste posterior y preferencias](#42-ajuste-posterior-y-preferencias)

  - [4.3. Evaluación durante el desarrollo](#43-evaluación-durante-el-desarrollo)

- [5. Hardware, eficiencia y práctica local](Hardware-y-familias-de-modelos#5-hardware-eficiencia-y-práctica-local)

  - [5.1. CPU, GPU, RAM, VRAM y transferencia de datos](Hardware-y-familias-de-modelos#51-cpu-gpu-ram-vram-y-transferencia-de-datos)

  - [5.2. Eficiencia e inferencia local](Hardware-y-familias-de-modelos#52-eficiencia-e-inferencia-local)

  - [5.3. Entrenamiento didáctico en el portátil](Hardware-y-familias-de-modelos#53-entrenamiento-didáctico-en-el-portátil)

- [6. Más allá del LLM generativo](Hardware-y-familias-de-modelos#6-más-allá-del-llm-generativo)

  - [6.1. Modelos de decisión: Jev y clasificadores](Hardware-y-familias-de-modelos#61-modelos-de-decisión-jev-y-clasificadores)

  - [6.2. JEPA y world models](Hardware-y-familias-de-modelos#62-jepa-y-world-models)

  - [6.3. Modelos de acción: VLA y LAM](Hardware-y-familias-de-modelos#63-modelos-de-acción-vla-y-lam)

  - [6.4. Large Physics Models (LPM)](Hardware-y-familias-de-modelos#64-large-physics-models-lpm)

- [7. Límites, evidencia y lectura crítica](Hardware-y-familias-de-modelos#7-límites-evidencia-y-lectura-crítica)

  - [7.1. Error, incertidumbre, sesgos y seguridad](Hardware-y-familias-de-modelos#71-error-incertidumbre-sesgos-y-seguridad)

  - [7.2. Cómo leer una novedad técnica](Hardware-y-familias-de-modelos#72-cómo-leer-una-novedad-técnica)

- [Trabajo Final — Informe reproducible y mapa de modelos](Hardware-y-familias-de-modelos#trabajo-final--informe-reproducible-y-mapa-de-modelos)

## 🧠 Mapa del tema

```mermaid
flowchart LR
    D["Tarea y datos"] --> R["Representación"] --> O["Objetivo y pérdida"] --> P["Parámetros"] --> T["Entrenamiento"] --> I["Inferencia"] --> E["Evaluación"]
    H["Hardware y memoria"] --> T
    H --> I
    O --> F["Otras familias y objetivos"] --> E
    click D "#1-qué-aprende-una-ia" "Ir a qué aprende una IA"
    click R "#2-matemáticas-que-explican-el-aprendizaje" "Ir a matemáticas"
    click O "#4-cómo-se-entrena-y-se-adapta-un-modelo" "Ir a entrenamiento"
    click H "Hardware-y-familias-de-modelos#5-hardware-eficiencia-y-práctica-local" "Ir a hardware"
    click F "Hardware-y-familias-de-modelos#6-más-allá-del-llm-generativo" "Ir a otras familias"
    click E "Hardware-y-familias-de-modelos#7-límites-evidencia-y-lectura-crítica" "Ir a evaluación crítica"
```

## 1. Qué aprende una IA

¿De dónde sale la capacidad de un modelo y qué significan sus predicciones? Este apartado separa la tarea y sus datos del sistema que los procesa. Primero definimos qué sería acertar; después seguimos cómo un modelo ajusta sus parámetros para aproximarse a ese objetivo.

### 🧠 Mapa del apartado

```mermaid
flowchart LR
    A["Tarea y ejemplos"] --> B["Representación de datos"] --> C["Objetivo medible"] --> D["Ajuste de parámetros"] --> E["Prueba en ejemplos nuevos"]
    A --> F["Modelo, producto o agente"]
    click A "#11-tareas-datos-etiquetas-y-generalización" "Tareas y datos"
    click B "#11-tareas-datos-etiquetas-y-generalización" "Datos y representación"
    click C "#12-modelo-objetivo-entrenamiento-e-inferencia" "Objetivo"
    click D "#12-modelo-objetivo-entrenamiento-e-inferencia" "Entrenamiento"
    click E "#11-tareas-datos-etiquetas-y-generalización" "Generalización"
    click F "#12-modelo-objetivo-entrenamiento-e-inferencia" "Modelo y sistema"
```

### 1.1. Tareas, datos, etiquetas y generalización

Una tarea de aprendizaje relaciona información disponible con una salida deseada. Un filtro de correo puede clasificar un mensaje como deseado o no; un modelo de lenguaje predice continuaciones; un sistema de recomendación ordena opciones. Los algoritmos y objetivos pueden ser distintos aunque todos se llamen «IA».

#### De la pregunta a los ejemplos

Un conjunto de datos contiene ejemplos. En aprendizaje supervisado, cada ejemplo suele incluir una entrada (x) y una etiqueta (y): una foto y su categoría, o atributos de una vivienda y su precio observado. En aprendizaje no supervisado no hay necesariamente una etiqueta objetivo suministrada; el sistema busca estructura, compresión o representaciones útiles. En aprendizaje autosupervisado, una parte de los propios datos proporciona la señal: por ejemplo, ocultar una palabra y predecirla.

La etiqueta no es «la verdad» por definición. Es una medición o decisión humana con un proceso de obtención, cobertura y posibles errores. Si las etiquetas reflejan prácticas discriminatorias, ruido o una definición ambigua de éxito, el modelo puede reproducir ese problema con mucha consistencia.

#### Entrenamiento, validación y prueba

Se separan ejemplos para responder preguntas distintas:

| Partición | Uso | Qué no debe ocurrir |
|---|---|---|
| Entrenamiento | Calcular la pérdida y ajustar parámetros. | Evaluar aquí y llamar al resultado rendimiento en casos nuevos. |
| Validación | Elegir hiperparámetros, umbrales o decisiones de diseño. | Reutilizarla como estimación final tras muchas rondas de ajuste. |
| Prueba | Medir una vez el sistema ya elegido, sobre casos reservados. | Consultarla repetidamente para decidir cada cambio. |

Si observaciones del mismo paciente, usuario, vídeo o documento aparecen en entrenamiento y prueba, el resultado puede ser demasiado optimista. La partición debe respetar la unidad real de independencia. La **fuga de datos** ocurre cuando información que no estaría disponible en el uso real influye en el entrenamiento o en la evaluación: un identificador casi único puede revelar la etiqueta, o un dato futuro puede filtrarse en una predicción del pasado.

#### Generalizar no es memorizar

Un modelo generaliza cuando su comportamiento es útil en ejemplos no usados para ajustar sus parámetros y procedentes de una distribución relevante para el uso previsto. No significa que pueda resolver cualquier caso. Una diferencia grande entre resultados de entrenamiento y validación sugiere sobreajuste; un cambio de población, idioma, cámara o condiciones puede producir un cambio de distribución que una partición aleatoria no detecte.

Para un LLM, completar texto parecido a lo visto en el corpus no demuestra por sí solo comprensión robusta, conocimiento actualizado ni veracidad. Hay que especificar tareas, datos de prueba y criterios observables.

#### Ejemplo y recursos pendientes

Una reseña puede usarse para clasificación de sentimiento, extracción de una fecha, resumen o predicción de la siguiente frase. La entrada es la misma; cambian la salida y el criterio de evaluación.

> TODO — Código de ejercicio: crear una tabla pequeña con ejemplos de entrenamiento/validación/prueba y detectar una fuga por identificador compartido. Enseñará por qué una puntuación alta puede no medir generalización.

> TODO — Figura: representar las tres particiones y un caso de cambio de distribución. Hará visible qué información se usa para ajustar, elegir y estimar.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo reconocerlo o corregirlo |
|---|---|
| «El conjunto de datos es objetivo». | Revisar quién definió las etiquetas, qué casos faltan y qué procedimiento generó cada registro. |
| «Una puntuación de entrenamiento demuestra que el modelo funciona». | Compararla con datos reservados y con una línea base pertinente. |
| «Una partición aleatoria siempre es válida». | Agrupar por sujeto, tiempo o fuente cuando haya dependencias entre ejemplos. |
| «Generalizar significa saberlo todo». | Delimitar población, tarea y condiciones en que se midió el rendimiento. |

#### 💡 Resumen

La tarea determina qué salida se aprende; los datos y etiquetas determinan qué señal recibe el sistema. Las particiones permiten separar ajuste, selección y estimación. La generalización solo puede afirmarse respecto a datos y condiciones concretas.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Evaluación durante el desarrollo](#43-evaluación-durante-el-desarrollo) | Convierte estas particiones y objetivos en un protocolo de medición. |
| [Error, incertidumbre y sesgos](Hardware-y-familias-de-modelos#71-error-incertidumbre-sesgos-y-seguridad) | Extiende el análisis a errores y cambios de contexto. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Goodfellow, Bengio y Courville, *Deep Learning*, cap. 5](https://www.deeplearningbook.org/contents/ml.html) | Separación entre entrenamiento, generalización y sobreajuste. |
| [NIST AI Risk Management Framework](https://www.nist.gov/itl/ai-risk-management-framework) | Evaluación contextual, validez, sesgo y límites del uso previsto. |

### 1.2. Modelo, objetivo, entrenamiento e inferencia

Un modelo es una familia de funciones determinada por una arquitectura y unos parámetros. El entrenamiento busca valores de esos parámetros que reduzcan una función objetivo en ejemplos observados. La inferencia aplica los valores ya aprendidos a una entrada nueva. Esta distinción ayuda a localizar qué componente produce cada comportamiento.

#### La función parametrizada

Escribimos (f_\theta(x)) para indicar que la salida depende de la entrada (x) y de parámetros (	heta). En una regresión lineal, por ejemplo, (f_{w,b}(x)=wx+b). Un modelo grande tiene muchos parámetros y una función más expresiva; el número de parámetros no basta para describir la calidad o las capacidades del sistema.

El **objetivo** define qué cambio se desea premiar o penalizar. Una **función de pérdida** asigna un valor numérico a la discrepancia entre la salida del modelo y la señal esperada. Elegir la pérdida es una decisión de modelado: optimizar una métrica sustituta no garantiza optimizar directamente el resultado que importa a las personas.

#### Qué cambia y qué queda alrededor

Durante el entrenamiento se actualizan parámetros del modelo. Los hiperparámetros —como tasa de aprendizaje, lote o número de pasos— configuran el procedimiento, no suelen ser los pesos aprendidos. Durante la inferencia, los pesos se usan; por defecto no se actualizan por cada conversación. La aplicación que rodea al modelo sí puede mantener historial, buscar documentos o invocar herramientas.

| Componente | Ejemplo | Cambia durante la inferencia habitual |
|---|---|---|
| Parámetros aprendidos | Pesos de una red neuronal. | No. |
| Estado de contexto | Mensajes anteriores enviados en una petición. | Sí, se vuelve a construir o ampliar. |
| Memoria externa | Índice o base de datos de una aplicación. | Puede cambiar si el programa escribe en ella. |
| Herramienta | Búsqueda, calculadora o API. | Puede ejecutar una acción externa con autorización. |
| Regla de la aplicación | Umbral, formato o permiso. | No por el aprendizaje del modelo; sí si un operador la cambia. |

Un agente, por tanto, no es simplemente «un modelo que se entrena mientras habla». Es un sistema que puede usar el modelo para seleccionar pasos, recibir resultados de herramientas y repetir el ciclo.

#### Entrenamiento e inferencia en un esquema

En un paso de entrenamiento se calcula una predicción, se mide la pérdida y se modifican los parámetros para reducirla. En inferencia se calcula una predicción con parámetros fijos. La expresión simplificada de una actualización es:

\[
\theta_{t+1}=\theta_t-\eta\nabla_\theta L(\theta_t)
\]

Aquí (\eta) es la tasa de aprendizaje y (\nabla_\theta L) indica cómo cambia la pérdida ante cambios pequeños de cada parámetro. El detalle matemático se desarrolla en [probabilidad, pérdida y gradiente](#22-probabilidad-pérdida-gradiente-y-optimización).

#### Ejemplo y recursos pendientes

Un clasificador de flores puede aprender pesos con ejemplos etiquetados. Al usarlo con una nueva medición, calcula una categoría sin volver a ajustar los pesos. Si una aplicación guarda la consulta para entrenamiento futuro, esa actualización ocurre en un proceso separado y debe declararse.

> TODO — Diagrama: contrastar el flujo de entrenamiento con el de inferencia, separando pesos, contexto y herramientas. Servirá de referencia para reconocer qué pieza puede cambiar en cada sistema.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo reconocerlo o corregirlo |
|---|---|
| Llamar «modelo» a toda la aplicación. | Dibujar por separado modelo, interfaz, almacenamiento, herramientas y permisos. |
| Suponer que el modelo aprende de cada conversación. | Comprobar si existe un proceso explícito de actualización de parámetros; el contexto por sí solo no los modifica. |
| Confundir pérdida con calidad completa. | Preguntar qué conducta aproxima la pérdida y qué aspectos deja fuera. |
| Pensar que un parámetro es una regla legible. | Recordar que los pesos son valores numéricos distribuidos, no una lista explícita de hechos. |

#### 💡 Resumen

El entrenamiento ajusta parámetros frente a un objetivo; la inferencia usa esos parámetros para producir salidas. El sistema completo puede incluir estado, herramientas y reglas externas que no forman parte de los pesos del modelo.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Arquitectura de un agente](Codex-y-agente-local#3-del-modelo-al-agente-arnés-herramientas-y-cambios) | Muestra cómo una aplicación coordina un modelo y herramientas. |
| [Predicción y generación](#33-predicción-y-generación) | Aplica la distinción de entrenamiento/inferencia a un LLM. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Goodfellow, Bengio y Courville, *Deep Learning*, cap. 8](https://www.deeplearningbook.org/contents/optimization.html) | Optimización de parámetros y descenso de gradiente. |
| [Vaswani et al., “Attention Is All You Need”](https://arxiv.org/abs/1706.03762) | Ejemplo de arquitectura parametrizada y entrenamiento de Transformer. |

### 💡 Ideas clave

- Una tarea útil empieza con una salida y un criterio de éxito que puedan observarse.
- Los datos y las etiquetas determinan la evidencia de entrenamiento; su procedencia y sus sesgos importan.
- El modelo es una pieza de un sistema: entrenamiento, inferencia, memoria y acción son procesos diferentes.

## 2. Matemáticas que explican el aprendizaje

¿Cómo se convierten ejemplos en ajustes numéricos? Empezamos con vectores como representaciones y similitudes. Después usamos probabilidad, pérdida y gradientes para describir una actualización de parámetros.

### 🧠 Mapa del apartado

```mermaid
flowchart LR
    V["Vectores y transformaciones"] --> S["Similitud y representación"] --> P["Distribución de probabilidad"] --> L["Pérdida"] --> G["Gradiente"] --> U["Actualización"]
    U --> V
    click V "#21-vectores-matrices-embeddings-y-similitud" "Vectores y matrices"
    click S "#21-vectores-matrices-embeddings-y-similitud" "Embeddings y similitud"
    click P "#22-probabilidad-pérdida-gradiente-y-optimización" "Probabilidad"
    click L "#22-probabilidad-pérdida-gradiente-y-optimización" "Pérdida"
    click G "#22-probabilidad-pérdida-gradiente-y-optimización" "Gradiente"
    click U "#22-probabilidad-pérdida-gradiente-y-optimización" "Optimización"
```

### 2.1. Vectores, matrices, embeddings y similitud

Una red neuronal necesita números. Los vectores y matrices permiten representar entradas y aplicar transformaciones de manera sistemática. Un embedding es un vector aprendido que sitúa un elemento en un espacio numérico útil para una tarea; no es una definición humana del significado del elemento.

#### Vectores y dimensiones

Un vector (x\in\mathbb{R}^d) tiene (d) componentes ordenadas. Por ejemplo, una descripción pedagógica de una fruta podría usar color, masa y dulzor, aunque los embeddings reales no suelen tener ejes interpretables de esa manera. Una matriz (W\in\mathbb{R}^{m\times d}) transforma el vector: (y=Wx). Las dimensiones deben coincidir: (W) espera (d) valores y produce (m).

Una capa lineal añade normalmente un sesgo: (y=Wx+b). Al apilar transformaciones no lineales, una red puede representar relaciones más complejas. Las operaciones lineales por sí solas solo pueden combinar entradas de forma lineal.

#### Producto escalar y similitud

El producto escalar (x\cdot y=\sum_i x_i y_i) crece con la alineación y la magnitud de los vectores. La similitud coseno divide por sus normas:

\[
\operatorname{cos}(x,y)=\frac{x\cdot y}{\lVert x\rVert\lVert y\rVert}
\]

Esto compara orientación y reduce el efecto de la magnitud. Puede ser útil para recuperar textos parecidos, pero «cercano» depende del modelo de embeddings, el corpus y el objetivo con que se entrenó. No demuestra equivalencia semántica ni implica que cada dimensión represente un concepto identificable.

#### Embeddings como representaciones aprendidas

Una tabla de embeddings asigna un vector a cada identificador. Durante el entrenamiento esos vectores se ajustan junto con otros parámetros. Si una tarea exige distinguir palabras por contexto, el sistema puede representar relaciones estadísticas que ayuden a predecir; las relaciones resultantes son dependientes del modelo y del contexto.

En recuperación de documentos, una consulta y fragmentos pueden convertirse en vectores, compararse y ordenarse. Recuperar un fragmento parecido no garantiza que contenga la respuesta: después hay que verificar pertinencia, cobertura y fuente.

#### Ejemplo conceptual y TODO

Para (x=(1,0)), (y=(0.8,0.6)), el producto escalar es (0.8) y la similitud coseno también es (0.8), porque (y) tiene norma 1. Si multiplicamos (y) por un factor positivo, su similitud coseno con (x) no cambia, aunque su producto escalar sí.

> TODO — Código y gráfica: calcular distancias y similitud coseno de unos pocos vectores 2D y visualizar cómo el cambio de norma afecta a cada medida. Aclarará qué compara una métrica geométrica y qué no permite concluir sobre embeddings reales.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo reconocerlo o corregirlo |
|---|---|
| Interpretar una dimensión como una palabra o rasgo concreto. | No asignar significado sin un método de análisis y evidencia específica. |
| Llamar «distancia semántica» a cualquier distancia vectorial. | Indicar espacio, métrica y modelo que producen los vectores. |
| Ignorar normalización. | Comprobar si la métrica depende de la magnitud o solo de la orientación. |
| Suponer que similitud implica verdad. | Verificar el contenido recuperado y su relación con la pregunta. |

#### 💡 Resumen

Vectores codifican entradas numéricas; matrices y capas las transforman. Los embeddings son coordenadas aprendidas y las similitudes son medidas condicionadas por el modelo y la métrica elegida.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Tokenización y embeddings](#31-tokenización-y-embeddings-de-texto) | Muestra cómo los tokens de un LLM se convierten en vectores. |
| [Tokens, contexto y recuperación](Uso-de-IA-y-agentes#23-ventana-de-contexto-frente-a-contexto-gestionado) | Usa representaciones y búsqueda en aplicaciones con documentos. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Jurafsky y Martin, *Speech and Language Processing*, capítulo de embeddings](https://web.stanford.edu/~jurafsky/slp3/) | Vectores distribuidos y similitud en procesamiento del lenguaje. |
| [Sentence Transformers: semantic textual similarity](https://www.sbert.net/docs/sentence_transformer/usage/semantic_textual_similarity.html) | Uso y límites operativos de la similitud entre embeddings de frases. |

### 2.2. Probabilidad, pérdida, gradiente y optimización

El entrenamiento necesita una señal que indique qué predicciones son mejores y una regla para modificar los parámetros. La probabilidad describe incertidumbre sobre resultados; la pérdida cuantifica errores para optimizar; el gradiente orienta cambios locales.

#### Distribuciones y entropía cruzada

Una distribución categórica asigna probabilidades que suman 1 a resultados mutuamente excluyentes. Si un clasificador da probabilidades ((0.1,0.7,0.2)), prefiere la segunda clase. Cuando la clase verdadera es la segunda, la entropía cruzada es (-\log(0.7)); si asigna probabilidad casi cero al resultado correcto, la pérdida es grande.

En predicción del siguiente token, cada posición tiene un vocabulario finito y el modelo asigna una distribución sobre posibles tokens. Durante el entrenamiento, se compara esa distribución con el token observado. Perplejidad es la exponencial de la pérdida promedio por token bajo convenciones concretas; es útil para predicción en el mismo dominio, pero no mide por sí sola utilidad ni veracidad.

#### Derivada y gradiente

Para una función escalar (L(\theta)), la derivada indica cuánto cambia localmente (L) al variar un parámetro. El gradiente reúne esas derivadas. Si un parámetro aumenta la pérdida, moverse en sentido opuesto puede reducirla localmente. El descenso de gradiente actualiza (\theta) con (\theta\leftarrow\theta-\eta\nabla L).

En redes profundas, la regla de la cadena propaga derivadas desde la pérdida hacia los parámetros de capas anteriores. La **retropropagación** es el algoritmo eficiente para calcular esas derivadas; el optimizador usa el gradiente para actualizar los parámetros. No son exactamente lo mismo.

#### Lote, tasa y sobreajuste

El gradiente puede estimarse con todos los ejemplos o con un lote pequeño. Los lotes reducen memoria y cómputo por paso, aunque producen estimaciones ruidosas. La tasa (\eta) controla el tamaño del paso: demasiado grande puede saltarse regiones útiles; demasiado pequeña puede hacer el proceso lento. Momentum y Adam adaptan las actualizaciones usando historial y escalas por parámetro.

La pérdida de entrenamiento puede seguir bajando mientras la de validación sube. Ese patrón sugiere que el modelo se ajusta a peculiaridades de los datos vistos. Regularización, parada temprana, datos más representativos o menor capacidad pueden ayudar, pero cada intervención se debe comprobar.

#### Ejemplo didáctico y TODO

Para (L(w)=(w-3)^2), el gradiente es (2(w-3)). Si (w=0) y (\eta=0.1), el siguiente paso es (w=0-0.1(-6)=0.6): se acerca a 3. En una red real hay muchos parámetros, batches y derivadas compuestas.

> TODO — Código y gráfica: entrenar una función o clasificador diminuto, contrastar el gradiente analítico con una diferencia finita y trazar pérdidas de entrenamiento y validación. Mostrará cómo la tasa de aprendizaje afecta al avance y cómo aparece sobreajuste.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo reconocerlo o corregirlo |
|---|---|
| Decir que retropropagación «elige» los pesos. | Separar cálculo del gradiente y regla de actualización del optimizador. |
| Interpretar probabilidades como certeza calibrada. | Medir calibración y error con datos relevantes. |
| Comparar perplejidad entre tokenizadores sin cuidado. | Recordar que la unidad de token y la convención afectan a la cifra. |
| Concluir que menor pérdida siempre es mejor para usuarios. | Añadir métricas de tarea, seguridad y utilidad; revisar errores cualitativos. |

#### 💡 Resumen

La pérdida transforma predicciones en una señal numérica; el gradiente indica la dirección local de cambio y el optimizador actualiza parámetros. La evaluación en datos separados ayuda a detectar si la mejora se extiende más allá del lote de entrenamiento.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Predicción y generación](#33-predicción-y-generación) | Usa probabilidades de siguiente token para producir texto. |
| [Evaluación durante el desarrollo](#43-evaluación-durante-el-desarrollo) | Distingue la pérdida de otros criterios de calidad. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Goodfellow, Bengio y Courville, *Deep Learning*, cap. 6 y 8](https://www.deeplearningbook.org/) | Funciones de coste, retropropagación y optimización. |
| [PyTorch: Automatic differentiation with `torch.autograd`](https://pytorch.org/tutorials/beginner/blitz/autograd_tutorial.html) | Cálculo práctico de gradientes y su papel en entrenamiento. |

### 💡 Ideas clave

- Una representación numérica permite operar, pero no revela automáticamente qué «entiende» un modelo.
- La pérdida es una señal de optimización, no un resumen universal de calidad.
- El gradiente calcula sensibilidad local; el optimizador decide cómo convertirla en actualizaciones.

## 3. Anatomía de un LLM

¿Cómo puede una secuencia de caracteres terminar en una distribución sobre el siguiente token? Este apartado sigue el flujo desde tokenización y embeddings hasta atención, bloques Transformer y selección de tokens durante la generación.

### 🧠 Mapa del apartado

```mermaid
flowchart LR
    T["Texto"] --> K["Tokens e identificadores"] --> E["Embeddings + posición"] --> X["Bloques Transformer"] --> Z["Logits y probabilidades"] --> G["Selección y nuevo token"]
    G --> T
    click T "#31-tokenización-y-embeddings-de-texto" "Tokenización"
    click K "#31-tokenización-y-embeddings-de-texto" "Tokens"
    click E "#31-tokenización-y-embeddings-de-texto" "Embeddings"
    click X "#32-atención-y-transformer" "Transformer"
    click Z "#33-predicción-y-generación" "Predicción"
    click G "#33-predicción-y-generación" "Generación"
```

### 3.1. Tokenización y embeddings de texto

Un LLM no recibe palabras como unidades conceptuales: recibe identificadores de tokens. Un token puede ser una palabra, parte de ella, puntuación, espacio o fragmento frecuente de código. La tokenización determina longitud de secuencia, vocabulario y algunas diferencias de coste y cobertura entre idiomas.

#### Del texto a los identificadores

Un tokenizador aplica una regla aprendida o definida para segmentar texto. Métodos comunes de subpalabras construyen unidades reutilizando fragmentos frecuentes. Una palabra no vista puede componerse de unidades ya existentes; caracteres raros o mezclas de escritura pueden aumentar el número de tokens.

Los identificadores son índices, no números con orden semántico. Si «gato» recibe 18342 y «perro» 731, esa diferencia aritmética no expresa similitud. Los espacios y signos pueden formar parte de los tokens y la codificación visible en un depurador puede resultar poco intuitiva.

#### Embedding y posición

El identificador selecciona un vector en una matriz de embeddings. El modelo añade información de posición —mediante embeddings o codificaciones posicionales— porque la atención por sí sola no distingue el orden de los elementos. Así, la representación inicial contiene identidad del token y posición; los bloques posteriores la transforman en representaciones contextuales.

Los tokens de una frase se pueden tokenizar de forma distinta según el modelo. Por eso las ventanas de contexto se cuentan en tokens y no en palabras, y el límite no implica que todos los tokens reciban atención igual de efectiva.

#### Ejemplo y TODO

Una palabra española con tilde, una palabra poco común y un fragmento como `variable_2` pueden dividirse en varios tokens. La salida numérica depende del tokenizador utilizado.

> TODO — Ejercicio: comparar las segmentaciones de frases en español, nombres propios y código usando un tokenizador elegido para la práctica. Enseñará que token no equivale a palabra y que los límites cambian entre modelos.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo reconocerlo o corregirlo |
|---|---|
| Asumir que cada token es una palabra. | Inspeccionar IDs y fragmentos decodificados con el tokenizador exacto. |
| Tratar los IDs como magnitudes. | Recordar que son etiquetas discretas para seleccionar filas de una tabla. |
| Comparar límites de contexto solo por número de tokens. | Comprobar tokenizador, formato del prompt y memoria de caché. |

#### 💡 Resumen

La tokenización convierte texto en símbolos del vocabulario; los embeddings los transforman en vectores y la posición añade orden. Las reglas dependen del modelo y afectan longitud, coste y cobertura.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Vectores y embeddings](#21-vectores-matrices-embeddings-y-similitud) | Aporta la interpretación matemática de las representaciones. |
| [Tokens y ventana de contexto](Uso-de-IA-y-agentes#23-ventana-de-contexto-frente-a-contexto-gestionado) | Aplica la tokenización al presupuesto de una consulta. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Hugging Face Tokenizers: overview](https://huggingface.co/docs/tokenizers/en/index) | Tokenización, vocabularios e implementación de tokenizadores. |
| [Sennrich, Haddow y Birch, “Neural Machine Translation of Rare Words with Subword Units”](https://arxiv.org/abs/1508.07909) | Motivación de unidades de subpalabras para palabras raras. |

### 3.2. Atención y Transformer

La atención permite que cada posición combine información de otras posiciones de la secuencia según compatibilidades aprendidas. El Transformer organiza este cálculo en capas con atención, redes feed-forward, conexiones residuales y normalización. La arquitectura original popularizó un diseño basado solo en atención, aunque los modelos actuales incluyen numerosas variantes.

#### Query, key y value

Para cada vector de entrada se calculan tres proyecciones: consulta (Q), clave (K) y valor (V). La consulta de una posición se compara con las claves de otras posiciones; las puntuaciones se normalizan con softmax y ponderan sus valores. La forma habitual es:

\[
\operatorname{Attention}(Q,K,V)=\operatorname{softmax}\left(\frac{QK^T}{\sqrt{d_k}}+M\right)V
\]

La división por (\sqrt{d_k}) controla la escala de los productos; (M) puede enmascarar posiciones prohibidas. En atención causal, el token no debe mirar tokens futuros durante el entrenamiento autorregresivo.

#### Cabezas, capas y conexiones

La multi-head attention calcula varias proyecciones en paralelo y combina sus resultados. No conviene asignar a cada cabeza una interpretación humana fija sin análisis. Una capa Transformer combina atención con una red feed-forward aplicada a cada posición, y suele incluir normalización y conexiones residuales que facilitan el flujo de información y gradientes.

El texto atraviesa muchas capas. La representación de cada posición incorpora progresivamente información contextual. La arquitectura, el tamaño, los datos, el objetivo y el ajuste posterior contribuyen juntos al comportamiento observado.

#### Costo y límites de las analogías

La atención densa tradicional compara pares de posiciones y su coste de cómputo crece aproximadamente de forma cuadrática con la longitud, aunque implementaciones modernas pueden reducir memoria o usar otros mecanismos. La analogía «el modelo presta atención» ayuda a imaginar pesos de combinación, pero no implica atención consciente ni lectura humana.

#### Ejemplo y TODO

En una secuencia “El perro persiguió al balón porque estaba en movimiento”, la representación de “estaba” puede combinar información de tokens anteriores. La arquitectura permite esa combinación; no garantiza que la referencia se resuelva correctamente.

> TODO — Diagrama y cálculo reducido: mostrar Q, K, V, máscara causal y pesos de atención en una secuencia corta. Enseñará qué posiciones pueden contribuir a cada salida y qué operación hace la ponderación.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo reconocerlo o corregirlo |
|---|---|
| Decir que una cabeza «es» un concepto semántico. | Tratar esa lectura como hipótesis que necesita análisis, no como propiedad garantizada. |
| Omitir la máscara causal al explicar generación. | Mostrar que una posición no ve las siguientes en el objetivo autorregresivo. |
| Confundir atención con memoria persistente. | La atención combina estados de la secuencia actual; una base persistente es otro componente. |
| Presentar el Transformer de 2017 como arquitectura inmutable. | Distinguir el diseño original de variantes y sistemas modernos. |

#### 💡 Resumen

La atención construye mezclas contextuales de valores ponderados por compatibilidad. Un Transformer apila estos bloques con otras operaciones. La ecuación explica el mecanismo, no garantiza comprensión ni una interpretación simple de cada cabeza.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Predicción y generación](#33-predicción-y-generación) | Convierte la representación final en probabilidades del siguiente token. |
| [Contexto y recuperación](Uso-de-IA-y-agentes#23-ventana-de-contexto-frente-a-contexto-gestionado) | Distingue el contexto de la conversación de una memoria externa. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Vaswani et al., “Attention Is All You Need”](https://arxiv.org/abs/1706.03762) | Atención escalada, multi-head y arquitectura Transformer original. |
| [Dao et al., “FlashAttention”](https://arxiv.org/abs/2205.14135) | Optimización de memoria y cálculo para atención exacta. |

### 3.3. Predicción y generación

Un modelo autorregresivo estima una distribución para el token siguiente condicionada a los anteriores. La generación repite el ciclo: calcula logits, los transforma en probabilidades, selecciona un token y lo añade al contexto. El texto generado es una secuencia de decisiones, no una recuperación automática de una respuesta verificada.

#### De logits a probabilidades

La última capa produce **logits**, puntuaciones sin normalizar para cada token del vocabulario. Softmax los convierte en probabilidades. Durante el entrenamiento, cada posición puede contribuir a la pérdida comparando la distribución con el token que seguía en los datos.

En inferencia se decide cómo seleccionar el siguiente token. `argmax` elige siempre el más probable; muestreo aleatorio puede aumentar diversidad. **Temperatura** modifica la concentración de la distribución antes del muestreo: valores menores favorecen opciones con puntuación alta; valores mayores hacen relativamente más accesibles alternativas menos probables. No es un control de veracidad.

#### Contexto, parada y errores

El contexto incluye instrucciones y turnos anteriores que el programa envía al modelo. Al aproximarse al límite, el sistema debe truncar, resumir o rechazar parte de la entrada. La salida puede terminar por token de parada, máximo de generación u otra regla del runtime.

El muestreo puede producir variación entre ejecuciones. La generación puede ser fluida y aun así contener afirmaciones falsas, inconsistencias o citas inexistentes. Para tareas factuales se agregan fuentes, recuperación, código determinista o revisión humana según el riesgo.

#### Ejemplo y TODO

Si las probabilidades del siguiente token son `sol: 0.6`, `luna: 0.3`, `mar: 0.1`, `argmax` elige `sol`. El muestreo puede producir otras opciones; temperatura cambia la distribución efectiva antes de elegir.

> TODO — Simulación: presentar una distribución pequeña y comparar `argmax` con muestreo a varias temperaturas. Hará visible que la estrategia cambia diversidad, pero no verifica la corrección del contenido.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo reconocerlo o corregirlo |
|---|---|
| Tratar la frase generada como una respuesta consultada en una base factual. | Separar texto generado de evidencia recuperada y comprobar afirmaciones. |
| Decir que temperatura baja «elimina alucinaciones». | Interpretarla como cambio de aleatoriedad, no mecanismo de comprobación. |
| Confundir probabilidad del token con probabilidad de que la respuesta sea cierta. | La distribución modela continuaciones bajo el modelo y el contexto, no verdad calibrada. |
| Pensar que contexto largo garantiza que todo se use bien. | Evaluar recuperación de información según posición, distracción y tarea. |

#### 💡 Resumen

Un LLM genera iterativamente seleccionando tokens de distribuciones condicionadas al contexto. Los parámetros de muestreo controlan diversidad y repetibilidad; no sustituyen fuentes ni validación.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Prompts y criterios de éxito](Uso-de-IA-y-agentes#21-instrucciones-prompts-y-salidas-comprobables) | Enseña a especificar tareas y comprobar resultados de una generación. |
| [Modelos de decisión](Hardware-y-familias-de-modelos#61-modelos-de-decisión-jev-y-clasificadores) | Compara generación libre con salidas acotadas. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Radford et al., “Language Models are Unsupervised Multitask Learners”](https://cdn.openai.com/better-language-models/language_models_are_unsupervised_multitask_learners.pdf) | Predicción del siguiente token como objetivo de modelado de lenguaje. |
| [Hugging Face Transformers: generation strategies](https://huggingface.co/docs/transformers/en/generation_strategies) | Estrategias de decodificación y parámetros de generación. |

### 💡 Ideas clave

- Los tokens son unidades del vocabulario del modelo, no necesariamente palabras.
- La atención contextualiza representaciones; no aporta una base de datos ni una garantía de razonamiento.
- El texto se genera token a token según una distribución y una estrategia de selección.

## 4. Cómo se entrena y se adapta un modelo

¿Qué ocurre entre disponer de datos y usar un modelo? Se preparan ejemplos, se entrena con un objetivo, se adapta a tareas o preferencias y se evalúa con datos no usados para el ajuste. Los nombres de las fases pueden variar entre proyectos; conviene describir el procedimiento real.

### 🧠 Mapa del apartado

```mermaid
flowchart LR
    D["Datos y procedencia"] --> P["Preparación y mezcla"] --> T["Preentrenamiento"] --> A["Ajuste posterior"] --> V["Evaluación y revisión"]
    V --> D
    R["Recuperación externa"] -. "componente de aplicación" .-> V
    click D "#41-datos-preparación-y-preentrenamiento" "Datos"
    click P "#41-datos-preparación-y-preentrenamiento" "Preparación"
    click T "#41-datos-preparación-y-preentrenamiento" "Preentrenamiento"
    click A "#42-ajuste-posterior-y-preferencias" "Ajuste posterior"
    click V "#43-evaluación-durante-el-desarrollo" "Evaluación"
    click R "#42-ajuste-posterior-y-preferencias" "RAG y recuperación"
```

### 4.1. Datos, preparación y preentrenamiento

El preentrenamiento de un LLM suele aprender a predecir tokens en grandes colecciones de texto y otros datos. El proceso requiere obtener, filtrar, normalizar y mezclar datos, elegir una arquitectura y objetivo, optimizar parámetros y supervisar recursos y fallos. Más datos no garantizan mejores resultados si son irrelevantes, repetidos, dañinos o incompatibles con el uso.

#### Procedencia y preparación

Una colección puede incluir datos con distintos idiomas, formatos y derechos de uso. La deduplicación reduce repeticiones; filtros de calidad o seguridad cambian la distribución y pueden eliminar contenido legítimo. Un registro de procedencia, licencias y transformaciones permite auditar qué se incorporó y corregir problemas.

Antes de tokenizar se normalizan o segmentan los textos según el diseño. Se forman secuencias y lotes; en un modelo causal, cada token suele aprender a predecir el siguiente. Las secuencias de un documento no deben mezclarse de forma que filtren la respuesta objetivo o creen ejemplos engañosos.

#### Cómputo y entrenamiento

Los parámetros se inicializan, se procesan lotes, se calcula la pérdida y se actualizan con un optimizador. Se monitorizan pérdida de entrenamiento y validación, rendimiento, tasa de aprendizaje, memoria, estabilidad numérica y checkpoints. En un entrenamiento grande, almacenamiento, interconexión, consumo energético y tiempo son parte del diseño, no solo el número de GPU.

Un corpus didáctico pequeño permite observar el ciclo, pero no reproducir escala, datos ni calidad de un modelo industrial. Si se aprende durante demasiadas épocas, el modelo puede memorizar muestras y repetirlas sin generalizar.

#### Ejemplo y TODO

Un pequeño conjunto de frases sintéticas puede permitir entrenar un predictor de caracteres o tokens y observar cómo cambia la pérdida. El tamaño reducido facilita la explicación, aunque sus salidas no representan capacidades de un LLM moderno.

> TODO — Corpus de práctica: crear un conjunto reducido con licencia y procedencia documentadas, más ejemplos reservados. Permitirá investigar qué patrones aprende el modelo y qué errores aparecen fuera de muestra.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo reconocerlo o corregirlo |
|---|---|
| Suponer que más datos siempre mejoran el modelo. | Medir calidad y cobertura; revisar duplicados, ruido y licencia. |
| Ignorar el origen del corpus. | Documentar fuente, condiciones de uso y transformaciones. |
| Tratar un experimento diminuto como entrenamiento de un LLM real. | Indicar diferencias de escala, arquitectura, corpus y objetivo. |
| Medir solo pérdida de entrenamiento. | Incluir validación y ejemplos cualitativos con límites declarados. |

#### 💡 Resumen

El preentrenamiento depende tanto de datos y objetivos como del cómputo. La preparación puede cambiar cobertura y sesgos; un experimento didáctico enseña el proceso, no demuestra paridad con modelos grandes.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Tareas, datos y generalización](#11-tareas-datos-etiquetas-y-generalización) | Explica particiones y la interpretación de ejemplos reservados. |
| [Hardware y entrenamiento local](Hardware-y-familias-de-modelos#5-hardware-eficiencia-y-práctica-local) | Analiza límites de memoria y tiempo en la práctica. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Brown et al., “Language Models are Few-Shot Learners”](https://arxiv.org/abs/2005.14165) | Escala, entrenamiento autorregresivo y evaluación de modelos de lenguaje. |
| [Dodge et al., “Documenting Large Webtext Corpora”](https://aclanthology.org/2021.emnlp-main.98/) | Importancia de documentación, filtrado y procedencia de corpus. |

### 4.2. Ajuste posterior y preferencias

Un modelo preentrenado puede continuar con ajuste supervisado, preferencias u otros procedimientos para adaptar respuestas a instrucciones o tareas. La **recuperación aumentada por generación** (RAG) aporta documentos a la inferencia; normalmente no modifica los pesos del modelo. Son mecanismos diferentes y pueden combinarse.

#### Ajuste supervisado

En *supervised fine-tuning* (SFT) se entrenan ejemplos de entrada y respuesta deseada. Puede ajustar todos los parámetros o una parte. Técnicas eficientes, como LoRA, aprenden actualizaciones de menor rango que se integran o aplican junto con los pesos originales. Reducir parámetros entrenables puede ahorrar memoria, pero no elimina requisitos ni garantiza calidad.

#### Preferencias y alineación

Un conjunto de preferencias puede comparar dos respuestas y señalar cuál se prefiere. Hay métodos que entrenan un modelo de recompensa y optimizan la política, y métodos que optimizan directamente preferencias relativas. La calidad depende de quién juzga, cómo se presentan las opciones, qué objetivos se premian y cómo se supervisan efectos secundarios.

Un modelo puede aprender a seguir instrucciones mejor y a la vez perder rendimiento en otra distribución. Los resultados deben evaluarse en capacidades, seguridad y robustez relevantes.

#### RAG no es fine-tuning

RAG suele recuperar fragmentos de una fuente externa, añadirlos al contexto y pedir al modelo que genere con ellos. Cambiar documentos indexados actualiza el conocimiento disponible para esa aplicación sin reentrenar pesos. El método requiere segmentación, búsqueda, permisos, control de citas y evaluación de recuperación. Si recupera un fragmento irrelevante, el modelo puede responder con confianza pero mal.

| Método | Señal o mecanismo | Qué cambia principalmente |
|---|---|---|
| SFT | Respuestas objetivo. | Parámetros del modelo. |
| Preferencias | Comparaciones o recompensas. | Política/parámetros según el método. |
| RAG | Documentos recuperados en cada consulta. | Contexto de inferencia y sistema de recuperación. |

#### Ejemplo y TODO

Si se necesita contestar con una política interna que cambia cada mes, RAG puede recuperar la versión vigente; SFT podría enseñar un formato estable de respuesta. Se deben comparar con una pregunta cuya respuesta figure o no en los documentos.

> TODO — Caso guiado: seguir una consulta por SFT, preferencias y RAG, mostrando entradas y qué componente cambia en cada caso. Ayudará a seleccionar el mecanismo sin mezclarlos.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo reconocerlo o corregirlo |
|---|---|
| Llamar fine-tuning a añadir documentos al prompt. | Verificar si se actualizaron pesos o solo el contexto de inferencia. |
| Suponer que LoRA convierte un modelo pequeño en uno grande. | Tratarlo como método de ajuste eficiente, no como sustituto de capacidad o datos. |
| Decir que preferencias equivalen a verdad. | Revisar quién expresa la preferencia y qué criterio usa. |
| Atribuir a RAG el recuerdo permanente del modelo. | Diferenciar índice externo, contexto de petición y parámetros. |

#### 💡 Resumen

SFT y métodos de preferencias ajustan un modelo; RAG añade evidencia externa durante la inferencia. Cada opción cambia piezas distintas y requiere evaluación propia.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Contexto, archivos y recuperación](Uso-de-IA-y-agentes#23-ventana-de-contexto-frente-a-contexto-gestionado) | Describe cómo una aplicación construye contexto con documentos. |
| [Evaluación durante el desarrollo](#43-evaluación-durante-el-desarrollo) | Define cómo comparar cambios posteriores. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Ouyang et al., “Training language models to follow instructions with human feedback”](https://arxiv.org/abs/2203.02155) | Ajuste supervisado, preferencias y RLHF en InstructGPT. |
| [Hu et al., “LoRA: Low-Rank Adaptation of Large Language Models”](https://arxiv.org/abs/2106.09685) | Adaptación de bajo rango y parámetros entrenables. |
| [Lewis et al., “Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks”](https://arxiv.org/abs/2005.11401) | Combinación de recuperación explícita y generación. |

### 4.3. Evaluación durante el desarrollo

Evaluar significa comprobar una pregunta con un procedimiento que pueda repetirse y cuyos límites sean conocidos. Una cifra aislada no describe todas las tareas ni usuarios. Se combinan métricas, casos cualitativos, baselines y revisión de posibles fugas.

#### Métricas y línea base

La pérdida promedio mide el objetivo de entrenamiento; la exactitud mide fracción de predicciones correctas en una tarea categórica; precisión y recall describen distintos errores; BLEU o ROUGE comparan texto con referencias bajo reglas específicas. Ninguna métrica es universal. Una línea base simple —regla, modelo pequeño o selección al azar pertinente— ayuda a saber si el sistema aporta valor.

#### Reproducibilidad y ejemplos cualitativos

Registrar versión, datos, partición, configuración, semilla cuando aplique, hardware, límites de generación y procedimiento permite interpretar resultados. Prompts y salidas ilustrativos deben seleccionarse con criterio: incluir éxitos y fallos, evitar escoger solo una demostración favorable y proteger datos personales.

Comparaciones justas mantienen los mismos ejemplos y criterios. Si el sistema cambia, se repite el conjunto de pruebas acordado. Para modelos generativos con muestreo, varias ejecuciones pueden revelar variación.

#### Ficha de evaluación

| Campo | Qué registrar |
|---|---|
| Caso | Entrada, objetivo y condición de éxito. |
| Configuración | Modelo, versión, prompt, muestreo y herramientas. |
| Resultado | Respuesta, métricas y evidencia observada. |
| Revisión | Fallo, severidad, intervención y explicación. |
| Límite | Qué casos o población no cubre la prueba. |

> TODO — Recurso: preparar una ficha rellenable de evaluación para las salidas del modelo didáctico. Servirá para llevar resultados al Trabajo Final sin confundir impresión subjetiva con medida.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo reconocerlo o corregirlo |
|---|---|
| Elegir un benchmark que no representa la tarea. | Construir casos cercanos al uso previsto y documentar su población. |
| Reportar una métrica sin baseline ni tamaño de muestra. | Añadir comparación, cantidad de casos e incertidumbre pertinente. |
| Ajustar muchas veces en la prueba final. | Mantener la prueba cerrada o usar un conjunto nuevo para la estimación final. |
| Mostrar solo ejemplos exitosos. | Incluir selección predefinida, errores y contraejemplos. |

#### 💡 Resumen

Una evaluación útil declara la pregunta, casos, métrica, baseline, configuración y límites. Las métricas cuantitativas necesitan contexto y ejemplos de error para orientar decisiones.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Calidad, tiempo y coste](Evaluacion-y-automatizacion#71-comparación-reproducible-de-capacidades) | Extiende la evaluación al sistema agente y sus recursos. |
| [Cómo leer una novedad técnica](Hardware-y-familias-de-modelos#72-cómo-leer-una-novedad-técnica) | Aplica un protocolo crítico a benchmarks publicados. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Hendrycks et al., “Measuring Massive Multitask Language Understanding”](https://arxiv.org/abs/2009.03300) | Diseño y alcance de evaluación multitarea de conocimiento. |
| [Raji et al., “Closing the AI accountability gap”](https://arxiv.org/abs/2001.00973) | Auditoría sistemática y documentación a lo largo del ciclo de vida. |

### 💡 Ideas clave

- Datos y preentrenamiento crean una base estadística; el ajuste posterior adapta conductas a señales específicas.
- RAG cambia el contexto en tiempo de inferencia y no debe confundirse con actualizar pesos.
- La evaluación tiene que representar el uso previsto e informar también sus límites.

---

## ➡️ Continuar

- [Hardware y familias de modelos](Hardware-y-familias-de-modelos) — memoria, inferencia local, enfoques especializados y Trabajo Final.
- [Uso de IA y agentes](Uso-de-IA-y-agentes) — aplicación práctica de modelos, contexto y herramientas.
- [Inicio de esta wiki](Home)
