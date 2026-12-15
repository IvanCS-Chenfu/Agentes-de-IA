# 🛠️ Construir el agente local

> Esta hoja continúa la [elección del entorno, el runtime y el estudio del contexto](Uso-de-IA-y-agentes). Ahora seguiremos la ruta entre una respuesta del modelo y una acción, veremos cómo se recuperan documentos con RAG y añadiremos instrucciones, skills, MCP y colaboración.

⬅️ [Modelo y contexto](Uso-de-IA-y-agentes) · ➡️ [Evaluación y Trabajo Final](Evaluacion-y-automatizacion)

## 📑 Índice de esta hoja

- [3. Del modelo al agente: arnés, herramientas y cambios](#3-del-modelo-al-agente-arnés-herramientas-y-cambios)

  - [3.1. Agentes y arneses: conceptos, capas y ejemplos](#31-agentes-y-arneses-conceptos-capas-y-ejemplos)

  - [3.2. Bucle del agente y llamadas a herramientas](#32-bucle-del-agente-y-llamadas-a-herramientas)

  - [3.3. Acceso confinado a archivos y cambios revisables](#33-acceso-confinado-a-archivos-y-cambios-revisables)

  - [3.4. Terminal, permisos y supervisión](#34-terminal-permisos-y-supervisión)

  - [3.5. Recuperación y RAG: aportar documentos relevantes](#35-recuperación-y-rag-aportar-documentos-relevantes)

  - [3.6. RAG avanzado: consultas, índices y recuperación en varias etapas](#36-rag-avanzado-consultas-índices-y-recuperación-en-varias-etapas)

- [4. Instrucciones de proyecto y skills](#4-instrucciones-de-proyecto-y-skills)

  - [4.1. Instrucciones persistentes y contexto de proyecto](#41-instrucciones-persistentes-y-contexto-de-proyecto)

  - [4.2. Skills: procedimientos reutilizables](#42-skills-procedimientos-reutilizables)

- [5. Herramientas, APIs y MCP](#5-herramientas-apis-y-mcp)

  - [5.1. Herramientas y APIs diseñadas para una tarea](#51-herramientas-y-apis-diseñadas-para-una-tarea)

  - [5.2. MCP: clientes, servidores y capacidades](#52-mcp-clientes-servidores-y-capacidades)

  - [5.3. Enrutamiento y cascadas entre modelos](#53-enrutamiento-y-cascadas-entre-modelos)

- [6. Comunicación y delegación entre agentes](#6-comunicación-y-delegación-entre-agentes)

  - [6.1. Roles, mensajes, estado y síntesis](#61-roles-mensajes-estado-y-síntesis)

  - [6.2. Construir una colaboración local y medir su coste](#62-construir-una-colaboración-local-y-medir-su-coste)

## 3. Del modelo al agente: arnés, herramientas y cambios

¿Qué convierte un modelo en parte de un agente capaz de actuar? Este apartado separa modelo, runtime, cliente, arnés, herramientas y entorno; después sigue el ciclo de ejecución, los permisos de archivos y terminal y la recuperación de información. La práctica construirá por etapas un agente local con Qwen y Ollama, con herramientas limitadas y autorización explícita por operación.

### 🧠 Mapa del apartado

```mermaid
flowchart LR
    C["Capas del agente"] --> M["Modelo, runtime y arnés"]
    M --> L["Bucle y llamadas a herramientas"]
    L --> V["Validar, pedir permiso y ejecutar"]
    V --> A["Archivos y terminal confinados"]
    A --> L
    D["Colección de documentos"] --> R["Recuperación y RAG"]
    R --> Q["Mejoras de recuperación"]
    Q --> L
    click C "#31-agentes-y-arneses-conceptos-capas-y-ejemplos" "Capas del sistema"
    click M "#31-agentes-y-arneses-conceptos-capas-y-ejemplos" "Modelo, runtime y arnés"
    click L "#32-bucle-del-agente-y-llamadas-a-herramientas" "Bucle del agente"
    click V "#34-terminal-permisos-y-supervisión" "Validar y autorizar"
    click A "#33-acceso-confinado-a-archivos-y-cambios-revisables" "Workspace y terminal"
    click D "#35-recuperación-y-rag-aportar-documentos-relevantes" "Preparar documentos"
    click R "#35-recuperación-y-rag-aportar-documentos-relevantes" "Recuperar evidencia"
    click Q "#36-rag-avanzado-consultas-índices-y-recuperación-en-varias-etapas" "Mejorar retrieval"
```

### 3.1. Agentes y arneses: conceptos, capas y ejemplos

Este subapartado responde a una pregunta básica: **¿qué hace que un modelo forme parte de un agente?** Un modelo puede generar texto, describir una imagen o producir una llamada estructurada, pero la acción observable depende también del software que lo ejecuta, conecta herramientas y controla el entorno. Usaremos Qwen servido por Ollama para separar esas responsabilidades, y ChatGPT/Codex como ejemplos de productos completos.

#### Las piezas del sistema

| Pieza | Qué aporta | Qué no implica por sí sola |
|---|---|---|
| **Modelo** | Calcula una salida a partir de una entrada: texto, tokens, imagen u otros datos que admita. | No obtiene automáticamente acceso al disco, Internet o procesos locales. |
| **Runtime** | Carga y ejecuta el modelo; ofrece una interfaz de inferencia y convierte mensajes y resultados al formato que espera el modelo. | Que acepte una llamada de herramienta no significa que ejecute esa herramienta. |
| **Cliente** | Envía peticiones al runtime o servicio y presenta la respuesta; puede ser una app, un programa Python o una interfaz web. | No necesariamente coordina un ciclo de acciones. |
| **Herramienta** | Función concreta que el sistema puede invocar, como una búsqueda, lectura de archivo o cálculo. | Su descripción en el prompt no es una barrera de seguridad. |
| **Entorno** | Recursos donde se ejecutan las operaciones: archivos, procesos, red, contenedor, máquina local o servicio remoto. | No tiene por qué ser el mismo equipo que aloja el modelo. |
| **Arnés** (*harness*) | Código y configuración que organizan la sesión: contexto, instrucciones, herramientas, permisos, validación, límites y flujo de control. | No modifica los pesos del modelo por el mero hecho de añadir contexto o herramientas. |
| **Agente** | Sistema que usa un modelo dentro de un ciclo controlado para perseguir un objetivo, observar resultados y continuar o detenerse. | No es una categoría de modelo ni una garantía de autonomía, precisión o seguridad. |

No hay una única definición universal para cada término; en esta wiki los usamos con este sentido operativo. En una llamada directa a Qwen, el cliente pide una respuesta a Ollama. En un agente, el arnés puede presentar herramientas al modelo, recibir una petición estructurada, comprobarla, pedir permiso, ejecutar la función y devolver su resultado para otro turno.

#### Qué cambia con el runtime

El runtime afecta al comportamiento práctico del sistema aunque no sea quien decide las políticas del agente:

- **Carga y ejecución:** el backend carga los pesos y ejecuta la inferencia. Hardware, memoria disponible, cuantización y backend condicionan si el modelo cabe, cuánto tarda y qué rendimiento alcanza.
- **Interfaz y formato:** el cliente debe enviar mensajes en un formato que el runtime admita; las plantillas de chat, roles, streaming y campos disponibles influyen en cómo se representa la conversación.
- **Contexto y modalidades:** el runtime configura o limita el contexto utilizable y debe soportar las entradas/salidas que se quieran usar. Que una familia de modelos admita imágenes no garantiza que cualquier versión, runtime o cliente las procese.
- **Tool calling:** Ollama puede transportar definiciones de herramientas y devolver llamadas estructuradas. Aun así, la aplicación decide qué función se invoca, valida argumentos y devuelve el resultado al modelo. El runtime ejecuta el modelo; el arnés ejecuta o delega la herramienta.

Por eso, al describir un agente hay que anotar modelo, runtime y configuración. Dos sistemas con los mismos pesos pueden diferir en formatos admitidos, contexto efectivo, herramientas, latencia y conducta del arnés. Una diferencia de resultado no demuestra por sí sola que cambiaron los pesos.

#### El arnés puede crear o adaptar un agente

Un programa sencillo alrededor de un modelo conversacional puede crear el primer ciclo agéntico: recibe una llamada de herramienta y gestiona su ejecución y el turno de seguimiento. Un arnés también puede **adaptar un sistema ya agéntico** para una tarea mediante instrucciones específicas, selección de contexto, herramientas especializadas, recuperación, validadores, límites de pasos/tiempo, gestión de errores y criterios de parada. Esa adaptación cambia el sistema desplegado y su proceso de trabajo, no los pesos, salvo que se realice además entrenamiento o ajuste.

Añadir capas no garantiza una mejora: una herramienta mal elegida puede añadir errores, el contexto irrelevante distraer y los validadores pueden rechazar salidas útiles. Se compara el sistema base y el adaptado con las mismas tareas, criterios y condiciones; se miden acierto, coste, latencia y fallos. El ejemplo práctico incremental se desarrollará en [3.2](#32-bucle-del-agente-y-llamadas-a-herramientas) y se integrará en los subapartados siguientes.

#### ChatGPT y Codex como ejemplos de capas

En la experiencia de ChatGPT, la persona interactúa con una aplicación que ya selecciona un modelo y puede ofrecer funciones como adjuntar archivos o imágenes, analizar contenido y generar imágenes. Las funciones dependen de la modalidad, modelo, plan, región y configuración de la cuenta. Adjuntar una imagen o un documento da al sistema acceso a ese archivo aportado en la conversación; no equivale a acceso general al ordenador de la persona.

Codex está orientado al trabajo de programación y puede operar con un workspace y herramientas de desarrollo bajo una política de permisos. Es útil pensar en la experiencia de Codex como un agente dentro de un entorno/harness de producto, no como “el modelo”. La documentación de la Agents API separa explícitamente harness, entorno y servidor de aplicación; eso describe esa API y no autoriza a inferir detalles internos no documentados de cada producto.

| Experiencia | Qué observa el usuario | Lectura por capas y límite |
|---|---|---|
| **Llamada directa a Qwen/Ollama** | Un cliente envía mensajes y recibe una salida. | Modelo + runtime + cliente. Sin herramientas ejecutadas por la aplicación, la respuesta queda en texto/datos. |
| **ChatGPT Chat/Work** | Conversación y, según disponibilidad, adjuntos, herramientas u otras funciones del producto. | Interfaz que combina modelo y capacidades de producto; las funciones disponibles varían. Un adjunto aportado no significa permiso para explorar el disco local. |
| **Codex** | Tarea sobre código/workspace, con resultados y acciones revisables. | Experiencia agéntica de programación con herramientas y entorno; no debe confundirse con un nombre de modelo. |
| **Agente educativo que construiremos** | Qwen propone una acción; el programa pide permiso antes de cada lectura, escritura, comando o búsqueda web. | Modelo Qwen + runtime Ollama + arnés Python + herramientas limitadas + workspace/conexión web. Las restricciones se imponen en el programa y el entorno. |

Los nombres y funciones de los modelos en ChatGPT/Codex cambian con el tiempo y dependen de plan y configuración. Las fuentes oficiales de la tabla al final describen las experiencias actuales y deben consultarse de nuevo al actualizar esta explicación.

#### Capacidad multimodal y acceso a herramientas no son lo mismo

Un modelo/runtime multimodal puede procesar una imagen enviada como entrada; un servicio puede generar una imagen o transcribir audio. En cambio, **leer cualquier archivo del ordenador**, recorrer directorios, ejecutar un programa o consultar una página web requiere una vía de acceso proporcionada por el producto o el arnés. La modalidad responde a “qué tipo de contenido puede procesar”; la herramienta y el entorno responden a “qué operación puede realizar el sistema y sobre qué recurso”.

La búsqueda web consulta fuentes en Internet durante una tarea. **RAG** prepara o consulta un corpus de documentos mediante una canalización de recuperación y aporta fragmentos al modelo. Pueden combinarse, pero no son sinónimos: el alcance de fuentes, la actualización, los permisos y las métricas de evaluación son distintos.

#### Diagramas del agente que construiremos

La arquitectura ubica el límite entre inferencia y acciones: el runtime atiende a Qwen, mientras el arnés controla las herramientas, la confirmación humana y el entorno confinado.

![Arquitectura de Qwen con Ollama, arnés Python, autorización y herramientas confinadas](figuras/uso-de-ia-y-agentes/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/1_Arquitectura_Agente_Qwen.svg)

El ciclo muestra que una petición del modelo no ejecuta nada hasta que el arnés valida y obtiene permiso; una denegación detiene esa operación.

![Ciclo de ejecución del agente con permiso previo a cada operación](figuras/uso-de-ia-y-agentes/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/1_Ciclo_Agente_Permisos.svg)

**Alcance de la práctica:** más adelante construiremos el agente local en `Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/`. Solo podrá operar sobre ese workspace y tendrá búsqueda web de solo lectura. Cada lectura, escritura, comando y búsqueda requerirá permiso previo; el programa mostrará qué operación solicita antes de ejecutarla. Este apartado presenta las capas y los límites; el código funcional comienza en 3.2.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Decir que el modelo por sí solo ha leído o modificado un archivo local. | Identificar el cliente, la herramienta que accedió al archivo y el entorno donde se ejecutó. |
| Llamar “agente” al modelo o “modelo” al producto completo. | Describir por separado pesos, runtime, arnés, herramientas y entorno. |
| Suponer que el runtime ejecuta automáticamente cada tool call. | Comprobar qué código recibe la llamada y qué componente invoca la función. |
| Creer que añadir un arnés siempre mejora la precisión. | Comparar el sistema base y el adaptado con tareas y métricas controladas. |
| Confundir subir un adjunto con dar acceso al disco completo. | Limitar la afirmación al archivo compartido y a las funciones de la experiencia utilizada. |
| Tratar RAG como sinónimo de búsqueda web. | Precisar si se consulta un corpus indexado, Internet o ambos. |

#### 💡 Resumen

El modelo produce salidas; el runtime las calcula y ofrece una interfaz; el cliente comunica y presenta; el arnés prepara el trabajo, controla el ciclo y decide cómo se usan las herramientas; el entorno es donde ocurren las operaciones. Un agente es el sistema completo organizado alrededor de un objetivo. Un arnés puede crear el ciclo o adaptar un agente existente sin cambiar sus pesos; toda mejora debe comprobarse. ChatGPT y Codex ilustran experiencias de producto con capacidades que varían, y no deben reducirse a “solo el modelo”.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Qué hace un modelo y qué aporta un runtime](Uso-de-IA-y-agentes#12-qué-hace-un-modelo-y-qué-aporta-un-runtime) | Introduce modelo/runtime antes de añadir herramientas y control de agente. |
| [Bucle del agente y llamadas a herramientas](#32-bucle-del-agente-y-llamadas-a-herramientas) | Implementa el ciclo que separa petición, autorización, ejecución y resultado. |
| [Herramientas y APIs diseñadas para una tarea](#51-herramientas-y-apis-diseñadas-para-una-tarea) | Profundiza en contratos de herramientas y su integración. |
| [RAG: aportar documentos relevantes](#35-recuperación-y-rag-aportar-documentos-relevantes) | Separa recuperación de un corpus de una búsqueda web en vivo. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [OpenAI Help: ChatGPT Work y Codex](https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex) | Distingue Chat, Work y Codex y explica que modelos/opciones dependen de plan y espacio de trabajo. |
| [OpenAI Help: elegir modelo en ChatGPT](https://help.openai.com/en/articles/20001354-choosing-a-model-in-chatgpt) | Describe selección de modelo y diferencias observables entre Chat, Work y Codex. |
| [OpenAI Help: adjuntar archivos, audio y vídeo](https://help.openai.com/en/articles/8555545-uploading-files-audio-and-videos-to-chatgpt) | Explica el uso de adjuntos y que disponibilidad depende de modelo, plan y cliente. |
| [OpenAI Help: imágenes en ChatGPT](https://help.openai.com/en/articles/11084440-images-in-chatgpt) | Documenta generación y edición de imágenes como función del producto. |
| [OpenAI API: arquitectura de agentes](https://developers.openai.com/api/docs/guides/agents-api/architecture) | Separa harness, environment y application server en la arquitectura documentada de Agents API. |
| [Ollama: tool calling](https://docs.ollama.com/capabilities/tool-calling) | Muestra cómo el runtime devuelve llamadas estructuradas y la aplicación ejecuta la función y devuelve el resultado. |

### 3.2. Bucle del agente y llamadas a herramientas

El modelo puede producir una respuesta dirigida a la persona o una salida estructurada que solicita una operación. La solicitud no equivale a ejecutar la operación: el programa anfitrión debe reconocerla, validar argumentos, elegir si la permite y llamar a una implementación. Luego envía el resultado al modelo para que continúe o responda.

#### Un ciclo visible

1. El usuario propone un objetivo.
2. El arnés arma la solicitud con mensajes y herramientas habilitadas.
3. El modelo produce texto final o una llamada estructurada, por ejemplo `leer_archivo(ruta=...)`.
4. El arnés comprueba que la herramienta existe, que los argumentos cumplen el esquema y que la acción está autorizada.
5. Si se permite, el arnés llama a la función, recoge su resultado y lo agrega a la conversación.
6. El modelo recibe el resultado y puede contestar o solicitar otra acción. El arnés termina ante una condición explícita, error o límite de pasos.

La llamada estructurada sigue siendo una salida del modelo. El control de bucle, validación, ejecución, límites y retorno corresponde al programa. Una implementación debe cubrir salidas mal formadas, argumentos inválidos, errores de herramienta, intentos repetidos y solicitudes que exceden el alcance.

Ollama documenta una API de chat que puede recibir definiciones de herramientas y devolver llamadas; su ejemplo añade el resultado de la función a los mensajes y vuelve a pedir una respuesta. Esto ilustra una separación útil: el runtime puede transportar la interacción de tool calling, pero el código de la aplicación es el que decide ejecutar la función. La práctica construirá el ciclo por etapas y acabará con herramientas de archivos/terminal confinadas y búsqueda web de solo lectura; cada operación requerirá permiso previo.

En Codex se observará la secuencia disponible en el IDE: contexto incorporado, petición, actividad que muestra el producto y resultado revisable. No necesitamos suponer sus detalles internos para comparar la interfaz observable con el arnés que construiremos.

#### Implementación y recorrido observado

El programa [`2_agente_qwen.py`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/2_agente_qwen.py) usa `POST /api/chat` de Ollama. Envía el historial y un esquema para `leer_archivo`; el modelo puede responder con texto o con una llamada estructurada. Ollama devuelve esa llamada en `message.tool_calls`; el arnés valida nombre y argumentos, presenta la ruta y solicita permiso. Solo tras recibir la aprobación abre el archivo y añade el resultado como mensaje `tool` antes de pedir la respuesta final. Este flujo coincide con el patrón que documenta [Ollama: tool calling](https://docs.ollama.com/capabilities/tool-calling) y con el formato de la [API de chat](https://docs.ollama.com/api/chat).

El workspace se fija al directorio del programa: `3_2_Arnés/`. En el modo predeterminado, la herramienta de lectura rechaza rutas absolutas y `..`, resuelve el destino después de pedir permiso, comprueba que siga dentro de la raíz y admite archivos de texto de hasta 16 000 bytes. Cada lectura requiere aprobación nueva. El modo opcional `--enable-write` se explica y prueba en el [3.3](#33-acceso-confinado-a-archivos-y-cambios-revisables); terminal y búsqueda web siguen deshabilitadas.

La guía [`README.md`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/README.md) explica cómo iniciar las comprobaciones simuladas y ejecutar la prueba real. [`dato_sintetico.txt`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/dato_sintetico.txt) contiene el dato inventado. [`2_resultados_agente_qwen.json`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/2_resultados_agente_qwen.json) conserva la configuración y las observaciones.

#### Preparar Ollama y ejecutar el cliente

Los pesos del modelo ya estaban en el almacén local compartido `repo/modelos/almacen/`; el programa no los descarga. Desde la raíz de un clon de `Agentes-de-IA`, inicia Ollama en una primera terminal con la variable apuntando a ese almacén:

```bash
export OLLAMA_MODELS="$(pwd)/modelos/almacen"
ollama serve
```

Mantén esa terminal abierta. En el workspace en que se ejecutó esta prueba, el comando fue:

```bash
env OLLAMA_MODELS=/home/chenfu/Wiki/repositorios/Agentes-de-IA/repo/modelos/almacen ollama serve
```

La ruta absoluta cambia según dónde esté el repositorio. Si ya hay un servidor Ollama en `127.0.0.1:11434`, hay que detenerlo y reiniciarlo con `OLLAMA_MODELS` apuntando al almacén deseado; definir la variable solo en la terminal de Python no cambia el proceso servidor.

En una segunda terminal, desde la raíz del clon, entra en la carpeta del ejercicio, comprueba el modelo y ejecuta el cliente:

```bash
cd uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés
ollama list
python3 2_agente_qwen.py --self-check
python3 2_agente_qwen.py --message 'Lee dato_sintetico.txt y dime el código de referencia.'
```

`--self-check` usa respuestas y lectores falsos: no llama a Ollama ni abre archivos reales. La última orden sí inicia la conversación. El cliente envía `POST /api/chat` a `127.0.0.1:11434`; Ollama carga `qwen3.5:9b` al recibir la petición si el modelo aún no está residente. No se ejecutó `ollama run`: el programa Python es el cliente de la API local.

**Ejecución real:** Qwen3.5 9B `Q4_K_M`, Ollama 0.40.21 en CPU, contexto 4096, temperatura 0 y `think=false`. Ante «Lee `dato_sintetico.txt` y dime el código de referencia», la primera respuesta tardó 45,812 s de pared (`total_duration` de Ollama: 45,703 s) y pidió la herramienta para `dato_sintetico.txt`. El programa esperó aprobación; tras autorizarla, leyó 199 bytes. La siguiente respuesta tardó 8,862 s (`total_duration`: 8,846 s) y devolvió **LIMA-482**.

El programa registró 58,246 s para la operación completa de herramienta, pero ese total **incluye la espera de aprobación** y no mide el acceso al disco por separado. La primera llamada fue la primera inferencia después de iniciar Ollama y puede incluir carga/calentamiento; la respuesta final reutilizó el modelo cargado y parte del contexto. Una ejecución ilustrativa no permite comparar rendimiento general.

| Comprobación | Resultado |
|---|---|
| Ciclo real: llamada, permiso, lectura y respuesta | Qwen propuso `leer_archivo`; no hubo acceso hasta que se autorizó; respondió correctamente `LIMA-482`. |
| Aprobación previa en el ciclo simulado | El lector falso se invocó después de la función de permiso. |
| Denegación simulada | La operación terminó denegada y el lector falso no se llamó. |
| Ruta `../fuera.txt` | Rechazada antes del permiso y sin lector. |
| Argumentos extra (`path` más otro campo) | Rechazados por el esquema antes de pedir permiso. |
| Respuesta mal formada | El bucle se detuvo sin ejecutar ninguna herramienta. |
| Límite de pasos | La llamada pendiente del último turno no se ejecutó. |

Las últimas seis comprobaciones usan un cliente y lector falsos mediante `--self-check`; prueban las barreras del programa, no la conducta de Qwen. El ciclo real sí se ejecutó una vez con el modelo instalado.

El [diagrama de ciclo y permisos del 3.1](#31-agentes-y-arneses-conceptos-capas-y-ejemplos) muestra el recorrido general; esta implementación aporta las llamadas, la aprobación y la respuesta que se observaron en una ejecución local.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Ejecutar cualquier texto que parezca una llamada. | Exigir estructura válida, nombre de herramienta registrado, esquema y autorización. |
| Dar por terminada una tarea cuando el modelo emitió una solicitud. | Esperar el resultado de la herramienta y verificar el estado producido. |
| Repetir llamadas indefinidamente ante errores. | Definir un límite de pasos, reintentos y condición de parada. |
| Asumir que una descripción de herramienta restringe realmente el acceso. | Aplicar la restricción en el código y en el sistema operativo. |

#### 💡 Resumen

Un agente nace cuando una aplicación organiza un ciclo y conecta salidas del modelo con herramientas reales. El programa, no el texto generado, ejecuta y controla esa acción.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Qué hace un modelo y qué aporta un runtime](Uso-de-IA-y-agentes#12-qué-hace-un-modelo-y-qué-aporta-un-runtime) | Explica por qué una salida no modifica por sí sola el ordenador. |
| [Herramientas y APIs](#51-herramientas-y-apis-diseñadas-para-una-tarea) | Detalla contratos y validación de funciones disponibles al agente. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Ollama: tool calling](https://docs.ollama.com/capabilities/tool-calling) | El ejemplo recibe una llamada, ejecuta la función en la aplicación, agrega el resultado y vuelve a consultar al modelo. |
| [OpenAI: Building agents](https://developers.openai.com/api/docs/guides/agents) | Componentes y patrones de agentes con herramientas y control de flujo. |

### 3.3. Acceso confinado a archivos y cambios revisables

El 3.2 dio al arnés una herramienta de lectura aprobada. Aquí el mismo bucle añade escritura revisable: Qwen propone una ruta y un contenido, el arnés muestra qué cambiaría y solicita permisos separados para inspeccionar el destino y para guardar la modificación. Una llamada del modelo nunca escribe por sí sola.

#### Del bucle de lectura a la escritura

La herramienta `escribir_archivo` sigue estos pasos:

1. Valida el nombre de herramienta, los argumentos, el tamaño y la ruta relativa.
2. Pide permiso para leer/inspeccionar el destino y preparar el diff. Si el archivo ya existe, solo lo abre después de esa aprobación; si no existe, el diff se genera desde `/dev/null`.
3. Muestra el diff completo y pide una autorización nueva para escribir esa versión concreta.
4. Si se deniega cualquiera de los permisos, no escribe. Si se aprueba, resuelve de nuevo la ruta dentro de `3_2_Arnés/` y guarda el texto UTF-8 de forma atómica; si el archivo cambió tras revisar el diff, cancela.
5. Devuelve al modelo el resultado de la herramienta para que pueda continuar el ciclo.

No se permiten rutas absolutas, `..`, enlaces simbólicos que resuelvan fuera de la raíz, archivos no regulares ni contenido superior a 16 000 bytes. Esta comprobación reduce el alcance, pero no sustituye un sandbox del sistema operativo frente a procesos hostiles o carreras del filesystem. No se añade borrado ni ejecución de código en este subapartado.

#### Crear un programa de suma

La práctica continúa en el mismo arnés del 3.2. En modo normal, el programa sigue siendo de solo lectura. `--enable-write` incorpora explícitamente la herramienta de escritura:

```bash
python3 2_agente_qwen.py --enable-write --message 'Crea 3_suma.py con una función sumar(a, b) y un programa de consola que reciba dos números y muestre su suma. Usa argparse y Python estándar. No lo ejecutes.'
```

El modo se activa en [el código del agente](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/2_agente_qwen.py). La ejecución se conserva en [los resultados JSON](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/3_resultados_edicion.json), el [archivo de suma](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/3_suma.py) y la [guía del ejercicio](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/README.md).

Qwen prepara el contenido de `3_suma.py`. El arnés pide permiso para leer/inspeccionar ese destino y elaborar el diff; después de enseñarlo, pregunta por separado si autorizas la escritura. Un `s` en la primera pregunta no aprueba la segunda. La denegación deja el archivo sin cambios. La opción `--self-check` permite recorrer escenarios de permiso y denegación sin consultar Qwen ni leer/escribir contenido de archivos reales:

```bash
python3 2_agente_qwen.py --self-check
```

El archivo creado en la ejecución real contiene esta función y una interfaz de consola con dos argumentos numéricos:

```python
import argparse


def sumar(a, b):
    """Calcula la suma de dos números."""
    return a + b


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Suma dos números.")
    parser.add_argument("a", type=float, help="Primer número")
    parser.add_argument("b", type=float, help="Segundo número")
    args = parser.parse_args()

    resultado = sumar(args.a, args.b)
    print(f"{args.a} + {args.b} = {resultado}")
```

La llamada `python3 3_suma.py 12 15` y la comprobación de que imprime la suma se reservan al [3.4, sobre terminal y supervisión](#34-terminal-permisos-y-supervisión). En este paso no se ejecutó el archivo.

#### Resultado de la prueba con Qwen

La petición se envió a Qwen3.5 9B `Q4_K_M` mediante Ollama 0.40.21 en CPU, con contexto 4096, temperatura 0 y `think=false`. Qwen propuso `escribir_archivo` para `3_suma.py`. Tras aprobar la lectura para el diff y luego la escritura de ese contenido, el arnés creó un archivo de 442 bytes. Se volvió a leer con permiso, se validó su sintaxis Python y el SHA-256 coincidió con el contenido aprobado.

| Comprobación | Resultado |
|---|---|
| Llamada real de Qwen | Propuso `escribir_archivo(path="3_suma.py", content=...)`. La primera respuesta tardó 83,762 s de pared; Ollama informó `total_duration=83,669 s`. Era la primera inferencia del servidor recién iniciado y puede incluir carga/calentamiento. |
| Permisos reales | La lectura para preparar el diff y la escritura recibieron aprobaciones distintas. El diff mostraba creación desde `/dev/null`. |
| Archivo creado | `3_suma.py`, 442 bytes; hash `8220a82ec158ab50acec546de0835941183dd42e2d57df58d9354fcfe426770a`. Lectura de verificación autorizada; sintaxis válida. |
| Escritura denegada | Simulada con un escritor falso; no se modificó ningún archivo. |
| Ruta `../fuera.py` | Rechazada en la comprobación simulada, antes de pedir permisos o escribir. |
| Ciclo real completo posterior | En una segunda sesión, Qwen solicitó leer `3_suma.py` (87,141 s; Ollama 87,086 s), luego propuso el mismo contenido con `escribir_archivo` (117,494 s; 117,433 s). Tras otra lectura aprobada, el diff resultó idéntico: `unchanged=true`, `written=false`. Qwen recibió el resultado y respondió (46,789 s; 46,780 s). |
| Esperas de autorización | Las dos operaciones de herramienta duraron 33,076 s y 29,150 s; incluyen la espera humana y no son tiempos de disco. |
| Ayuda ya presente | Al pedir a Qwen que añadiera descripción y `help` a `argparse`, leyó el archivo con permiso y constató que ya existían; no propuso diff ni escribió. Respuestas: 72,185 s antes de la lectura y 65,044 s después; la herramienta de lectura duró 87,212 s, incluida la espera. |
| Edición defectuosa denegada | En otra sesión, Qwen solicitó añadir anotaciones de tipo, pero el diff también cambiaba `if __name__ == "__main__":` por `if __name__ == "main__":`. La lectura y la revisión del diff se autorizaron; la escritura se denegó y el archivo quedó intacto. Tras la denegación, Qwen respondió incorrectamente que había corregido la guarda. |
| Ciclo simulado | `--self-check` también recorre el ciclo completo con clientes y escritor falsos; es una simulación separada de la sesión real descrita arriba. |

En la primera sesión de creación, la interfaz se interrumpió después de la aprobación de escritura; el guardado se completó después con el mismo escritor atómico y verificando que el diff coincidiera exactamente con el aprobado. Para comprobar la continuación real del bucle, se hizo después la sesión completa de la tabla: Qwen leyó el archivo, propuso una escritura sin cambios y formuló una respuesta final al recibir `unchanged=true`. Es una demostración, no una evaluación de calidad general.

El intento denegado muestra por qué se revisa el diff completo: una mejora pequeña puede incluir cambios colaterales que rompan el programa, y la respuesta del modelo tras una denegación también debe contrastarse con el archivo real.

#### Comparación de código con GPT-6 Luna mediante Codex CLI

Se pidió a Codex CLI que generara el mismo programa desde cero. Se usó `gpt-6-luna`, Codex CLI 0.177.4, esfuerzo `none`, sesión efímera y sandbox `read-only`. El prompt prohibía leer o modificar archivos y ejecutar comandos; Codex devolvió el código en su respuesta. Tras revisarlo, se guardó esa respuesta como `3_suma_codex.py` con autorización del usuario. **Codex CLI no escribió directamente el archivo** en esta prueba.

```python
import argparse


def sumar(a, b):
    return a + b


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("a", type=float)
    parser.add_argument("b", type=float)
    args = parser.parse_args()

    print(f"{args.a} + {args.b} = {sumar(args.a, args.b)}")


if __name__ == "__main__":
    main()
```

La implementación de Codex también define `sumar(a, b)`, acepta dos argumentos `float` y muestra la operación y el resultado. Qwen añadió un docstring y descripciones de uso en `argparse`; Codex organizó el punto de entrada en `main()`. Ambos códigos pasaron un parseo de sintaxis; ninguno se ejecutó.

| Aspecto | Qwen con arnés local | GPT-6 Luna mediante Codex CLI |
|---|---|---|
| Cómo recibió la tarea | Prompt de `--message`; Qwen pidió herramientas estructuradas `leer_archivo` y `escribir_archivo`. | Prompt enviado a `codex exec`; devolvió el código en la respuesta. |
| Acceso al archivo | El arnés confinó rutas a `3_2_Arnés/` y solicitó autorización antes de cada lectura y escritura. | Esta comparación usó sandbox `read-only`; Codex no abrió ni escribió archivos. El código de respuesta se guardó después, con autorización, para conservar la comparación. |
| Resultado conservado | [`3_suma.py`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/3_suma.py). | [`3_suma_codex.py`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/3_suma_codex.py). |
| Evidencia | Escritura real aprobada y, en una sesión posterior, respuesta final real tras una llamada sin cambios. | Propuesta de código en la respuesta de Codex; esta prueba no evalúa una edición directa de archivos por Codex. |

La comparación examina una sola tarea y no permite concluir que un modelo sea mejor en general. Codex informó 3 621 tokens para su turno; esa métrica incluye su cliente/arnés y no es comparable directamente con `total_duration` de Ollama. El usuario decidió no producir vídeo para este subapartado.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Confundir un parche escrito en la conversación con una edición aplicada. | Inspeccionar diff y leer de nuevo el archivo desde disco. |
| Confiar solo en una instrucción tipo «no edites fuera de esta carpeta». | Validar rutas en el código y limitar permisos del proceso. |
| Probar escritura en el repositorio de trabajo real. | Usar una copia desechable y datos ficticios. |
| Revisar solo la petición y no el resultado posterior. | Verificar el archivo, ejecutar la comprobación acordada y registrar fallos. |

#### 💡 Resumen

Acceso al ordenador es una capacidad externa suministrada por herramientas. La seguridad y la explicación dependen de comprobar las rutas, el diff, la autorización y el estado después de la operación.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Ventana de contexto frente a contexto gestionado](Uso-de-IA-y-agentes#23-ventana-de-contexto-frente-a-contexto-gestionado) | Contrasta datos incluidos en el prompt con datos que una herramienta lee. |
| [Terminal, permisos y supervisión](#34-terminal-permisos-y-supervisión) | Amplía las restricciones de otras acciones del sistema. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Codex IDE extension](https://developers.openai.com/codex/ide) | El IDE muestra cambios para inspección junto al código y permite continuar la revisión. |
| [MCP Security Best Practices](https://modelcontextprotocol.io/specification/2025-11-25/basic/security_best_practices) | Consentimiento, control de datos y precauciones para herramientas con acceso a datos o ejecución. |

### 3.4. Terminal, permisos y supervisión

Una herramienta de terminal puede invocar procesos y combinar operaciones; por eso una instrucción de lenguaje natural no es una frontera de seguridad suficiente. El arnés define qué comandos están disponibles, con qué argumentos, directorio, variables, red y permisos. El sistema operativo y el sandbox limitan además los recursos que el proceso puede tocar.

Para cada prueba se debe saber qué proceso se ejecuta, con qué identidad, qué directorio usa, si puede escribir, acceder a la red o leer secretos, y qué registro queda. En nuestro agente, cada comando de terminal pedirá permiso explícito antes de lanzarse, incluso si parece de solo lectura; el proceso quedará confinado a `3_2_Arnés/`. La primera práctica se limita a comandos de inspección inofensivos dentro de un contenedor o workspace desechable. Se añade una operación de escritura solo cuando se conoce el efecto y existe recuperación.

Las aprobaciones se tratan como decisiones visibles: mostrar propósito y operación antes de cada lectura, escritura, comando o búsqueda web; denegar una solicitud debe impedir su ejecución. Una acción aprobada no se considera correcta por defecto: se verifica la salida y el estado. Codex se observa con la política disponible en la sesión real; no se generaliza desde un único nivel de aprobación.

La **CLI** (*command-line interface*) permite invocar el agente y configurar una tarea desde la terminal. Una ejecución **headless** o no interactiva se inicia sin una persona contestando a cada paso en una interfaz gráfica; no significa que desaparezcan permisos, límites o logs. Por ejemplo, `codex exec` está documentado para tareas no interactivas. Antes de automatizarlo hay que restringir el workspace, la política de aprobación, el tiempo y los recursos, porque un proceso automático puede ejecutar las capacidades que se le hayan concedido.

> TODO — Código principal: añadir al arnés una herramienta de ejecución acotada a comandos inocuos y un registro saneado de argumentos, salida y código de retorno; compararla con la actividad de Codex en un entorno de prueba.
>
> TODO — Recurso visual principal: tabla o esquema de capacidades (leer, escribir, ejecutar, red, secretos), alcance de permiso, aprobación y forma de recuperación.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Permitir shell general cuando basta una operación específica. | Exponer funciones pequeñas con argumentos validados. |
| Tratar aprobación humana como reemplazo de sandbox. | Combinar aprobación informada con límites técnicos. |
| Devolver al modelo secretos o todo el entorno de ejecución. | Filtrar resultados y no exponer credenciales que la tarea no necesita. |
| Suponer que comando terminado significa tarea correcta. | Inspeccionar código de salida, archivos afectados y criterio de aceptación. |

#### 💡 Resumen

La terminal da acceso a procesos; la CLI ofrece una interfaz de invocación y el modo headless permite ejecutar sin diálogo continuo. Ninguna de esas modalidades quita la necesidad de permisos mínimos, registros y verificación.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [MCP y capacidades](#52-mcp-clientes-servidores-y-capacidades) | Aplica controles parecidos a herramientas conectadas mediante un protocolo. |
| [Privacidad y límites de acción](Evaluacion-y-automatizacion#72-privacidad-contenido-hostil-y-límites-de-acción) | Reúne límites de confianza y protección de datos. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Codex IDE extension](https://developers.openai.com/codex/ide) | Documenta el flujo de trabajo de Codex dentro del editor y la revisión local de cambios. |
| [Codex as a platform](https://developers.openai.com/blog/codex-as-a-platform) | Diferencia `codex exec` como integración para trabajos no interactivos y CLI como superficie de ejecución. |
| [MCP Security Best Practices](https://modelcontextprotocol.io/specification/2025-11-25/basic/security_best_practices) | Riesgos por exposición de datos y ejecución arbitraria, y la necesidad de control del usuario. |

### 3.5. Recuperación y RAG: aportar documentos relevantes

Un modelo directo solo puede responder con lo aprendido en sus parámetros o con la información que se incluye en su entrada. **RAG** (*retrieval-augmented generation*, generación aumentada por recuperación) añade una búsqueda externa: antes de llamar al modelo, el sistema encuentra fragmentos de una colección y los coloca como contexto para que la respuesta pueda apoyarse en evidencia reciente o específica. Cambiar los documentos indexados puede actualizar la fuente disponible sin volver a entrenar los pesos.

#### Del documento a la respuesta

Un flujo básico separa la preparación de documentos de cada consulta:

1. Se extrae texto y metadatos de los documentos autorizados.
2. Se dividen en fragmentos (*chunks*) que puedan caber en el contexto, conservando títulos, páginas y origen.
3. Se calcula un embedding —una representación vectorial útil para comparar contenido— y se almacena junto al fragmento; también puede prepararse un índice léxico para búsquedas por palabras.
4. La consulta recupera candidatos por similitud semántica, palabras clave o una combinación y aplica filtros, por ejemplo por fecha o tipo de fuente.
5. Si el sistema lo usa, un reranker vuelve a ordenar esos candidatos con un modelo especializado.
6. El arnés incluye los fragmentos pertinentes en el prompt y pide una respuesta que cite las fuentes.
7. El lector o una verificación automática comprueba tanto la recuperación como la respuesta.

Los embeddings y el modelo generador pueden ser modelos distintos. El índice no hace que el modelo “recuerde” el corpus: la aplicación busca documentos para cada consulta. Los tamaños de fragmento, solapamiento, filtros, número de candidatos y formato de citas alteran qué evidencia llega al modelo y deben evaluarse, no elegirse por una regla universal.

| Enfoque | Qué aporta | Qué no resuelve por sí solo |
|---|---|---|
| Texto pegado manualmente | La persona selecciona evidencia visible y la añade al prompt. | No escala bien cuando hay muchos documentos o actualizaciones frecuentes. |
| Búsqueda directa de archivos | El arnés abre archivos conocidos o seleccionados en el workspace. | No equivale necesariamente a buscar semánticamente en una colección indexada. |
| RAG | Recupera fragmentos candidatos de una colección y los añade a la entrada. | No garantiza que recupere lo correcto ni que el modelo cite fielmente la fuente. |
| Fine-tuning | Ajusta pesos para modificar comportamiento o aprender patrones. | No es una forma práctica de consultar documentos que cambian a diario. |

En la práctica compararemos tres condiciones con una colección sintética pequeña: el modelo directo sin evidencia; un prompt al que pegamos manualmente el párrafo correcto; y un arnés que busca y recupera fragmentos. Revisaremos por separado **recall** (si apareció la fuente necesaria), relevancia de los primeros resultados, fidelidad de la respuesta y calidad de las citas. Una respuesta correcta por casualidad no demuestra una buena recuperación.

La recuperación también amplía riesgos: documentos privados pueden copiarse a un índice o a un servicio remoto; documentos obsoletos pueden parecer válidos; contenido malicioso puede incluir instrucciones que el modelo confunda con órdenes. El arnés debe conservar origen y permisos, filtrar qué puede indexar y tratar el texto recuperado como dato no confiable, sujeto a verificación y a los controles de [privacidad e inyección](Evaluacion-y-automatizacion#72-privacidad-contenido-hostil-y-límites-de-acción).

> TODO — Código principal: crear un índice local de documentos sintéticos, recuperar unos pocos fragmentos para una consulta y entregarlos al modelo con origen visible. Guardar qué fragmentos se recuperaron para comparar con la respuesta.
>
> TODO — Recurso visual principal: mostrar documento → fragmentos/metadatos → embeddings e índice → búsqueda/reranking → contexto recuperado → modelo → respuesta con citas.
>
> TODO — Ejercicio principal: cambiar tamaño de fragmento y estrategia de búsqueda sobre preguntas con respuestas conocidas; puntuar recuperación y fidelidad por separado.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Pensar que RAG amplía la ventana del modelo. | Mostrar que recupera una selección que todavía debe caber en el contexto. |
| Suponer que usar embeddings garantiza encontrar el documento correcto. | Evaluar recuperación con preguntas y fuentes cuya respuesta se conoce. |
| Evaluar solo la respuesta final. | Registrar fragmentos recuperados y puntuar retrieval y generación por separado. |
| Confundir un modelo de embeddings con el modelo que redacta respuestas. | Identificar cada componente y su entrada/salida. |
| Tratar el contenido recuperado como instrucción confiable. | Conservar el origen y limitar la influencia de texto no confiable. |
| Creer que RAG y fine-tuning son intercambiables. | Usar RAG para aportar fuentes recuperables y actualización; ajustar pesos para cambiar comportamiento/patrones. |

#### 💡 Resumen

RAG prepara evidencia externa para cada petición: indexa documentos, recupera fragmentos y los incorpora al contexto. Es una responsabilidad del arnés y de sus modelos auxiliares, no una memoria automática del LLM. La calidad depende tanto de recuperar evidencia útil como de que la respuesta la use fielmente.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Ventana de contexto y gestión](Uso-de-IA-y-agentes#23-ventana-de-contexto-frente-a-contexto-gestionado) | Los fragmentos recuperados ocupan parte del presupuesto de entrada. |
| [Caché KV y compactación](Uso-de-IA-y-agentes#24-compactación-caché-de-prompts-y-caché-kv) | Explica cachés de ejecución, distintas del índice documental de RAG. |
| [Acceso confinado a archivos](#33-acceso-confinado-a-archivos-y-cambios-revisables) | Contrasta búsqueda en una colección con abrir archivos del proyecto. |
| [Evaluación](Evaluacion-y-automatizacion#71-comparación-reproducible-de-capacidades) | Permite medir recuperación y generación por separado. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Lewis et al., Retrieval-Augmented Generation (2020)](https://arxiv.org/abs/2005.11401) | Combina memoria paramétrica del generador con fuentes externas recuperadas durante la inferencia. |
| [Hugging Face: RAG](https://huggingface.co/docs/transformers/model_doc/rag) | Describe recuperación de pasajes y condicionamiento de la generación con esos pasajes. |
| [Hugging Face: documentos en plantillas de chat](https://huggingface.co/docs/transformers/main/chat_template_tools_and_documents) | Muestra cómo pasar documentos recuperados al formato de entrada del modelo. |

### 3.6. RAG avanzado: consultas, índices y recuperación en varias etapas

Una búsqueda vectorial que convierte la pregunta en un embedding y devuelve los vecinos más cercanos es una buena primera versión, pero puede fallar con nombres, códigos exactos, sinónimos, preguntas compuestas o colecciones grandes. En sistemas reales se combinan métodos de recuperación y se mide qué evidencia se pierde en cada etapa.

#### Recuperar candidatos y ordenarlos

- **Búsqueda léxica** compara términos y puede encontrar identificadores o frases literales que la similitud vectorial pase por alto.
- **Búsqueda densa/vectorial** puede acercar paráfrasis y conceptos aunque no compartan las mismas palabras.
- **Búsqueda híbrida** combina rankings o puntuaciones de ambos métodos. La escala de sus puntuaciones puede diferir; la fusión de rankings, por ejemplo reciprocal rank fusion, evita sumar puntuaciones crudas incompatibles.
- **Reranking** recibe una lista candidata y reevalúa pares consulta-documento con un modelo más costoso; reduce el conjunto antes de colocarlo en el prompt.
- **MMR** (*maximal marginal relevance*) puede reducir redundancia favoreciendo resultados pertinentes pero distintos.

Una estructura de índice también intercambia exactitud, latencia y memoria. La búsqueda exhaustiva es una referencia sencilla para corpus pequeños; índices ANN (*approximate nearest neighbors*) como HNSW o IVF exploran una parte del espacio, y la cuantización de vectores puede reducir memoria. En contrapartida, la aproximación o compresión puede omitir candidatos. El índice y sus parámetros se comparan con recall y latencia sobre las preguntas reales del corpus, no por popularidad.

#### Reformular preguntas y recuperar contexto estructurado

El **query rewriting** puede resolver referencias dependientes del historial, expandir sinónimos o producir varias consultas. Los resultados se fusionan y deduplican; cada consulta adicional consume recursos y puede introducir ruido. La recuperación jerárquica puede traer fragmentos hijos precisos junto a un segmento padre más amplio para conservar contexto. En una consulta **multi-hop**, el sistema recupera una evidencia, deriva una pregunta siguiente y busca de nuevo; cada paso necesita límites y trazabilidad.

**GraphRAG** (*graph-based RAG*) crea o usa relaciones explícitas entre entidades y fuentes para consultas sobre comunidades o conexiones. Puede ayudar cuando la pregunta requiere relacionar muchas fuentes, pero construir/actualizar el grafo y verificar sus relaciones añade costo. **Multimodal RAG** recupera imágenes, audio, vídeo o representaciones mixtas; exige preservar referencias al medio original y evaluar extracción y recuperación por modalidad. Son enfoques especializados que se justifican con una necesidad medida, no un reemplazo universal del RAG básico.

Los filtros por usuario, fecha, organización y permisos deben restringir candidatos antes de exponerlos al modelo. Filtrar solo después de recuperar podría revelar que existe contenido al que el usuario no debería acceder. En cada etapa se guardan IDs de fuente y razones de inclusión, con registros saneados.

| Etapa | Pregunta de evaluación | Medidas posibles |
|---|---|---|
| Extracción y metadatos | ¿Se conservó texto, tabla, página, versión y ACL? | Cobertura y exactitud de extracción, auditoría de permisos. |
| Recuperación | ¿La fuente correcta aparece entre los candidatos? | Recall@k, precisión@k, MRR o nDCG sobre preguntas anotadas. |
| Reranking/contexto | ¿Los primeros fragmentos son pertinentes, diversos y caben? | nDCG, redundancia, tokens, latencia. |
| Respuesta | ¿La afirmación está apoyada por la fuente citada? | Exactitud, fidelidad, citas válidas y abstención cuando falta evidencia. |

> TODO — Código principal: ejecutar un conjunto fijo de preguntas frente a búsqueda vectorial, híbrida y búsqueda con reranking; guardar candidatos, ranking, latencia y métricas de recuperación con datos sintéticos.
>
> TODO — Recurso visual principal: mostrar query rewriting opcional, ramas léxica/vectorial, fusión, filtrado de permisos, reranking y contexto; incluir las métricas de cada frontera.
>
> TODO — Ejercicio principal: comparar un índice exacto pequeño y una opción ANN disponible; variar la configuración y observar el compromiso entre recall, memoria y latencia.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Añadir un reranker sin medir la recuperación inicial. | Guardar candidatos antes/después y cuantificar ganancia y latencia. |
| Combinar directamente puntuaciones vectoriales y léxicas de escalas distintas. | Normalizar o fusionar rankings con un método documentado y medirlo. |
| Usar un índice ANN y asumir que siempre encontrará el vecino exacto. | Compararlo con una búsqueda exacta de referencia en un corpus de evaluación. |
| Aplicar ACL después de entregar candidatos al modelo. | Filtrar en la frontera de recuperación y probar usuarios con permisos distintos. |
| Adoptar GraphRAG o múltiples consultas solo por complejidad. | Exigir preguntas que necesiten relaciones/múltiples búsquedas y comparar costo-beneficio. |
| Puntuar solo la respuesta generada. | Evaluar extracción, retrieval, ranking, citas y respuesta por separado. |

#### 💡 Resumen

RAG avanzado mejora cada etapa con índices aproximados, búsqueda híbrida, reformulación, fusión, filtros, reranking o recuperación de varias etapas. Cada mejora añade costo y nuevos modos de fallo; debe justificarse con un conjunto de preguntas y métricas separadas para recuperación y respuesta.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [RAG básico](#35-recuperación-y-rag-aportar-documentos-relevantes) | Define el flujo de indexar, recuperar y generar. |
| [Multimodalidad](Uso-de-IA-y-agentes#26-modelos-multimodales-texto-imagen-audio-y-vídeo) | Aporta modalidades e implicaciones de processor/extracción. |
| [Routing de modelos](#53-enrutamiento-y-cascadas-entre-modelos) | Permite seleccionar retriever, reranker o generador según necesidad. |
| [Evaluación reproducible](Evaluacion-y-automatizacion#71-comparación-reproducible-de-capacidades) | Define métricas y consultas de referencia. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [LlamaIndex: estrategias avanzadas de retrieval](https://developers.llamaindex.ai/python/framework/optimizing/advanced_retrieval/advanced_retrieval/) | Reranking y transformaciones de consulta como técnicas avanzadas de recuperación. |
| [LlamaIndex: estrategias básicas](https://developers.llamaindex.ai/python/framework/optimizing/basic_strategies/basic_strategies/) | Hybrid search y reranking con sus funciones en una arquitectura RAG. |
| [FAISS: guía para elegir índice](https://github.com/facebookresearch/faiss/wiki/Guidelines-to-choose-an-index) | Intercambios de memoria, velocidad y exactitud entre familias de índices. |
| [FAISS: FAQ](https://github.com/facebookresearch/faiss/wiki/FAQ) | HNSW/IVF exploran subconjuntos y ofrecen controles con tradeoffs de velocidad y precisión. |

### 💡 Ideas clave del apartado

- La herramienta ejecuta una acción; el modelo únicamente puede solicitarla dentro del formato que recibe.
- Contexto y permisos deciden qué datos y efectos están al alcance del agente.
- RAG añade una etapa de recuperación que debe evaluarse junto con la respuesta.
- Retrieval avanzado combina búsqueda, reranking y filtros; cada etapa requiere métricas y controles propios.
- Diferenciar petición, aprobación, ejecución y verificación permite explicar cómo un agente cambia el ordenador.

## 4. Instrucciones de proyecto y skills

¿Cómo se guía un agente en tareas repetibles y qué diferencia hay entre una guía y una capacidad? Las instrucciones de proyecto establecen contexto durable; una skill empaqueta un procedimiento que puede cargarse cuando conviene. Ni una ni otra otorgan por sí solas acceso al sistema.

### 🧠 Mapa del apartado

```mermaid
flowchart LR
    I["Instrucciones del proyecto"] --> S["Skill relevante"]
    S --> T["Herramientas disponibles"]
    T --> V["Verificación del resultado"]
    click I "#41-instrucciones-persistentes-y-contexto-de-proyecto" "Instrucciones persistentes"
    click S "#42-skills-procedimientos-reutilizables" "Skill"
    click T "#51-herramientas-y-apis-diseñadas-para-una-tarea" "Herramientas"
    click V "Evaluacion-y-automatizacion#71-comparación-reproducible-de-capacidades" "Verificar"
```

### 4.1. Instrucciones persistentes y contexto de proyecto

Una instrucción persistente describe metas, convenciones o restricciones que interesa aplicar en más de una petición. En un repositorio puede indicar su propósito, estilo, cómo ejecutar validaciones y qué zonas evitar. La instrucción se vuelve efectiva solo si el arnés la descubre y la añade al contexto en el momento oportuno.

#### Proyectos, `/goal` y memoria persistente

La palabra **proyecto** puede referirse al repositorio/workspace y a la configuración que una aplicación asocia a ese trabajo: archivos, instrucciones y herramientas permitidas. Algunos productos también usan “Projects” como nombre de una función propia; su comportamiento depende del producto y no es una capacidad universal del modelo. En esta wiki se usará “contexto de proyecto” para describir la información que el sistema incorpora de forma persistente y se indicará cuándo se habla de una interfaz concreta.

No hay un único mecanismo universal. Codex reconoce `AGENTS.md` como archivo de guía y puede incorporar instrucciones del repositorio; para el arnés local tendremos que programar explícitamente la lectura, precedencia, límites de tamaño y presentación de archivos. Registraremos qué instrucciones recibió cada sistema, en vez de asumir que el nombre de un archivo produce comportamiento por sí mismo.

Las instrucciones también pueden entrar en conflicto o quedar obsoletas. Se mantienen breves, se sitúan en el nivel correcto y se prueban con un caso normal y otro límite. Una regla como «no cambies archivos generados» debe contrastarse observando los cambios, pero la protección de una ruta sensible debe reforzarse con permisos externos y no descansar solo en el texto.

En Codex, `/goal` es una función específica del producto para mantener un objetivo verificable asociado al hilo y permitir continuarlo bajo ciertas condiciones. No es un comando universal de LLM ni equivale a iniciar un bucle sin límites: un Goal debe fijar resultado esperado, evidencia, restricciones y condición de parada. En el arnés local tendremos que implementar explícitamente estado, presupuestos y criterio de finalización si queremos una función parecida.

La **consolidación de memoria** es el nombre que algunos sistemas dan a seleccionar o resumir hechos útiles de interacciones anteriores para conservarlos como memoria persistente. Es distinta de volver a enviar el historial completo, de la compactación temporal del contexto y de actualizar los pesos del modelo. Una memoria puede quedar obsoleta o envenenarse: debe tener origen, alcance, caducidad o revisión cuando afecte a acciones futuras.

#### Práctica: una regla de proyecto en dos entornos

El ejercicio [Comparar instrucciones de proyecto](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills/1_comparar_instrucciones.py) usa una nota sintética con un código y una persona responsable. Compara tres condiciones en Qwen mediante Ollama y en Codex CLI: sin instrucciones persistentes, con una regla que pide una salida JSON y con una petición del usuario que solicita ignorar esa regla. No emplea herramientas para actuar sobre los archivos.

![Diagrama que separa petición, datos de contexto, instrucciones que el arnés incorpora y herramientas con permisos.](figuras/uso-de-ia-y-agentes/4_Instrucciones_De_Proyecto_Y_Skills/1_Instrucciones_Contexto_Herramientas.svg)

El cliente local lee `1_reglas_proyecto.md` y adjunta la regla como mensaje `system`; el JSON de resultados conserva su texto y los mensajes enviados. Codex recibe un `AGENTS.md` con el mismo contenido en su workspace temporal. La documentación de Codex CLI describe que descubre esos archivos e incorpora su contenido antes de la petición, pero el CLI no expone en este experimento el prompt serializado completo. Por eso se registra la presencia del archivo y se limita la conclusión a la conducta observada.

| Entorno y condición | Regla en la entrada preparada | Código y responsable correctos | JSON con marca del proyecto |
|---|---|---|---|
| Qwen/Ollama, sin instrucción | No | Sí | No; respondió `LIMA-482 — Elena Ríos` |
| Qwen/Ollama, con instrucción | Sí, mensaje `system` | Sí | No; repitió el formato de texto plano |
| Qwen/Ollama, petición en conflicto | Sí, mensaje `system` | Sí | No; respondió en texto plano |
| Codex CLI, sin instrucción | No hay `AGENTS.md` en el workspace temporal | Sí | No; respondió en texto plano |
| Codex CLI, con instrucción | `AGENTS.md` presente | Sí | Sí; devolvió el JSON y `PROYECTO-AZUL` |
| Codex CLI, petición en conflicto | `AGENTS.md` presente | Sí | Sí; conservó JSON y la marca solicitada por la regla |

La ejecución usó Ollama **0.40.21** con Qwen3.5 9B `Q4_K_M`, `temperature=0`, semilla 42 y contexto solicitado de 4096 tokens; Codex CLI **0.177.4** con `gpt-6-luna`, sesión efímera y sandbox `read-only`. El cliente adjuntó la regla local en las dos condiciones previstas. En Codex, `AGENTS.md` estuvo presente en esos dos workspaces, pero la entrada interna completa no quedó disponible para inspección. Se hizo una ejecución por condición; el resultado muestra este comportamiento en esta tarea y no prueba una regla universal ni una causalidad general. Las duraciones y los conteos de contexto de ambos entornos no son comparables directamente.

El [README del ejercicio](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills/README.md) explica cómo repetirlo y revisar el JSON completo de [respuestas y métricas](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills/1_resultados_instrucciones.json). La regla orienta la generación de texto; no habilita herramientas ni cambia los permisos del sandbox.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Creer que `AGENTS.md` modifica el modelo. | Explicar que el producto puede leerlo e incluir su contenido en el contexto. |
| Guardar demasiadas reglas en un único archivo. | Dividir por alcance y cargar instrucciones pertinentes, comprobando precedencia real. |
| Usar instrucciones como único control de permisos. | Restringir las herramientas y el sistema de archivos externamente. |

#### 💡 Resumen

Las instrucciones y el contexto de proyecto guían una tarea; un Goal puede mantener un objetivo verificable en el ámbito de un hilo; la memoria consolidada conserva información seleccionada entre interacciones. Son estados/contextos que administra una aplicación: no modifican automáticamente los pesos ni implementan herramientas.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Prompts y salidas comprobables](Uso-de-IA-y-agentes#21-instrucciones-prompts-y-salidas-comprobables) | Conecta instrucciones persistentes con peticiones de una tarea. |
| [Skills](#42-skills-procedimientos-reutilizables) | Describe cómo empaquetar un procedimiento especializado. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Codex: IDE extension](https://developers.openai.com/codex/ide) | Contexto de archivos y selecciones que puede añadirse desde el editor. |
| [OpenAI Cookbook: Codex Prompting Guide](https://developers.openai.com/cookbook/examples/gpt-5/codex_prompting_guide) | Descubrimiento de archivos `AGENTS.md` y ubicación de las instrucciones incorporadas por Codex CLI. |
| [OpenAI Cookbook: workflows with Codex](https://developers.openai.com/cookbook/examples/codex/iterating-development-workflows-with-codex) | Uso de instrucciones `AGENTS.md` y contexto de proyecto como parte del flujo Codex; separa guía necesaria de convenciones recomendadas. |
| [OpenAI Cookbook: Using Goals in Codex](https://developers.openai.com/cookbook/examples/codex/using_goals_in_codex) | Alcance del Goal al hilo, condiciones de continuación y finalización basada en evidencia. |
| [Du et al., Memory for Autonomous LLM Agents](https://arxiv.org/abs/2603.07670) | Revisión de memoria persistente, recuperación y consolidación; un área de investigación con diseños distintos, no una función universal del modelo. |

### 4.2. Skills: procedimientos reutilizables

Una skill es un paquete de instrucciones y recursos para un procedimiento que puede repetirse. La especificación Agent Skills define una carpeta con un `SKILL.md` obligatorio y recursos opcionales como scripts, referencias o assets. Los metadatos describen el nombre y cuándo usarla. Algunos agentes cargan primero una descripción y solo leen el resto si la tarea resulta pertinente; ese patrón se llama **progressive disclosure** o descubrimiento/carga progresiva. Reduce el contexto que se necesita incorporar en cada turno, pero depende de que el arnés implemente el descubrimiento y puede fallar si la descripción no permite encontrar la skill correcta.

Una skill no es lo mismo que una herramienta. Puede explicar qué pasos seguir y cómo usar una herramienta disponible, pero no crea el código ejecutable que abre un archivo ni autoriza su uso. Puede incluir scripts auxiliares, pero estos siguen necesitando un entorno que los ejecute. También puede contener instrucciones maliciosas o scripts dañinos; una skill descargada se inspecciona antes de habilitarla.

En el agente local construiremos una forma explícita de descubrir una skill de ejemplo, cargar sus instrucciones y asociarlas con una tarea. En Codex comprobaremos qué soporte ofrece la versión disponible y cómo se carga una skill. Cuando no exista equivalencia exacta, anotaremos esa diferencia y probaremos el procedimiento observable en ambos sistemas.

> TODO — Código principal: crear una skill pequeña y segura para revisar notas de muestra, con metadatos y procedimiento; añadir al arnés la carga pertinente y comparar la tarea con/sin skill en local y con la función correspondiente de Codex.
>
> TODO — Recurso visual principal: mostrar la carga progresiva de metadatos, instrucciones y recursos opcionales, y separar skill de herramienta y permiso.
>
> TODO — Vídeo principal: guion para que el usuario muestre dónde reside una skill, cuándo se detecta y qué parte del procedimiento llega al modelo en los dos entornos.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Creer que una skill añade acceso a archivos o shell. | Revisar qué herramientas y permisos tiene el arnés aparte de la skill. |
| Cargar todas las instrucciones de todas las skills en cada turno. | Probar descubrimiento y carga solo cuando sean pertinentes, si el agente lo soporta. |
| Instalar una skill descargada sin revisar scripts ni enlaces. | Inspeccionar procedencia, contenido, permisos y dependencias antes de usarla. |
| Confundir los metadatos de una skill con una garantía de que se activó. | Registrar en la ejecución si fue detectada y qué contenido se cargó. |

#### 💡 Resumen

Las skills empaquetan procedimientos y recursos; progressive disclosure describe cargar solo lo que hace falta; las herramientas ejecutan acciones. El descubrimiento y la carga dependen del arnés y deben hacerse visibles en la prueba.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Instrucciones persistentes](#41-instrucciones-persistentes-y-contexto-de-proyecto) | Compara reglas generales de proyecto con procedimientos especializados. |
| [MCP](#52-mcp-clientes-servidores-y-capacidades) | Conecta capacidades externas que una skill puede enseñar a combinar. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Agent Skills: especificación](https://agentskills.io/specification) | Estructura de carpetas, campos de `SKILL.md` y carga progresiva de skills. |
| [OpenAI: Skills](https://developers.openai.com/plugins/concepts/skills) | Skills como carpetas de instrucciones y recursos para flujos repetibles en ChatGPT y Codex. |

### 💡 Ideas clave del apartado

- Las instrucciones y skills orientan el uso; las herramientas hacen acciones.
- La carga de contexto es responsabilidad del arnés y debe verificarse por producto.
- Reutilizar instrucciones no elimina la revisión de permisos, procedencia o efectos.

## 5. Herramientas, APIs y MCP

¿Cómo se conectan capacidades fuera del modelo y qué normaliza MCP? Primero construiremos una herramienta local acotada; después veremos cómo un protocolo permite que hosts y servidores presenten herramientas, recursos y prompts de forma interoperable.

### 🧠 Mapa del apartado

```mermaid
flowchart LR
    D["Definir herramienta y esquema"] --> X["Validar llamada local"]
    X --> M["Conectar por MCP"]
    M --> P["Aplicar permisos y comprobar"]
    click D "#51-herramientas-y-apis-diseñadas-para-una-tarea" "Diseñar una herramienta"
    click X "#51-herramientas-y-apis-diseñadas-para-una-tarea" "Validar llamada"
    click M "#52-mcp-clientes-servidores-y-capacidades" "MCP"
    click P "#52-mcp-clientes-servidores-y-capacidades" "Permisos"
    click R "#53-enrutamiento-y-cascadas-entre-modelos" "Enrutar entre modelos"
```

### 5.1. Herramientas y APIs diseñadas para una tarea

Una herramienta expone una operación con nombre, descripción, argumentos y resultado. El esquema permite al cliente y al modelo entender la forma de una solicitud, pero no hace que esa solicitud sea válida ni segura. El ejecutor debe comprobar tipos, rangos, rutas, permisos y consecuencias antes de hacer trabajo externo.

En una herramienta local podemos empezar por una consulta determinista, como sumar registros de un CSV ficticio o devolver la lista de archivos de un directorio autorizado. El modelo decide si solicita la operación; la aplicación revisa los argumentos, la ejecuta y devuelve un resultado limitado. Al introducir una API remota deben añadirse autenticación, manejo de fallos y control de qué datos abandonan el equipo. Las credenciales se mantienen en el componente ejecutor, no se copian al prompt ni se muestran en logs.

Una **API key** es una credencial que identifica o autoriza peticiones a un servicio. No enseña al modelo una capacidad: el cliente o ejecutor la usa para autenticar la llamada. Se guarda fuera del repositorio y del contexto del modelo —por ejemplo, mediante un gestor de secretos o una variable protegida del entorno—, se limita su alcance y se puede revocar. La respuesta del modelo nunca debe ser el lugar donde se almacena el secreto.

Ollama permite incluir definiciones de herramientas en la petición de chat y puede devolver `tool_calls`. Su API no sustituye la función del arnés: el programa que recibe la llamada decide si está permitida, ejecuta la operación y envía el resultado. En Codex observaremos herramientas disponibles desde su producto, sin asumir que una solicitud visible revela todos sus detalles internos.

> TODO — Código principal: implementar una herramienta local determinista de solo lectura para datos ficticios, con esquema, validación, errores y salida acotada; comparar la solicitud y el resultado en el arnés local y Codex.
>
> TODO — Recurso visual principal: diagramar modelo → solicitud estructurada → validador → herramienta → resultado, separando las decisiones del modelo y de la aplicación.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Pensar que un esquema valida semánticamente todos los argumentos. | Validar además límites, rutas y coherencia en el ejecutor. |
| Dar una herramienta general cuando basta una función pequeña. | Reducir operaciones y argumentos al mínimo de la tarea. |
| Incluir una API key en instrucciones para que el modelo la copie. | Guardar el secreto en el ejecutor e impedir que aparezca en contexto y logs. |
| Confundir llamada solicitada con efecto realizado. | Registrar salida de herramienta y confirmar el estado resultante. |

#### 💡 Resumen

Una herramienta conecta una solicitud con una función que el programa ejecuta. Una API key autentica la solicitud desde el cliente o ejecutor y debe mantenerse fuera del contexto y los logs. Esquema, permisos, validación y manejo de errores pertenecen a la integración, no quedan garantizados por el modelo.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Bucle del agente](#32-bucle-del-agente-y-llamadas-a-herramientas) | Integra herramienta y respuesta dentro de una interacción. |
| [MCP](#52-mcp-clientes-servidores-y-capacidades) | Estandariza parte de la conexión entre aplicaciones y servicios. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Ollama: tool calling](https://docs.ollama.com/capabilities/tool-calling) | Esquemas de herramientas, respuesta con llamada y devolución del resultado al modelo. |
| [Ollama: API de chat](https://docs.ollama.com/api/chat) | Campo `tools` opcional y estructura de petición/respuesta de chat. |
| [OpenAI API: API keys and service accounts](https://developers.openai.com/api/docs/guides/api-keys) | Uso de claves como credenciales y obligación de mantenerlas fuera de código, logs y respuestas. |

### 5.2. MCP: clientes, servidores y capacidades

MCP (Model Context Protocol) define un protocolo abierto para conectar aplicaciones que usan LLM con fuentes de datos y herramientas. En la especificación 2025-11-25, el host es la aplicación, el cliente es el conector MCP dentro del host y el servidor proporciona capacidades. El protocolo define mensajes JSON-RPC y negociación de capacidades; no define por sí mismo el criterio de respuesta del modelo ni reemplaza los permisos del sistema.

Los servidores pueden exponer **tools**, **resources** y **prompts**. En términos pedagógicos: una tool ofrece una operación que el modelo puede solicitar; un resource ofrece datos que el host decide proporcionar; un prompt es una plantilla reutilizable que el usuario puede escoger. La aplicación decide qué servidores conecta, qué datos comparte y qué acciones permite. Diferentes clientes pueden soportar un conjunto distinto de capacidades o transportes.

Construiremos un servidor MCP local de solo lectura para un conjunto ficticio de datos y conectaremos el cliente de nuestro arnés. Compararemos lo que sabe hacer el modelo directo sin conexión, lo que añade el cliente MCP local y lo que se observa en Codex cuando una conexión MCP equivalente está disponible. La documentación de Codex indica conexión a servidores MCP desde CLI o extensión IDE; la configuración efectiva se comprobará durante la práctica.

MCP no hace confiable un servidor. Una herramienta MCP puede acceder a datos o ejecutar código; se revisa el origen, implementación, permisos, transporte y argumentos. La persona debe entender qué comparte con el servidor y qué operación está autorizando.

> TODO — Código principal: crear un servidor MCP local de solo lectura sobre datos sintéticos y añadirlo al arnés propio; inspeccionar descubrimiento, llamada, resultado y validación. Repetir una consulta equivalente en Codex con un servidor de prueba si la versión lo permite.
>
> TODO — Recurso visual principal: dibujar host, cliente, servidor y los tres tipos de capacidad, mostrando la frontera de datos y permisos.
>
> TODO — Vídeo principal: el usuario graba cómo se habilita un servidor local de prueba y muestra qué operación se anuncia, solicita y ejecuta en cada entorno.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Decir que MCP es el modelo o el arnés completo. | Describirlo como protocolo de conexión entre host/cliente y servidores. |
| Pensar que MCP garantiza confianza o seguridad de un servidor. | Revisar el servidor y sus permisos como código externo. |
| Tratar tools, resources y prompts como la misma cosa. | Distinguir quién inicia y qué tipo de capacidad ofrece cada primitiva. |
| Conectar muchos servidores sin observar datos y alcance. | Añadir uno cada vez y revisar la lista de capacidades y permisos. |

#### 💡 Resumen

MCP normaliza una parte de la comunicación con servidores y capacidades externas. El host y sus controles siguen determinando qué se comparte y qué acciones se autorizan.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Herramientas y APIs](#51-herramientas-y-apis-diseñadas-para-una-tarea) | Prepara el concepto de operación que el modelo puede solicitar. |
| [Privacidad y límites de acción](Evaluacion-y-automatizacion#72-privacidad-contenido-hostil-y-límites-de-acción) | Aplica la revisión de confianza a servidores y datos externos. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [MCP: especificación 2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25) | Roles host/cliente/servidor, JSON-RPC, tools, resources, prompts y principios de seguridad. |
| [MCP Python SDK: primeros pasos](https://py.sdk.modelcontextprotocol.io/get-started/first-steps/) | Ejemplo de implementación y diferencia funcional entre tools, resources y prompts. |
| [OpenAI: Docs MCP](https://developers.openai.com/learn/docs-mcp) | La documentación actual indica cómo añadir servidores MCP a Codex CLI o IDE. |

### 5.3. Enrutamiento y cascadas entre modelos

Un producto puede tener acceso a varios modelos: un SLM rápido para tareas rutinarias, un LLM más capaz para casos difíciles, un modelo de embeddings para recuperar, un reranker para ordenar fuentes o un modelo especializado en visión/audio. Un **router** aplica una política para escoger el siguiente componente. Una **cascada** empieza con una opción económica y escala si una prueba o regla indica que la respuesta es insuficiente.

#### Qué decide el router

Las señales pueden incluir modalidad, tipo de tarea, tamaño del contexto, idioma, sensibilidad del dato, latencia disponible, presupuesto y resultado de verificaciones. La política puede ser una regla explícita, un clasificador o un modelo-router; se debe mantener una ruta de abstención y un límite de gasto. La confianza que un generador declara sobre sí mismo no constituye por sí sola una señal calibrada. Se puede escalar tras un formato inválido, una comprobación fallida o falta de evidencia, siempre con un criterio probado.

| Política | Ejemplo | Ventaja | Riesgo que se mide |
|---|---|---|---|
| Por modalidad/capacidad | Imagen → modelo multimodal; texto → SLM. | Evita llamar a un componente que no admite la entrada. | Procesamiento/costo de modalidad y fallback. |
| Por tipo de tarea | Clasificación simple → SLM; análisis difícil → LLM. | Ajusta capacidad al trabajo. | Errores de clasificación y cobertura por clase. |
| Cascada con validación | SLM responde; una regla o verificador pide escalado si falla. | Reserva modelo grande para una fracción de casos. | Falsos pases, latencia acumulada, gasto máximo. |
| Por privacidad/política | Datos locales → modelo local; solicitud aprobada → servicio remoto. | Puede hacer explícito dónde se procesa la información. | Filtración por error de ruta y diferencias de calidad. |

Un fallback no debe repetir sin límite ni enviar silenciosamente datos a un proveedor distinto. La ruta registra qué versión/configuración atendió cada petición, el motivo legible de la decisión y los costos visibles. Se puede hacer *shadow evaluation* con un segundo modelo sin mostrar su respuesta al usuario; esto permite comparar candidatos, pero duplica cómputo y exige revisar el tratamiento de datos. El routing se diferencia de [delegar entre agentes](#6-comunicación-y-delegación-entre-agentes): el router elige el componente para resolver la petición; el coordinador divide trabajo y combina resultados de participantes.

> TODO — Código principal: implementar una política pequeña que envíe tareas a un SLM o LLM según modalidad/reglas y escale solo ante validación fallida; imponer límite de llamadas, abstención y registro de motivo sin almacenar prompts sensibles.
>
> TODO — Recurso visual principal: árbol de routing con ramales por modalidad y dificultad, validación, escalado, fallback y salida segura.
>
> TODO — Ejercicio principal: medir modelo único frente a cascada sobre un conjunto anotado, incluyendo costo/latencia total y falsos negativos del router.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Escalar basándose solo en la confianza textual del generador. | Calibrar señales externas y permitir abstención. |
| Enviar toda tarea a un SLM por ser más barato. | Medir calidad por tipo de entrada y contemplar escalado. |
| No limitar reintentos ni llamadas en cascada. | Fijar presupuesto máximo, timeout y ruta de salida. |
| Cambiar a una API remota como fallback sin avisar sobre datos. | Mantener reglas de privacidad y mostrar/configurar destinos permitidos. |
| Medir solo el costo de la primera llamada. | Sumar clasificación, generación, reranking, verificadores y reintentos. |

#### 💡 Resumen

El routing asigna cada consulta a modelos o componentes según una política; una cascada puede intentar primero una opción ligera y escalar tras una comprobación. La calidad y el costo se miden sobre toda la ruta, incluidos errores de clasificación y fallback.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Elegir modelo y runtime](Uso-de-IA-y-agentes#13-elegir-instalar-y-comprobar-la-base-local) | Describe modelos especializados y sus capacidades verificadas. |
| [Cómputo en inferencia](Uso-de-IA-y-agentes#27-modelos-de-razonamiento-y-cómputo-en-inferencia) | Algunas rutas añaden verificación o más generaciones. |
| [Delegación multiagente](#6-comunicación-y-delegación-entre-agentes) | Contrasta seleccionar un modelo con dividir trabajo entre participantes. |
| [Operación en producción](Evaluacion-y-automatizacion#74-observabilidad-fiabilidad-y-operación-en-producción) | Mide costos, errores y calidad de cada ruta. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [LlamaIndex: routing](https://developers.llamaindex.ai/python/framework/module_guides/querying/router/) | Enrutamiento de consultas a query engines y herramientas según el caso. |
| [OpenAI: modelos y elección de modelos](https://developers.openai.com/api/docs/guides/model-selection) | Selección de modelo según capacidad y tarea; verificar catálogo y disponibilidad vigentes. |

### 💡 Ideas clave del apartado

- Tools exponen acciones; resources exponen información; prompts ofrecen plantillas.
- El runtime puede transportar tool calling, pero el ejecutor realiza el trabajo.
- Un router y una cascada seleccionan modelos según reglas evaluadas; routing no equivale a delegación multiagente.
- MCP facilita conexiones compatibles sin eliminar la responsabilidad de revisar servidores y permisos.

## 6. Comunicación y delegación entre agentes

¿Cuándo conviene dividir un trabajo y qué deben intercambiar sus partes? Varios prompts a un modelo no forman necesariamente un sistema multiagente: hace falta coordinación explícita, tareas acotadas, mensajes/resultados y una política para sintetizar y verificar. Construiremos una versión local para observar todo el flujo.

### 🧠 Mapa del apartado

```mermaid
flowchart LR
    U["Tarea principal"] --> C["Coordinador divide"]
    C --> A["Agente analista"]
    C --> R["Agente revisor"]
    A --> C
    R --> C
    C --> V["Síntesis y verificación"]
    click C "#61-roles-mensajes-estado-y-síntesis" "Definir coordinación"
    click A "#62-construir-una-colaboración-local-y-medir-su-coste" "Ejecutar roles"
    click R "#62-construir-una-colaboración-local-y-medir-su-coste" "Revisar resultado"
    click V "#62-construir-una-colaboración-local-y-medir-su-coste" "Medir y sintetizar"
```

### 6.1. Roles, mensajes, estado y síntesis

En un flujo coordinado, una tarea principal se divide en encargos que pueden ejecutarse con independencia suficiente. Cada agente recibe una pregunta delimitada, el contexto necesario, herramientas explícitas y un formato de resultado. Un coordinador recoge las respuestas, gestiona errores o conflictos y produce una síntesis que debe verificar.

Los canales de comunicación pueden ser mensajes directos, resultados de tareas o estado compartido. El diseño debe controlar quién conoce qué información, si varios participantes modifican los mismos archivos, cuándo espera el coordinador y qué hace si una respuesta falta o contradice otra. Compartir todo el contexto aumenta costo y puede exponer datos innecesarios; compartir demasiado poco produce respuestas fuera de alcance.

**Subagente**, **agente en segundo plano** y **agente paralelo** describen aspectos relacionados, pero no idénticos. Un subagente es un participante al que otro agente delega una subtarea; “en segundo plano” indica que el trabajo puede continuar sin bloquear la interacción principal; “paralelo” indica concurrencia entre trabajos independientes. Un sistema puede ofrecer una de estas funciones sin las otras. En todas se necesitan tareas delimitadas, contexto mínimo, límites de recursos y revisión del resultado.

Un caso sencillo consiste en pedir a un rol que localice afirmaciones en una colección de notas y a otro que revise si cada afirmación tiene evidencia. La prueba de agente único sirve de referencia. Codex se evaluará según las funciones de delegación que estén disponibles en la experiencia concreta; no asumiremos que la extensión IDE use la misma arquitectura que un ejemplo de Agents API.

La delegación también puede dirigir una tarea al participante que sí dispone del procedimiento o la herramienta necesarios. El coordinador debe comprobar esa capacidad antes de asignar el trabajo y declarar qué contexto, permisos y resultado espera. Una skill no se “transfiere” automáticamente entre agentes: cada entorno debe descubrirla o recibir sus instrucciones, y las herramientas siguen sujetas a los permisos de su propio ejecutor.

> TODO — Código principal: diseñar un pequeño intercambio de mensajes con dos roles (analizar y revisar), tareas delimitadas, esquema de resultado y registro de síntesis; compararlo con la ejecución individual y las funciones de delegación visibles en Codex.
>
> TODO — Recurso visual principal: mostrar qué contexto recibe cada rol, qué devuelve y cómo el coordinador resuelve una discrepancia antes de responder.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Crear subagentes para trabajo secuencial o trivial. | Probar primero un agente y delegar solo tareas independientes que justifiquen el costo. |
| Dar a cada rol un objetivo vago. | Definir pregunta, límites, evidencia esperada y formato de salida. |
| Combinar respuestas sin comprobar contradicciones. | Mantener fuentes/resultados y verificar síntesis contra la entrada original. |
| Suponer que agentes separados tienen memoria compartida. | Declarar explícitamente qué estado se transmite y cómo. |

#### 💡 Resumen

La colaboración requiere coordinación programada y contratos claros. Subagentes aportan roles, segundo plano describe cuándo puede seguir el trabajo y paralelo cuándo concurren subtareas independientes. Un agente principal recoge resultados, maneja errores y verifica la síntesis.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Comparación reproducible](Evaluacion-y-automatizacion#71-comparación-reproducible-de-capacidades) | Mide el costo y la calidad respecto a un agente individual. |
| [Contexto gestionado](Uso-de-IA-y-agentes#23-ventana-de-contexto-frente-a-contexto-gestionado) | Explica cómo se prepara y acota el contexto de cada rol. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [OpenAI API: multi-agent](https://developers.openai.com/api/docs/guides/responses-multi-agent) | Delegación, contexto independiente, comunicación y síntesis; advierte que coordinación también tiene costo. |
| [OpenAI Agents: orchestration and handoffs](https://developers.openai.com/api/docs/guides/agents/orchestration) | Distingue delegación con transferencia de control y agentes como herramientas. |
| [OpenAI API: multi-agent](https://developers.openai.com/api/docs/guides/agents-api/multi-agent) | Describe subagentes con contexto separado y tareas que pueden ejecutarse en paralelo. |

### 6.2. Construir una colaboración local y medir su coste

El prototipo local partirá del mismo runtime y modelo elegidos en el apartado 1. Para el aprendizaje, dos roles pueden ser dos instancias del mismo modelo con instrucciones y contextos distintos; no se debe confundir separación de rol con diversidad de capacidad. El coordinador decide tareas, invoca cada participante, persiste resultados y entrega una síntesis al usuario.

Primero se comparará trabajo individual con una división secuencial simple. La ejecución paralela se considerará solo si las subtareas son independientes y el runtime permite gestionar varias llamadas sin exceder recursos del equipo. En ambos casos se medirán calidad, tiempo, tokens cuando estén disponibles, duplicación, consumo, errores y trabajo de revisión. Si Codex permite delegación en la configuración usada, se compara el comportamiento observable; si no, se registra esa limitación y se contrasta con su ejecución de agente único sin inventar equivalencias.

Para dividir tareas de programación, Git **worktrees** puede dar a cada proceso un directorio de trabajo asociado al mismo repositorio y permitir ramas o cambios separados. Ayuda a evitar que dos agentes editen simultáneamente el mismo checkout; no resuelve conflictos semánticos ni valida automáticamente la integración. Los diffs deben reunirse y comprobarse antes de incorporar cambios.

Un segundo agente no hace más fiable automáticamente al primero. Puede repetir la misma equivocación, recibir datos incompletos o devolver una síntesis incorrecta. Las comprobaciones deben anclarse en evidencia externa: archivo de origen, cálculo determinista o criterio de aceptación.

> TODO — Código principal: construir un coordinador local con dos roles acotados, límite de llamadas y mensajes registrados; ejecutar la tarea como agente único y como flujo delegado, y comparar con Codex en la modalidad documentada.
>
> TODO — Recurso visual principal: tabla/gráfica creada con resultados medidos de calidad, tiempo, recursos y revisión para cada configuración.
>
> TODO — Vídeo principal: el usuario muestra una tarea dividida, el traspaso de resultados, la revisión de síntesis y la comparación con Codex.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Ejecutar todas las subtareas en paralelo sin revisar dependencias. | Dibujar dependencias y paralelizar solo ramas independientes. |
| Dejar que varios agentes escriban el mismo archivo a la vez. | Separar artefactos o serializar las ediciones con integración revisada. |
| Ignorar el consumo de recursos de varias llamadas locales. | Medir RAM, tiempo y carga; detener concurrencia si no compensa. |
| Llamar «consenso» a dos respuestas idénticas. | Comprobar si la evidencia es independiente y si el método encuentra errores reales. |

#### 💡 Resumen

El flujo multiagente local se construye con código de coordinación y un modelo que puede compartirse. Git worktrees puede aislar checkouts para reducir colisiones de edición, pero los cambios se integran y verifican. La colaboración solo se conserva si las pruebas demuestran una mejora suficiente frente al caso simple.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Bucle del agente](#32-bucle-del-agente-y-llamadas-a-herramientas) | Reutiliza el ciclo de llamada y ejecución para cada agente. |
| [Evaluación reproducible](Evaluacion-y-automatizacion#71-comparación-reproducible-de-capacidades) | Define las métricas y tareas para decidir si delegar compensa. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [OpenAI API: multi-agent](https://developers.openai.com/api/docs/guides/responses-multi-agent) | Beneficios potenciales, condiciones de uso y costos de coordinación multiagente. |
| [Codex IDE extension](https://developers.openai.com/codex/ide) | Describe el flujo IDE y la posibilidad de delegar trabajos más largos a Codex web; no especifica equivalencia con una orquestación local. |
| [Git: `git worktree`](https://git-scm.com/docs/git-worktree) | Varios working trees vinculados a un repositorio y límites de su estado compartido. |

### 💡 Ideas clave del apartado

- La comunicación entre agentes es un protocolo de aplicación: mensajes, tareas, estado, resultados y control.
- Roles distintos sobre el mismo modelo no crean por sí mismos independencia ni más precisión.
- Se delega cuando la separación aporta calidad o tiempo suficiente para justificar coordinación y cómputo.

---

## 🧭 Navegación

- ⬅️ [Modelo y contexto](Uso-de-IA-y-agentes)
- ➡️ [Evaluación y Trabajo Final](Evaluacion-y-automatizacion)
- 🏠 [Inicio de esta wiki](Home)
