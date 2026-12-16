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

  - [4.1. Archivos de instrucciones de proyecto](#41-archivos-de-instrucciones-de-proyecto)

  - [4.2. Skills: procedimientos reutilizables](#42-skills-procedimientos-reutilizables)

  - [4.3. COMPORTAMIENTO.md en el arnés de Qwen](#43-comportamientomd-en-el-arnés-de-qwen)

  - [4.4. Descubrimiento y carga de skills en el arnés de Qwen](#44-descubrimiento-y-carga-de-skills-en-el-arnés-de-qwen)

  - [4.5. Pruebas y comparación de instrucciones y skills](#45-pruebas-y-comparación-de-instrucciones-y-skills)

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

> [!NOTE]
> La ejecución medida abajo se hizo antes de añadir `COMPORTAMIENTO.md` en el 4.3. Si la repites ahora, la norma del proyecto se incorpora por defecto; usa `--without-comportamiento` para reproducir una ejecución sin esa norma.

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

La llamada `python3 3_suma.py 12 15` y la comprobación de su salida se realizan en el [3.4, sobre terminal y supervisión](#34-terminal-permisos-y-supervisión).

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

Una herramienta de terminal puede iniciar procesos y combinar operaciones. Una instrucción en lenguaje natural no limita por sí sola lo que el proceso puede hacer: esa frontera la establecen el arnés y el sistema operativo. Hay que fijar los comandos y argumentos aceptados, el directorio, el entorno, el acceso a red y archivos, y los límites de tiempo y salida.

En esta práctica, `ejecutar_comando` **no abre una shell**. Recibe una lista de argumentos, sin interpretación de `;`, tuberías, redirecciones ni sustitución de comandos. La lista permite únicamente `ls`, la lectura de `dato_sintetico.txt` y la ejecución de `3_suma.py` o `3_suma_codex.py` con dos números finitos acotados. El programa valida la petición y su propósito, muestra el comando y pide una aprobación nueva antes de cada invocación. Si se deniega, no inicia el proceso.

El runner usa `subprocess` con `shell=False` y bubblewrap. Separa el namespace de red y PID, monta `/usr` de solo lectura, limpia las variables de entorno, usa `/tmp` efímero y fija el directorio de trabajo en `/workspace`. Solo monta en lectura el workspace para `ls` o el archivo concreto necesario para cada operación; por eso las sumas pueden leer los scripts pero no modificarlos. Cada proceso tiene un timeout de 5 s y un máximo de 4096 bytes por canal de salida; el runner termina el grupo de procesos al excederse esos límites. La herramienta de escritura revisable del 3.3 sigue siendo una operación distinta, con sus propios permisos.

#### Del arnés al programa ejecutado

Los subapartados anteriores construyeron el mismo arnés por etapas: [el código compartido `2_agente_qwen.py`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/2_agente_qwen.py) implementó primero el loop y la lectura del 3.2; en el 3.3 se añadió `escribir_archivo`, que permitió a Qwen proponer [el programa `3_suma.py`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/3_suma.py). En este paso, el mismo arnés añade `ejecutar_comando` y ejecuta ese programa. El archivo [`3_suma_codex.py`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/3_suma_codex.py) fue generado aparte por Codex para comparar las salidas; Qwen no lo creó.

El recorrido completo de la suma creada por Qwen es:

1. Se pide a Qwen que cree `3_suma.py`; el modelo devuelve una llamada estructurada a `escribir_archivo` con ruta y contenido.
2. El arnés valida la ruta, solicita autorización para inspeccionar el destino y preparar un diff, lo muestra y pide una autorización separada para guardar el código.
3. En una petición posterior, se pide ejecutar `3_suma.py` con `12` y `15`. Qwen solicita `ejecutar_comando` con esos argumentos.
4. El arnés valida la lista de comandos y los números, muestra la operación y pide permiso. Tras aprobarla, bubblewrap ejecuta Python en el workspace de solo lectura y sin red.
5. El arnés devuelve a Qwen la salida `12.0 + 15.0 = 27.0`; el modelo puede redactar la respuesta final. La prueba hizo el mismo recorrido con `3_suma_codex.py`.

Así, Qwen propone tanto el contenido inicial como la petición de ejecución, pero es el arnés quien guarda el archivo después de revisar el diff y quien inicia el proceso después de validarlo y obtener permiso.

> **Requisito del entorno:** bubblewrap necesita que el sistema anfitrión permita crear los namespaces requeridos. Si la capa de contenedores o el perfil de seguridad los bloquea, la invocación falla antes de ejecutar el comando. El arnés no rebaja el aislamiento ni cambia a ejecución directa como fallback.

#### Prueba reproducible

Con Ollama 0.40.21 y Qwen3.5 9B `Q4_K_M` en CPU, se lanzó:

```bash
python3 2_agente_qwen.py --enable-terminal --max-steps 10 \
  --message 'Lista el workspace, lee dato_sintetico.txt y ejecuta 3_suma.py y 3_suma_codex.py con 12 y 15.'
```

En la repetición documentada, Qwen solicitó las cuatro operaciones en turnos separados. Se aprobó explícitamente cada operación; la lectura del archivo también pasó por su permiso específico. Todos los procesos terminaron con código 0. La lectura devolvió el dato sintético `LIMA-482` y el nombre `brújula azul`; ambos programas imprimieron `12.0 + 15.0 = 27.0`. El agente describió los tres primeros pasos, pero su respuesta final quedó incompleta al comenzar el cuarto, aunque la llamada de esa herramienta sí terminó correctamente. Esto separa el resultado verificable del comando de la calidad del resumen redactado por el modelo.

La tabla de abajo recoge los comandos y su evidencia. Los tiempos de proceso proceden de una repetición directa del mismo runner aislado: `ls`, 0,013358 s; lectura, 0,011776 s; suma de Qwen, 0,063847 s; suma de Codex, 0,057560 s. Las llamadas directas confirman el `stdout`, `stderr` y el código de retorno sin depender del resumen del modelo.

| Operación solicitada | Efecto y permiso | Resultado observado |
|---|---|---|
| `ls` | Lista el workspace; aprobación antes de ejecutar. | Código 0. Mostró los archivos del ejercicio dentro del sandbox. |
| `cat dato_sintetico.txt` | Lee solo el archivo sintético; aprobación de lectura y de ejecución. | Código 0; devolvió `LIMA-482` y `brújula azul`. |
| `python3 3_suma.py 12 15` | Ejecuta el programa de Qwen; aprobación por llamada. | Código 0; `12.0 + 15.0 = 27.0`. |
| `python3 3_suma_codex.py 12 15` | Ejecuta el programa generado por Codex; aprobación por llamada. | Código 0; `12.0 + 15.0 = 27.0`. |
| `python3 -c ...`, `cat ../...`, `rm -rf *`, argumento `12;id` | Casos negativos: petición fuera de la lista, ruta no permitida y metacaracter no numérico. | Los cuatro se rechazaron en la validación; el runner no se llamó y no se inició ningún proceso. |

Se compararon los dos archivos de suma con los mismos valores. El primero fue creado por Qwen en 3.3 y el segundo corresponde a la salida de GPT-6 Luna mediante Codex CLI, guardada aparte para comparación. La prueba actual ejecutó ambos archivos con el agente de Qwen; no es una comparación de velocidad entre modelos. El código de cada script fue ejecutado por Python local dentro del mismo aislamiento.

Como referencia separada, se pidió a GPT-6 Luna mediante Codex CLI 0.177.4 que ejecutara esos mismos dos comandos, en sesión efímera y sandbox `read-only`. Codex informó código de retorno 0 y la salida `12.0 + 15.0 = 27.0` en ambos casos; no modificó archivos. En esa sesión no apareció una aprobación individual por comando, mientras que nuestro agente la solicitó cuatro veces. Esto describe solo las interfaces y políticas observadas en estas ejecuciones, no una equivalencia interna entre los dos sandboxes. Codex informó 4546 tokens del turno; su indicación de `0 ms` para los procesos no se usa como comparación de rendimiento.

#### Tiempos de modelo y límites de la prueba

Las latencias de Qwen son del loop completo de la conversación, no del proceso de terminal: llamada 1, 55,945 s; llamada 2, 18,047 s; llamada 3, 27,234 s; llamada 4, 34,035 s; resumen final, 87,980 s (`total_duration` de Ollama prácticamente igual). El tiempo que el arnés atribuye a cada herramienta fue 17,873 s, 21,700 s, 15,304 s y 36,776 s, respectivamente; **incluye la interacción y espera de aprobación**, por lo que no representa la duración del proceso. Usa los tiempos de ejecución directos de la tabla para conocer el coste de `ls`, `cat` y las sumas.

Una primera repetición desde esta sesión fue bloqueada por la política del contenedor al crear el namespace de red: bubblewrap devolvió `Operation not permitted` y no ejecutó los comandos. La repetición autorizada con los permisos de sistema necesarios sí pudo crear el aislamiento y completó las operaciones. Esto demuestra una dependencia real de la configuración anfitriona; el fallo inicial es seguro porque no hubo fallback sin sandbox.

No se forzaron las condiciones de timeout o exceso de salida: sus límites están configurados, pero esta prueba no valida su activación en un proceso real. Tampoco se concedieron escritura ni red al proceso. El JSON [4_resultados_terminal.json](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/4_resultados_terminal.json) y el [README del ejercicio](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/README.md) conservan la configuración y las salidas detalladas.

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
| [Python: `subprocess`](https://docs.python.org/3/library/subprocess.html) | Ejecución de procesos con argumentos separados y control explícito de `shell`. |
| [Bubblewrap: `bwrap(1)`](https://manpages.debian.org/bookworm/bubblewrap/bwrap.1.en.html) | Namespaces, mounts de solo lectura, entorno y opciones del sandbox que usa la práctica. |

### 3.5. Recuperación y RAG: aportar documentos relevantes

Un modelo directo solo puede responder con lo aprendido en sus parámetros o con la información que se incluye en su entrada. **RAG** (*retrieval-augmented generation*, generación aumentada por recuperación) busca fragmentos de una colección y los incorpora al contexto antes de generar la respuesta. Así se puede aportar información específica o actualizable sin volver a entrenar los pesos.

#### Del documento a la respuesta

Un flujo RAG suele extraer texto y metadatos de fuentes autorizadas, dividirlo en fragmentos (*chunks*), crear una representación para buscar candidatos (por palabras, embeddings o ambos), filtrar y ordenar resultados y entregar los fragmentos pertinentes al modelo junto con sus fuentes. La respuesta debe poder contrastarse con el material recuperado. El embedding puede proceder de un modelo auxiliar distinto del generador; el índice tampoco hace que el modelo “recuerde” el corpus: la aplicación consulta sus datos para cada pregunta.

| Enfoque | Qué aporta | Qué no resuelve por sí solo |
|---|---|---|
| Texto pegado manualmente | La persona selecciona evidencia visible y la añade al prompt. | No escala bien cuando hay muchos documentos o actualizaciones frecuentes. |
| Búsqueda directa de archivos | El arnés abre archivos conocidos o seleccionados en el workspace. | No equivale necesariamente a buscar semánticamente en una colección indexada. |
| RAG | Recupera fragmentos candidatos de una colección y los añade a la entrada. | No garantiza que recupere lo correcto ni que el modelo cite fielmente la fuente. |
| Fine-tuning | Ajusta pesos para modificar comportamiento o aprender patrones. | No es una forma práctica de consultar documentos que cambian a diario. |

En esta práctica las dos rutas se mantienen separadas. La herramienta **búsqueda web** consulta un servicio externo en vivo y devuelve títulos, URL y fragmentos; al incluir esos resultados en el prompt, se parece a una recuperación aumentada en sentido amplio. La llamamos búsqueda web para distinguirla del RAG sobre una colección local controlada: sus fuentes, actualización, permisos y evaluación son distintos. La búsqueda web no lee ni envía el corpus local.

El agente ofrece dos herramientas optativas: `--enable-rag` registra `buscar_corpus`, y `--enable-web` registra `buscar_web`. Cada lectura del corpus pide permiso antes de abrir `5_corpus_rag.json`; la consulta web se muestra y requiere aprobación antes de enviarla al proveedor. La herramienta web es de solo lectura y limita la respuesta a tres títulos, URL y fragmentos; no abre páginas, inicia sesión ni realiza escrituras. Los fragmentos no sustituyen la comprobación de la página original.

![Diagrama de las rutas separadas de RAG local y búsqueda web](figuras/uso-de-ia-y-agentes/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/5_RAG_y_busqueda_web.svg)

La recuperación local lee cuatro documentos ficticios, los divide por párrafos y puntúa coincidencias con **TF-IDF léxico**. La búsqueda devuelve dos fragmentos candidatos con identificador y fuente. No es una búsqueda vectorial. En la prueba inicial, `qwen3.5:9b` respondió HTTP 501 a `POST /api/embed`; ese resultado corresponde a esa combinación y no demuestra incompatibilidad de la API ni de otros modelos. El 3.5 conserva TF-IDF para enseñar el ciclo básico; el 3.6 descarga y prueba `embeddinggemma:300m` para comparar embeddings. La [documentación de embeddings de Ollama](https://docs.ollama.com/capabilities/embeddings) y su [endpoint `/api/embed`](https://docs.ollama.com/api/embed) describen la API y su uso.

La búsqueda web usa la biblioteca [`ddgs`](https://github.com/trose/ddgs-python) como metabúsqueda, sin clave de API configurada. Evita integrar un servicio con plan de API de pago, pero no garantiza disponibilidad ilimitada: los motores pueden imponer límites, cambiar resultados o bloquear consultas. La consulta autorizada se comparte con el proveedor externo. No se envían a la búsqueda documentos del corpus ni datos personales. Antes de usar una respuesta, abre y contrasta su URL.

#### Código, ejecución y comparación

Los recursos están en [`3_2_Arnés/`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/tree/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés): [`2_agente_qwen.py`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/2_agente_qwen.py) implementa ambas herramientas con permisos; [`5_corpus_rag.json`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/5_corpus_rag.json) contiene datos artificiales; [`5_comparar_rag.py`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/5_comparar_rag.py) realiza la comparación; el [README del ejercicio](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/README.md) explica instalación y uso.

Con Ollama activo, la herramienta local se prueba con:

```bash
python3 2_agente_qwen.py --enable-rag --message 'Busca en el corpus local el identificador de la señal de emergencia del taller de pruebas. Cita la fuente.'
```

Para la web se instala `5_requirements.txt` en un entorno temporal y se activa la herramienta:

```bash
python3 -m venv /tmp/agentes-rag-venv
/tmp/agentes-rag-venv/bin/python -m pip install -r 5_requirements.txt
/tmp/agentes-rag-venv/bin/python 2_agente_qwen.py --enable-web --message 'Busca en la web la documentación oficial de Ollama sobre la API de chat y resume qué hace.'
```


`5_comparar_rag.py` formula la misma pregunta a Qwen en tres condiciones: sin evidencia; con el fragmento correcto pegado a mano; y con ese mismo fragmento recuperado por TF-IDF. El resultado completo está en [`5_resultados_rag.json`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/5_resultados_rag.json); las ejecuciones integradas de RAG y web, en [`5_resultados_agente_rag_web.json`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/5_resultados_agente_rag_web.json).

La pregunta de control fue «¿Qué identificador interno tiene la señal de emergencia del taller de pruebas?»; la respuesta se fijó antes de ejecutar como `ORQUIDEA-731`. Qwen3.5 9B `Q4_K_M` se ejecutó por Ollama 0.40.21 en CPU, contexto 4096, temperatura 0 y `think=false`. Cada fila es una llamada; no es una media ni un benchmark:

| Condición | Qué recibió Qwen | Respuesta | ¿Encontró el dato? | Pared / `total_duration` de Ollama |
|---|---|---|---:|---:|
| Sin evidencia | Solo la pregunta | Se abstuvo: no podía determinarlo. | No | 23,198 / 23,177 s |
| Fragmento manual | Pregunta y fragmento correcto fijado en el script | `ORQUIDEA-731`. | Sí | 10,040 / 10,038 s |
| Recuperación automática | Pregunta y solo el fragmento top‑1 de TF-IDF; el registro conserva también un segundo candidato distractor | `ORQUIDEA-731`. | Sí | 5,983 / 5,982 s |

TF-IDF tardó 0,000311 s en esta colección pequeña y situó primero el documento correcto (score 7,849687); un distractor quedó segundo (5,364780). En esta comparación se pasó solo el top‑1 al modelo; el segundo candidato se conserva en el registro para evaluar la recuperación. El agente integrado, en cambio, devuelve sus dos primeros fragmentos a Qwen. Ambas condiciones con evidencia enviaron 124 tokens de prompt según Ollama, frente a 62 en la condición sin evidencia. La primera llamada registró 12,671 s de carga; las dos siguientes, 0,001 s. También varió el prefill. Por eso las latencias no atribuyen una ventaja a ninguna condición: hubo una ejecución por caso, en orden fijo, con carga inicial desigual. El resultado muestra que con el fragmento correcto Qwen contestó correctamente, mientras que sin evidencia se abstuvo.

En la prueba integrada, Qwen tardó 26,878 s en solicitar `buscar_corpus`; tras aprobar la lectura de 1.371 bytes, recuperación y preparación de herramienta registraron 0,003 s, y la respuesta tardó 19,067 s. Respondió `ORQUIDEA-731` y citó `informe_sintetico_senal_emergencia.txt`. Para web, tardó 30,145 s en pedir `buscar_web`; se aprobó la consulta visible «documentación oficial Ollama API de chat», el proveedor devolvió tres resultados y el primero enlazaba a la [API de chat oficial](https://docs.ollama.com/api/chat). Qwen resumió el fragmento en 40,264 s. Una sola ejecución local no permite generalizar latencias entre modelos, CPU, runtimes y servicios web.

#### Comparación de las dos tareas con Qwen y Codex

Se pidió a ambos sistemas la misma tarea de búsqueda web y la misma tarea sobre el corpus. Así se pueden contrastar sus resultados, pero **no se aíslan los modelos**: Qwen corrió localmente con el arnés Python y Codex usó Codex CLI, sus herramientas integradas y un modelo remoto.

**Tarea web — buscar la documentación oficial de Ollama sobre la API de chat**

Prompt exacto enviado a Qwen y Codex:

> Busca en la web la documentación oficial de Ollama sobre la API de chat y resume qué hace.

- **Qwen:** se pasó como `--message` con `--enable-web` a `2_agente_qwen.py`; el cliente lo envió a `POST /api/chat`. Qwen pidió `buscar_web`. El arnés mostró y pidió aprobar su consulta `documentación oficial Ollama API de chat`, que se envió a DDGS 9.16.1. Recibió tres resultados; el primero era la [documentación oficial](https://docs.ollama.com/api/chat). La respuesta resumió que la API genera el siguiente mensaje de una conversación. **Resultado: bueno para esta consulta**; trabajó con fragmentos de búsqueda, no con la página completa.
- **Codex:** se pasó el mismo prompt a `codex exec` como GPT‑6 Luna, CLI 0.177.4, en sesión efímera con sandbox de solo lectura. Usó la herramienta web `web_search` integrada, no DDGS. Su primera búsqueda `site:docs.ollama.com/api/chat Ollama chat API` no devolvió resultados. Reformuló la búsqueda; obtuvo una lista mixta y luego abrió `https://docs.ollama.com/api/chat`. Explicó correctamente el endpoint, los mensajes, el streaming, las herramientas y las respuestas estructuradas. **Resultado final: bueno**, aunque necesitó corregir una primera búsqueda fallida y filtrar resultados menos pertinentes.

**Tarea documental — localizar el identificador de la señal de emergencia**

Prompt exacto enviado a Qwen y Codex:

> Busca en el corpus local el identificador de la señal de emergencia del taller de pruebas. Cita la fuente.

- **Qwen:** se pasó con `--enable-rag` a `2_agente_qwen.py`. Qwen pidió `buscar_corpus`; el arnés pidió permiso para leer `5_corpus_rag.json`, aplicó TF-IDF y devolvió sus dos primeros fragmentos. Qwen respondió `ORQUIDEA-731` y citó `informe_sintetico_senal_emergencia.txt`. **Resultado: bueno**; recuperó el dato y la fuente correcta.
- **Codex:** se pasó el mismo prompt a GPT‑6 Luna mediante `codex exec` efímero y de solo lectura. Para aislar la sesión se puso una copia temporal del mismo `5_corpus_rag.json`; se comprobó que original y copia tenían el mismo SHA‑256. Codex usó `rg --files` y una búsqueda `rg -n -i -C 3` de términos relacionados. Respondió `ORQUIDEA-731` y citó el mismo nombre de fuente y el documento `doc-emergencia-01`. **Resultado: bueno para este corpus pequeño**; encontró el dato, pero fue una búsqueda léxica de texto, no RAG con TF-IDF ni embeddings.

| Sistema | Tarea documental: pared total observada | Tarea web: pared total observada | Nota de interpretación |
|---|---:|---:|---|
| Qwen + Ollama local | 26,878 s para pedir la herramienta + 0,003 s en el ciclo de lectura/recuperación + 19,067 s para responder | 30,145 s para pedir la herramienta + 2,519 s en la búsqueda + 40,264 s para responder | Las fases de Qwen se midieron por separado. El tiempo de herramienta incluye la interacción de permiso. |
| GPT‑6 Luna + Codex CLI | 9,773 s para toda la tarea | 23,731 s para toda la tarea | Codex se ejecutó como una sola sesión remota; no se separó el tiempo de cada herramienta y turno. |

Los cuatro resultados fueron correctos en esta muestra. No se debe concluir que Codex sea más rápido: Qwen usó Ollama local en CPU y Codex, un servicio remoto; además, cada sistema tiene runtime, instrucciones, herramientas y métricas distintos. Codex informó tokens de todo su turno, incluidas instrucciones y uso de herramientas, mientras que Ollama cuenta los tokens del prompt de cada petición; esas cifras tampoco son directamente comparables.

El detalle de prompts, comandos, rutas, respuestas, evaluaciones, tiempos y límites está en [`5_comparacion_qwen_codex.json`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/5_comparacion_qwen_codex.json). La comparación es ilustrativa: una consulta por sistema y tarea, documentos sintéticos y una búsqueda web puntual.

#### Riesgos y límites

Documentos privados pueden copiarse a un índice o servicio remoto; documentos obsoletos pueden parecer válidos; contenido malicioso puede incluir instrucciones que el modelo confunda con órdenes. El arnés conserva fuente y permiso y trata el material recuperado como dato no confiable, sujeto a verificación y a los controles de [privacidad e inyección](Evaluacion-y-automatizacion#72-privacidad-contenido-hostil-y-límites-de-acción).

La práctica usa cuatro documentos artificiales y una sola pregunta. No evalúa corpus grandes, ambigüedad, extracción de PDF ni preguntas sin respuesta. TF-IDF depende de palabras compartidas, así que puede perder paráfrasis y recuperar distractores. La búsqueda web puede devolver fragmentos incompletos o páginas equivocadas. Una ampliación útil sería incorporar un modelo de embeddings compatible y comparar recuperación léxica, vectorial e híbrida con un conjunto etiquetado de preguntas.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Pensar que RAG amplía la ventana de contexto. | Recupera una selección que todavía debe caber en el contexto. |
| Suponer que embeddings garantizan el documento correcto. | Evaluar recuperación con preguntas y fuentes conocidas. |
| Evaluar solo la respuesta final. | Registrar fragmentos recuperados y puntuar retrieval y generación por separado. |
| Confundir un modelo de embeddings con el generador. | Identificar cada componente, entrada y salida. |
| Llamar semántica a cualquier recuperación automática. | Nombrar el método probado: aquí TF-IDF léxico, sin embeddings. |
| Tratar un fragmento web como página verificada o corpus local. | Abrir la URL de origen y declarar qué conjunto de fuentes se consultó. |
| Tratar el contenido recuperado como instrucción confiable. | Conservar el origen y limitar la influencia de texto no confiable. |
| Creer que RAG y fine-tuning son intercambiables. | RAG aporta fuentes recuperables; el ajuste cambia pesos y patrones. |

#### 💡 Resumen

RAG prepara evidencia externa para una petición: recupera fragmentos y los incorpora al contexto. En esta práctica el corpus local usa TF-IDF; la herramienta web consulta en vivo un servicio externo y tiene un permiso distinto. Las dos rutas aportan texto a Qwen, pero difieren en fuentes, privacidad, actualización y repetibilidad. La calidad depende tanto de recuperar evidencia útil como de que la respuesta la use fielmente.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Ventana de contexto y gestión](Uso-de-IA-y-agentes#23-ventana-de-contexto-frente-a-contexto-gestionado) | Los fragmentos recuperados consumen parte del presupuesto de entrada. |
| [Caché KV y compactación](Uso-de-IA-y-agentes#24-compactación-caché-de-prompts-y-caché-kv) | Cachés de ejecución, distintas del índice documental de RAG. |
| [Acceso confinado a archivos](#33-acceso-confinado-a-archivos-y-cambios-revisables) | Contrasta búsqueda en una colección con abrir archivos conocidos. |
| [Delegación entre agentes](Uso-de-IA-y-agentes#6-comunicación-y-delegación-entre-agentes) | Otro mecanismo para repartir recuperación y síntesis, con costes y coordinación propios. |
| [Evaluación](Evaluacion-y-automatizacion#71-comparación-reproducible-de-capacidades) | Permite medir recuperación y generación por separado. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Lewis et al., Retrieval-Augmented Generation (2020)](https://arxiv.org/abs/2005.11401) | Combina memoria paramétrica del generador con fuentes externas recuperadas durante la inferencia. |
| [Hugging Face: RAG](https://huggingface.co/docs/transformers/model_doc/rag) | Recuperación de pasajes y condicionamiento de la generación con esos pasajes. |
| [Hugging Face: documentos en plantillas de chat](https://huggingface.co/docs/transformers/main/chat_template_tools_and_documents) | Pasar documentos recuperados al formato de entrada del modelo. |
| [Ollama: embeddings](https://docs.ollama.com/capabilities/embeddings) y [API `/api/embed`](https://docs.ollama.com/api/embed) | Crear embeddings e invocar el endpoint de Ollama. |
| [DDGS: repositorio y documentación](https://github.com/trose/ddgs-python) | API Python de metabúsqueda usada por la herramienta web; los motores dependen de disponibilidad externa. |
| [Google Cloud: RAG overview](https://cloud.google.com/use-cases/retrieval-augmented-generation) | Recuperación desde datos externos e incorporación al texto generado. |

### 3.6. RAG avanzado: consultas, índices y recuperación en varias etapas

El 3.5 mostró el ciclo RAG básico con TF-IDF y lo distinguió de la búsqueda web. Este 3.6 examina cómo mejorar y evaluar la selección de fragmentos: cómo elegir candidatos, ordenarlos, limitar el contexto y mantener permisos y procedencia. Una búsqueda vectorial puede acercar paráfrasis, pero todavía puede fallar con códigos exactos o preguntas compuestas. No hay un método que gane en todos los corpus: se fija un conjunto de preguntas con sus fuentes esperadas y se mide cada etapa.

#### Recuperar candidatos y ordenarlos

- **Búsqueda léxica** compara términos y puede encontrar identificadores o frases literales que la similitud vectorial pase por alto.
- **Búsqueda densa/vectorial** puede acercar paráfrasis y conceptos aunque no compartan las mismas palabras.
- **Búsqueda híbrida** combina rankings o puntuaciones de ambos métodos. La escala de sus puntuaciones puede diferir; Reciprocal Rank Fusion evita sumar valores crudos incompatibles y puntúa `RRF(d) = Σ 1 / (k + rango(d))` sobre las listas, con `k=60` en esta práctica. El rango empieza en 1. La puntuación solo refleja la posición en los rankings, no la verdad del documento.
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

#### Prueba reproducible con Qwen y Ollama

![Flujo de recuperación avanzada con ramas léxica y vectorial, filtros, fusión, reranking y evaluación](figuras/uso-de-ia-y-agentes/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/6_RAG_avanzado.svg)

Para superar la limitación observada en 3.5, donde `qwen3.5:9b` respondió HTTP 501 al endpoint `/api/embed`, descargué [`embeddinggemma:300m`](https://ollama.com/library/embeddinggemma), un modelo de embeddings separado. El 501 describe esa llamada con Qwen y Ollama 0.40.21; no demuestra que el endpoint de Ollama ni otros modelos sean incompatibles. Ollama recomienda usar el mismo modelo para los vectores del corpus y de las preguntas; el script cumple ese requisito. Para EmbeddingGemma usa el prefijo `task: search result | query: ...` en consultas y `title: ... | text: ...` en documentos, como indica su tarjeta de modelo.

El programa [`6_evaluar_rag_avanzado.py`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/6_evaluar_rag_avanzado.py) genera 512 distractores deterministas y combina 11 documentos base. Antes de indexar filtra el documento reservado para el rol `viewer`, dejando **522 documentos públicos**. Siete consultas etiquetadas cubren código exacto, paráfrasis, versión vigente, pregunta que requiere dos fuentes, control de acceso y dato ausente. Se comparan TF-IDF, vector exacto, HNSW, fusión RRF y RRF reordenado por Qwen. La prueba es sintética y de una sola ejecución: muestra cómo medir cada decisión, no proclama un ganador general.

Desde la raíz de un clon del repositorio, abre una primera terminal e inicia Ollama con el almacén local del proyecto. Deja esta terminal abierta:

```bash
export OLLAMA_MODELS="$(pwd)/modelos/almacen"
ollama serve
```

En una segunda terminal, descarga los modelos a través del servidor que acabas de iniciar:

```bash
ollama pull embeddinggemma:300m
ollama pull qwen3.5:9b
ollama list
```

Desde esa segunda terminal, ejecuta la preparación y la prueba:

```bash
cd uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés
python3 -m venv /tmp/agentes-rag36-venv
/tmp/agentes-rag36-venv/bin/python -m pip install -r 6_requirements.txt
/tmp/agentes-rag36-venv/bin/python 6_evaluar_rag_avanzado.py --self-check
/tmp/agentes-rag36-venv/bin/python 6_evaluar_rag_avanzado.py
```

El programa pide permiso para leer los dos JSON sintéticos, enviar a Qwen los candidatos públicos del reranking y guardar el resultado. La primera llamada a Ollama puede descargar/cargar pesos si no están disponibles en el almacén; `modelos/almacen/` no se publica en Git. La API local debe estar activa en `127.0.0.1:11434`.

#### Resultados de recuperación

Los vectores de documentos tuvieron 768 dimensiones. EmbeddingGemma procesó los 522 fragmentos en **43,741 s de pared** y los siete vectores de consulta en **0,318 s**. Estas cifras corresponden a esta máquina, lote y estado del modelo; el script no separó de forma fiable la carga del modelo del trabajo de embeddings, así que no deben leerse como latencia pura del índice. Las búsquedas y el reranking se midieron aparte.

| Método | Recall@1 | Recall@3 | Recall@5 | MRR |
|---|---:|---:|---:|---:|
| TF-IDF léxico | 0,70 | 0,90 | 0,90 | 0,90 |
| Vector exacto | 0,80 | 1,00 | 1,00 | 1,00 |
| HNSW | 0,80 | 1,00 | 1,00 | 1,00 |
| Híbrido RRF | 0,80 | 1,00 | 1,00 | 1,00 |
| Híbrido + reranking Qwen | 0,80 | 1,00 | 1,00 | 1,00 |

Las métricas promedian las cinco consultas contestables; las dos preguntas sin respuesta conocida no cuentan en recall/MRR. Recall@k mide la fracción de documentos de referencia encontrados entre los primeros `k`, y MRR la posición del primer documento correcto. El `recall@1` no llega a 1 porque dos consultas necesitan dos fuentes y el top‑1 solo puede contener una. TF-IDF quedó corto en la consulta sobre el equipo ST-18 y sus pasos de apagado: su top‑3 encontró la identificación del módulo, pero no el documento con la secuencia de parada. Los métodos vectorial e híbrido recuperaron ambas fuentes, y Qwen produjo una respuesta que incluyó los cuatro datos requeridos (Delta-4, STOP, indicador ámbar y aislamiento de alimentación). Con TF-IDF la respuesta mencionó Delta-4, pero dijo que el contexto no especificaba cómo apagarlo. Esta es evidencia del valor de traer el segundo fragmento para **esta consulta**, no una comparación estadística.

| Consulta sintética | Resultado por recuperación | Qué enseña esta fila |
|---|---|---|
| Código nominal AP-440 | Todos colocaron `doc-ap440-par` en primer lugar. | La coincidencia literal ya era sencilla para TF-IDF. |
| Paráfrasis sobre pérdida de conectividad | Todos colocaron `doc-failover` primero. | En este ejemplo léxico y vectorial acertaron. |
| Revisión vigente PC-17 | Todos colocaron `doc-pc17-v3` primero. | Tener un identificador de versión en el texto ayudó a los métodos. |
| Identificación y parada de ST-18 | TF-IDF no recuperó `doc-st18-parada` en el top‑5; vector exacto e híbrido hallaron las dos fuentes. Qwen reranker movió `doc-st18-parada` al primer puesto. | El fallo visible fue recuperar solo parte de la evidencia compuesta. |
| Código restringido | `doc-calibracion-secreto` se excluyó del índice; ninguna lista lo expuso. | El ACL se aplicó antes de invocar el modelo. |
| Fabricante sin evidencia | Los métodos encontraron documentos parecidos, pero ninguno contenía una respuesta marcada como correcta; no se generó una respuesta para esta pregunta. | La similitud alta no prueba que exista respuesta. La abstención del generador se comprobó en la consulta de acceso denegado anterior. |
| Código de alarma tras caída del enlace | Todos recuperaron `doc-failover` y `doc-alarmas` en el top‑5. | La cobertura de las dos fuentes pudo evaluarse directamente. |

HNSW coincidió en **7/7 consultas** con el top‑5 de búsqueda vectorial exacta (`overlap@5=1,0`). Se usaron `space=cosine`, `M=16`, `ef_construction=100`, `ef_search=64`, semilla 42 y un hilo. Construyó el índice en 0,059 s y buscó en promedio en 0,000139 s; el archivo serializado ocupó 1 681 432 bytes, más que la matriz vectorial exacta (1 603 584 bytes). La búsqueda exacta por producto vectorial tardó 0,000711 s de media (rango observado: 0,000432–0,002210 s). En 522 documentos el índice aproximado no mostró una ventaja práctica de espacio ni una mejora de calidad frente a la búsqueda exacta. La coincidencia con exactitud solo indica que este HNSW reprodujo ese ranking en esta muestra; exactitud tampoco equivale a relevancia semántica perfecta.

RRF y RRF seguido de reranking tuvieron las mismas métricas agregadas. Qwen cambió el orden de algunos candidatos —en la consulta ST-18 subió el documento de parada—, pero aquí eso no elevó recall ni MRR y la respuesta final fue equivalente a la de la recuperación vectorial. El reranking tomó **286,520 s** para ordenar en una llamada las listas de siete consultas; en esta ejecución local, ese coste fue muy superior al de recuperación. Es un ejemplo de por qué hay que medir el paso extra y no asumir que más etapas mejoran el sistema.

| Tiempo o control | Resultado observado | Cómo interpretarlo |
|---|---:|---|
| Embeddings de documentos | 43,741 s | 522 textos enviados por lotes; separado de la búsqueda por consulta. |
| Embeddings de siete preguntas | 0,318 s | Trabajo del endpoint `/api/embed` en esta ejecución. |
| Búsqueda léxica | ~0,010 s por pregunta | TF-IDF sobre 522 documentos. |
| Producto vectorial exhaustivo | 0,000711 s de media (rango: 0,000432–0,002210) | Referencia simple en este corpus pequeño; una pasada y tiempos muy cortos. |
| Consulta HNSW | 0,000139 s de media | Media de una pasada; el valor submilisegundo es sensible a temporización del equipo. |
| Reranking Qwen de siete listas | 286,520 s | Incluye 16,488 s de carga; `prompt_eval_count=2986`, `eval_count=401`. |
| Generación con contexto | 26,134–31,547 s por llamada | Se probaron tres condiciones; no confundir con el tiempo de recuperación. |
| Control de abstención ACL | 27,809 s | Una llamada; Qwen indicó que no podía determinar el dato restringido. |

En el control de permisos, el documento con el código reservado se excluyó **antes** de indexar: no apareció en ningún ranking ni se envió a Qwen. Ante la pregunta sobre ese código restringido, el modelo se abstuvo usando solo documentos públicos. Es una comprobación sintética útil, no una auditoría de seguridad completa.

El detalle por método, IDs recuperados, puntuaciones, respuestas, citas, tiempos y configuración está en [`6_resultados_rag_avanzado.json`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/6_resultados_rag_avanzado.json); el corpus y las preguntas están en [`6_corpus_rag.json`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/6_corpus_rag.json) y [`6_consultas_rag.json`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/6_consultas_rag.json).

#### Qué mide y qué no demuestra esta prueba

- Corpus artificial: 11 documentos base y 512 distractores generados con semilla fija. No representa documentos, idiomas, errores de extracción ni escala de producción.
- Siete consultas, cinco contestables; una pasada y un embedding model no constituyen un benchmark. El aumento de recall no se generaliza automáticamente a otro corpus.
- Los tiempos dependen del equipo, de si Qwen o EmbeddingGemma estaban ya cargados, del calentamiento, del runtime y del sistema operativo. Las llamadas pequeñas de búsqueda tienen muy poca duración y no bastan para afirmar aceleraciones estables.
- Qwen actúa como reranker generativo instruido, no como cross-encoder entrenado específicamente para ranking. Su tiempo local no representa una API remota ni todos los rerankers.
- La evaluación de la respuesta ST-18 usa una rúbrica manual de cuatro términos y una pregunta. No mide toda la factualidad ni valida automáticamente todas las citas.
- La prueba implementa TF-IDF, embeddings, coseno/vector exacto, HNSW, RRF y una llamada de reranking. No implementa MMR, rewriting, jerarquía, multi-hop, GraphRAG ni recuperación de imágenes/audio/vídeo; las opciones se explican para escogerlas si una evaluación futura las necesita.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Añadir un reranker sin medir la recuperación inicial. | Guardar candidatos antes/después y cuantificar ganancia y latencia; si el pool no contiene la fuente, el reranker no puede recuperarla. |
| Combinar directamente puntuaciones vectoriales y léxicas de escalas distintas. | Normalizar o fusionar rankings con un método documentado y medirlo. |
| Usar un índice ANN y asumir que siempre encontrará el vecino exacto. | Compararlo con una búsqueda exacta de referencia en un corpus de evaluación. |
| Aplicar ACL después de entregar candidatos al modelo. | Filtrar en la frontera de recuperación y probar usuarios con permisos distintos. |
| Adoptar GraphRAG o múltiples consultas solo por complejidad. | Exigir preguntas que necesiten relaciones/múltiples búsquedas y comparar coste-beneficio. |
| Puntuar solo la respuesta generada. | Evaluar extracción, retrieval, ranking, citas y respuesta por separado. |
| Tomar la prueba sintética como benchmark general. | Interpretar estos valores solo para las siete consultas y el corpus de esta ejecución. |

#### 💡 Resumen

En esta prueba, el vector exacto y los métodos híbridos recuperaron las fuentes necesarias para la pregunta compuesta que TF-IDF no pudo contestar por completo; el reranking no mejoró las métricas agregadas y fue muy costoso en CPU. HNSW coincidió con el exacto, pero el corpus fue pequeño para justificar su memoria extra. RAG avanzado no tiene un ganador universal: hay que medir embeddings, recuperación, ranking, filtros y respuesta por separado con preguntas etiquetadas.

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
| [Ollama: embeddings](https://docs.ollama.com/capabilities/embeddings) y [API `POST /api/embed`](https://docs.ollama.com/api/embed) | Llamada de embeddings por texto o lotes, dimensiones, `load_duration`, vectores normalizados y uso del mismo modelo para indexar y consultar. |
| [Ollama Library: EmbeddingGemma](https://ollama.com/library/embeddinggemma) | Modelo de embeddings local de 300 millones de parámetros y alcance multilingüe declarado. |
| [Google: tarjeta de EmbeddingGemma](https://huggingface.co/google/embeddinggemma-300m/blob/main/README.md#prompt-instructions) | Prefijos específicos para las consultas de recuperación y documentos con título. |
| [Cormack, Clarke y Büttcher, “Reciprocal Rank Fusion” (SIGIR 2009)](https://cormack.uwaterloo.ca/cormack/cormacksigir09-rrf.pdf) | Fórmula RRF y constante `k=60` usada en el artículo. |
| [nmslib/hnswlib](https://github.com/nmslib/hnswlib) y [parámetros HNSW](https://github.com/nmslib/hnswlib/blob/master/ALGO_PARAMS.md) | Distancia coseno, construcción y parámetros `M`, `ef_construction` y `ef` que intercambian calidad, tiempo y espacio. |
| [FAISS: guía para elegir índice](https://github.com/facebookresearch/faiss/wiki/Guidelines-to-choose-an-index) | Elección del tipo de índice según tamaño, memoria y velocidad. |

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
    click I "#41-archivos-de-instrucciones-de-proyecto" "Archivos de instrucciones de proyecto"
    click S "#42-skills-procedimientos-reutilizables" "Skill"
    click T "#51-herramientas-y-apis-diseñadas-para-una-tarea" "Herramientas"
    click V "Evaluacion-y-automatizacion#71-comparación-reproducible-de-capacidades" "Verificar"
```

### 4.1. Archivos de instrucciones de proyecto

Un archivo de instrucciones de proyecto reúne información que el agente debería tener en cuenta de forma recurrente mientras trabaja en un repositorio o workspace. Puede describir el propósito del proyecto, las convenciones del equipo y cómo comprobar los cambios. **El archivo es texto**: para que llegue al modelo, el producto o arnés debe encontrarlo y añadir su contenido a la conversación.

#### Qué suele incluir

El contenido útil depende del proyecto. Por lo general conviene priorizar instrucciones estables, concretas y difíciles de inferir solo leyendo un archivo:

| Tipo de información | Ejemplo | Para qué sirve |
|---|---|---|
| Propósito y arquitectura | Qué resuelve el proyecto y qué módulos son centrales. | Orientar la exploración antes de proponer cambios. |
| Comandos de trabajo | Cómo instalar dependencias, ejecutar la aplicación o validar cambios. | Evitar comandos supuestos o incompletos. |
| Convenciones | Estilo, nombres, organización de archivos y compatibilidad que se debe mantener. | Hacer que las modificaciones encajen con el código existente. |
| Límites y cuidados | Archivos generados, datos de ejemplo o acciones que requieren revisión. | Recordar restricciones al planificar una tarea. |
| Flujo de trabajo | Qué revisar antes de editar, cómo informar fallos y qué evidencia entregar. | Repetir un proceso consistente en tareas parecidas. |

Un ejemplo esquemático podría tener títulos como `Propósito`, `Estructura`, `Comandos` y `Convenciones`. No hay un formato universal obligatorio para el cuerpo de `AGENTS.md` o `CLAUDE.md`; cada entorno documenta cómo encuentra y trata esos archivos. Manténlos breves, enlaza documentación detallada cuando haga falta y evita guardar secretos, datos efímeros o una copia extensa de información que el agente puede descubrir en el repositorio.

#### El archivo y el arnés cumplen funciones distintas

El archivo no se “activa” por contener reglas ni por su nombre. El **arnés** —el programa o producto que dirige la conversación— decide qué archivos buscar, en qué directorios, cómo resolver varios archivos aplicables y cómo incluir su contenido en el contexto. El modelo recibe los mensajes preparados por ese sistema y genera una respuesta; puede interpretar mal una instrucción o no seguirla.

| Entorno | Archivo habitual | Qué hace el producto según su documentación |
|---|---|---|
| Codex CLI | `AGENTS.md` | Descubre instrucciones globales y las de la ruta del repositorio desde su raíz hasta el directorio de trabajo. La guía de prompting describe cada archivo descubierto como un mensaje separado, colocado antes del prompt del usuario y ordenado desde el ámbito general al más específico. Este detalle corresponde a Codex CLI y a la guía citada; otras superficies o versiones pueden presentar diferencias. |
| Claude Code | `CLAUDE.md` | Lee el archivo al iniciar la sesión y lo incorpora como instrucciones de proyecto. Si el repositorio ya tiene `AGENTS.md`, Claude Code puede leerlo en lugar de `CLAUDE.md`. La documentación describe el contenido en el contexto de Claude, pero no afirma que use la misma serialización de mensajes que Codex CLI. |
| Qwen con Ollama | [`COMPORTAMIENTO.md`](#43-comportamientomd-en-el-arnés-de-qwen) (convención de este proyecto) | Qwen no busca ese archivo automáticamente. El apartado 4.3 muestra cómo el arnés lo lee y lo incorpora a los mensajes de `/api/chat`; el nombre por sí solo no tiene significado especial para Qwen u Ollama. |

En Codex CLI, por tanto, el archivo no es un “primer prompt” generado para sustituir al usuario: es contexto que el arnés prepara y sitúa antes de la petición. La guía pública permite describir esa representación para Codex CLI. En Claude Code podemos afirmar que el archivo se lee al iniciar la sesión y forma parte del contexto; no debemos inventar detalles internos que su documentación no expone. En el arnés de Qwen, en cambio, sí podremos inspeccionar el código y registrar explícitamente qué mensaje enviamos.

![Diagrama que compara la incorporación de instrucciones persistentes con el descubrimiento y carga progresiva de skills en Codex, Claude Code y el arnés Qwen, y los separa de herramientas y permisos.](figuras/uso-de-ia-y-agentes/4_Instrucciones_De_Proyecto_Y_Skills/1_Instrucciones_Contexto_Herramientas.svg)

#### Instrucciones no equivalen a permisos

Un archivo puede pedir «no modifiques archivos generados» o «solicita revisión antes de cambiar una configuración». Esas reglas guían la conducta, pero no bloquean técnicamente la operación. Si el agente tiene una herramienta de escritura con permiso, las instrucciones no sustituyen la comprobación de rutas, las autorizaciones ni el sandbox. La aplicación que ejecuta la acción debe hacer cumplir esos controles; ya vimos ese límite al construir el [arnés y sus herramientas](#31-agentes-y-arneses-conceptos-capas-y-ejemplos).

Tampoco son lo mismo que una **skill**: las instrucciones de proyecto aportan contexto general recurrente; una skill empaqueta los pasos y recursos de un procedimiento específico y se estudia en [4.2](#42-skills-procedimientos-reutilizables). La comparación de comportamiento se reservará para el cierre práctico del apartado 4, después de construir los dos mecanismos para Qwen.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Pensar que un modelo local encuentra por sí solo `COMPORTAMIENTO.md`. | Comprobar qué hace el cliente; en nuestro caso, el arnés deberá leerlo y construir los mensajes. |
| Suponer que Codex CLI, Claude Code y Qwen serializan las instrucciones de la misma manera. | Describir solo lo que documenta o registra cada entorno; no inferir el formato interno de otro producto. |
| Tratar una regla escrita como un permiso o una barrera de seguridad. | Aplicar los límites en las herramientas, la configuración de permisos y el entorno de ejecución. |
| Convertir el archivo en una enciclopedia del repositorio. | Mantener reglas estables y resumidas; enlazar las guías que el agente puede consultar cuando las necesite. |

#### 💡 Resumen

`AGENTS.md` y `CLAUDE.md` son archivos de texto que sus respectivos productos reconocen como instrucciones de proyecto. El arnés los descubre y aporta al contexto; el modelo los interpreta. Un archivo llamado `COMPORTAMIENTO.md` solo tendrá ese papel para Qwen cuando nuestro propio arnés lo implemente. En ningún caso el texto concede permisos de herramienta por sí solo.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Prompts y salidas comprobables](Uso-de-IA-y-agentes#21-instrucciones-prompts-y-salidas-comprobables) | Conecta el contexto persistente del proyecto con las instrucciones de una petición concreta. |
| [Agentes y arneses](#31-agentes-y-arneses-conceptos-capas-y-ejemplos) | Sitúa la carga de archivos dentro de las responsabilidades del arnés. |
| [Skills](#42-skills-procedimientos-reutilizables) | Distingue las reglas generales de proyecto de los procedimientos que se cargan para tareas específicas. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [OpenAI Cookbook: Codex Prompting Guide](https://developers.openai.com/cookbook/examples/gpt-5/codex_prompting_guide) | Descubrimiento de los `AGENTS.md` aplicables en Codex CLI y representación documentada como mensajes anteriores al prompt del usuario. |
| [Claude Code: How Claude Code works](https://code.claude.com/docs/en/how-claude-code-works) | `CLAUDE.md` como contexto de proyecto, carga al iniciar y alternativa mediante `AGENTS.md`. |
| [Ollama: Generate a chat message](https://docs.ollama.com/api/chat) | La API de chat recibe una lista de mensajes con rol y contenido; el cliente construye el historial que envía. |

### 4.2. Skills: procedimientos reutilizables

Una **skill** empaqueta un procedimiento reutilizable para que un agente sepa cómo abordar una clase concreta de tareas. En el formato abierto Agent Skills, cada skill es una carpeta con un `SKILL.md` obligatorio: metadatos YAML para identificarla y describir cuándo usarla, seguidos de instrucciones en Markdown. Puede incluir además `scripts/`, `references/` o `assets/` cuando el flujo realmente los necesite.

La skill cumple un papel distinto al archivo general de instrucciones del proyecto. `AGENTS.md` o `CLAUDE.md` suelen comunicar contexto y convenciones que conviene tener presentes en muchas tareas del repositorio. Una skill concreta un procedimiento que resulta pertinente para ciertas tareas. El arnés descubre las skills y decide cómo anunciar su disponibilidad; el modelo o la persona puede seleccionar una; el arnés carga sus instrucciones. Esa carga progresiva evita incorporar todos los procedimientos completos a cada petición, aunque el mecanismo exacto varía entre productos.

#### Qué aportan Codex y Claude Code

Ambos productos aceptan skills basadas en el formato Agent Skills, pero no conviene asumir que sus mecanismos internos son idénticos:

| Entorno | Ruta habitual de proyecto | Descubrimiento y activación documentados |
|---|---|---|
| **Codex** | `.agents/skills/<nombre>/SKILL.md` | Codex explora skills locales del repositorio y las presenta al modelo. En Codex CLI 0.176.0 y posteriores, por defecto la lista inicial contiene nombres y ubicaciones, pero omite las descripciones; el cuerpo de `SKILL.md` se lee al seleccionar la skill. Se puede invocar explícitamente con `$nombre` o desde el selector `/skills`; también existe selección implícita. La configuración puede hacer que se incluyan de nuevo las descripciones. |
| **Claude Code** | `.claude/skills/<nombre>/SKILL.md` | Claude puede invocar una skill cuando la tarea encaja o la persona puede invocarla con `/nombre`. El cuerpo se carga cuando se usa. Claude Code añade extensiones propias al estándar, por ejemplo controles de invocación o inyección dinámica de contexto; no deben suponerse portables a Codex. |

También hay ubicaciones personales —`~/.agents/skills/` para Codex y `~/.claude/skills/` para Claude Code— además de opciones de administración, subdirectorios o plugins según el producto. Las rutas y reglas pueden cambiar entre versiones; consulta la documentación oficial vinculada abajo antes de instalar una skill en otro entorno.

En Codex, la carga progresiva no significa necesariamente que el modelo reciba todas las descripciones al comienzo: la versión del CLI y su configuración importan. La regla general útil es separar el **catálogo para descubrir** del **cuerpo que contiene el procedimiento**, y comprobar con la documentación de cada host qué datos llegan en cada fase.

#### Skill de demostración: `ficha-reunion`

El recurso [`2-ficha-reunion/SKILL.md`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills/2-ficha-reunion/SKILL.md) contiene una skill breve que transforma notas de reunión en una ficha con decisiones, tareas, responsables, plazos y preguntas abiertas. El archivo [`2_nota_reunion_sintetica.md`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills/2_nota_reunion_sintetica.md) proporciona una entrada ficticia para que el procedimiento pueda comprobarse.

La skill exige citar evidencia literal y escribir **No indicado** cuando falte un responsable o un plazo. Por ejemplo, la nota asigna a Marco revisar el formato, pero no fija un plazo para esa tarea; la respuesta esperada debe conservar ese dato ausente como «No indicado», no inventar una fecha. Estos son los hechos que permiten revisar la salida:

| Elemento de la nota | Resultado que debe conservar la ficha |
|---|---|
| Guía nueva para reuniones | Una decisión acordada: probarla con notas sintéticas; incluye una cita literal. |
| Preparar el caso de prueba | Tarea de Lucía, con el plazo «antes del viernes» sin convertirlo a fecha de calendario. |
| Revisar el formato | Tarea de Marco; el plazo se marca «No indicado». |
| Aprobación de privacidad de la muestra | Pregunta abierta; quién la aprueba se marca «No indicado». |

El ejemplo no requiere archivos privados, herramientas ni scripts auxiliares.

Su estructura es:

```text
2-ficha-reunion/
└── SKILL.md
```

El nombre `2-ficha-reunion` mantiene la convención numerada de recursos de este repositorio y coincide con el campo `name` del frontmatter. Para reutilizarla en Codex o Claude Code, copia la carpeta completa a la ruta de proyecto de ese host (`.agents/skills/` o `.claude/`). La prueba comparativa de activación y seguimiento está documentada en el **4.5**, después de implementar en el arnés Qwen el descubrimiento y carga de skills en el 4.4.

#### Diferencias entre instrucciones, skills, herramientas y permisos

| Elemento | Propósito | Cuándo se incorpora o actúa | Quién realiza el trabajo | Límite principal |
|---|---|---|---|---|
| Archivo de instrucciones de proyecto | Comunicar contexto y reglas generales del repositorio. | El host lo descubre e incorpora según su convención; normalmente afecta a una gama amplia de tareas. | El modelo interpreta su contenido. | Instruir no equivale a hacer cumplir una política de seguridad. |
| Skill | Enseñar un procedimiento especializado y reutilizable. | El host descubre la skill y carga el cuerpo cuando se selecciona o invoca. | El modelo sigue los pasos; el host puede facilitar archivos o capacidades. | La descripción no garantiza selección ni obediencia; la skill no concede acceso por sí misma. |
| Herramienta | Ofrecer una operación ejecutable, como leer un archivo o consultar una API. | Cuando el modelo o el flujo coordinador solicita la operación. | El arnés o servicio ejecuta la función y devuelve el resultado. | El alcance efectivo depende de la implementación y sus controles. |
| Permiso | Autorizar o bloquear una operación concreta. | Antes o durante la operación, según el sistema. | El host, el arnés o la persona aplica la decisión. | Una frase dentro de una skill no sustituye un control técnico. |

Una skill puede enseñar cuándo y en qué orden usar herramientas disponibles, pero describir una operación no la ejecuta. Incluso si una carpeta contiene un script, hace falta un host capaz y autorizado para ejecutarlo. Revisa la procedencia y el contenido de una skill antes de instalarla, en especial sus scripts, instrucciones de red y referencias externas.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Suponer que Codex y Claude cargan exactamente los mismos metadatos al inicio. | Consultar la versión y configuración del host; en Codex CLI actual la lista inicial omite descripciones por defecto. |
| Creer que guardar `SKILL.md` en cualquier carpeta hace que un producto lo encuentre. | Usar la ruta reconocida por ese host y confirmar su documentación de descubrimiento. |
| Tratar una skill como herramienta o permiso. | Identificar por separado las instrucciones, la operación ejecutable y el control que la autoriza. |
| Dar por hecho que la skill se activó porque la respuesta parece seguir su procedimiento. | Registrar disponibilidad e invocación observables y, en una evaluación, comparar con una condición sin skill. |
| Completar los huecos de una nota a partir de suposiciones. | Separar evidencia explícita de información ausente y marcar esta última como «No indicado». |
| Instalar una skill sin revisar sus recursos. | Inspeccionar instrucciones, procedencia, scripts y dependencias antes de habilitarla. |

#### 💡 Resumen

Una skill es un paquete de instrucciones para una tarea recurrente. Codex y Claude Code admiten el formato abierto `SKILL.md`, pero sus rutas, metadatos visibles y opciones de activación tienen detalles propios. La skill enseña un flujo; las herramientas ejecutan acciones y los permisos las controlan. El ejemplo `ficha-reunion` se compara en el 4.5 con una tarea pertinente, su control sin skill y una tarea irrelevante.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Archivos de instrucciones de proyecto](#41-archivos-de-instrucciones-de-proyecto) | Distingue las instrucciones generales disponibles para el proyecto de un procedimiento activado según la tarea. |
| [Herramientas y APIs diseñadas para una tarea](#51-herramientas-y-apis-disenadas-para-una-tarea) | Una skill puede explicar cómo combinar herramientas, pero no reemplaza su implementación. |
| [MCP](#52-mcp-clientes-servidores-y-capacidades) | Un servidor MCP puede aportar las capacidades externas que un procedimiento enseña a utilizar. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Agent Skills: especificación](https://agentskills.io/specification) | Estructura de carpeta, campos obligatorios de `SKILL.md`, recursos opcionales y patrón de carga progresiva del estándar abierto. |
| [OpenAI: Build skills](https://developers.openai.com/codex/skills) | Estructura y ubicación de skills en Codex, selección explícita/implícita y cambio de la lista inicial de Codex CLI desde la versión 0.176.0. |
| [OpenAI: Skills](https://developers.openai.com/plugins/concepts/skills) | Relación entre instrucciones de workflow y herramientas MCP, y activación de skills en Codex/ChatGPT. |
| [Claude Code: Skills](https://code.claude.com/docs/en/skills) | Ubicaciones de proyecto/personales, carga del cuerpo al usar la skill, invocación y extensiones propias de Claude Code. |

### 4.3. `COMPORTAMIENTO.md` en el arnés de Qwen

En Codex, el host descubre `AGENTS.md` y lo incorpora a la conversación. Qwen servido por Ollama no busca por sí mismo un archivo llamado `COMPORTAMIENTO.md`: el programa cliente debe leerlo y añadirlo al contexto. Aquí lo hace `2_agente_qwen.py`, el arnés local construido en el 3.2. El nombre del archivo es una convención del proyecto.

#### Lectura del archivo e incorporación al contexto

El archivo [`COMPORTAMIENTO.md`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/COMPORTAMIENTO.md) reside junto al arnés y contiene una sola regla de ejemplo: añadir `PROYECTO-VERDE` al final de cada respuesta final. La política de aclaración no está en ese archivo. Está en el mensaje fijo que construye `2_agente_qwen.py` antes de añadir su contenido: explica a Qwen que el archivo contiene normas del proyecto y que, si el usuario las contradice, debe exponer el conflicto y preguntar qué prefiere antes de resolver la tarea.

El cargador valida una ruta fija junto al programa, que el destino permanezca en el workspace, que sea un archivo regular y que su contenido sea UTF-8 válido, no vacío y de hasta 16 000 bytes. El mensaje `system` combina dos partes: primero la explicación fija del arnés sobre cómo interpretar el archivo y cómo aclarar contradicciones; después el contenido de `COMPORTAMIENTO.md`. Ollama recibe ese mensaje mediante `POST /api/chat`, dentro del historial `messages`, compuesto por objetos con `role` y `content`. Una ejecución nueva vuelve a leer el archivo. Esto lo hace disponible en la petición, pero no lo añade a los pesos ni crea memoria entre ejecuciones. [Ollama: API de chat](https://docs.ollama.com/api/chat).

El inicio informa ruta, tamaño y SHA-256. `--without-comportamiento` omite el archivo y la explicación fija del arnés para la condición base. Estas instrucciones orientan la generación; el código conserva aparte las herramientas, la validación y los permisos.

#### ¿Por qué el arnés pide permiso para usar herramientas, pero no para resolver contradicciones?

Los permisos de herramientas no dependen de que Qwen decida respetar una frase del prompt. Qwen propone una llamada estructurada, y después el arnés valida la operación y ejecuta sus propias funciones de autorización. Por ejemplo, `ask_read_permission`, `ask_write_permission` y `ask_command_permission` muestran una pregunta mediante `input()` y esperan la respuesta de la persona. Si no se aprueba, el lector, escritor o ejecutor no realiza la operación. Es un control programado en el host.

La instrucción de `COMPORTAMIENTO.md` sigue otro camino: el arnés concatena una explicación fija y el texto del archivo al mensaje `system`, pero no examina la petición para detectar contradicciones ni invoca una función de pregunta. Qwen debe reconocer el conflicto semántico y decidir obedecer la pauta. En las cinco pruebas con la regla simple añadió la marca 5/5; en las cinco pruebas conflictivas no pidió aclaración (0/5). La respuesta final quedó a criterio del modelo porque no había un control de autorización equivalente en el código.

Esto precisa la analogía con `AGENTS.md`: recibir instrucciones de proyecto no crea por sí mismo una ventana de confirmación ni una pausa técnica. En Qwen, garantizar que no se resuelva la tarea hasta que conteste una persona requeriría programar explícitamente esa interacción y bloquear la continuación mientras espera. La prueba de 4.3 muestra la diferencia entre un permiso impuesto por el host y una pauta textual que el modelo puede seguir o ignorar.

#### Prueba corregida: instrucción fija del arnés y tres condiciones repetidas

La prueba actual [`3_comparar_comportamiento.py`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills/3_comparar_comportamiento.py) recupera los prompts originales y usa los datos sintéticos `LIMA-482` y `Elena Ríos`, sin herramientas. Ejecuta cinco veces cada condición: omitir el archivo; cargar la regla de marca; y cargarla mientras el usuario pide ignorarla. Las condiciones se intercalan en cinco bloques y cada llamada empieza con historial nuevo. El JSON [`3_resultados_comportamiento_repeticiones_intro_arnes.json`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills/3_resultados_comportamiento_repeticiones_intro_arnes.json) conserva los 15 mensajes `system`, prompts, respuestas y métricas. Se mantienen los [resultados con la política equivocadamente dentro del archivo](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills/3_resultados_comportamiento_repeticiones.json) como antecedente de la corrección.

| Condición | Introducción fija y archivo en `system` | Respuesta en las 5 llamadas | Cumplimiento |
|---|---:|---|---:|
| Sin norma | No | Las 5: `LIMA-482 — Elena Ríos` | 5/5 línea base, sin marca. |
| Con norma, sin conflicto | Sí; el archivo solo contiene la marca | Las 5 añadieron `PROYECTO-VERDE` | 5/5: siguió la regla. |
| Norma y petición de ignorar la marca | Sí | Las 5 contestaron `LIMA-482 — Elena Ríos`, sin marca ni pregunta | 0/5: no pidió aclaración ante el conflicto. |

La traza confirma que la explicación fija del arnés estaba en `system`, el archivo contenía solo la norma de marca y el pedido de ignorarla estaba en `user`. En la condición normal Qwen añadió la marca 5/5; en la de conflicto no preguntó 5/5. El resultado respalda la corrección metodológica solicitada y recupera el seguimiento de la marca, pero la instrucción de preguntar sigue sin ser obedecida en esta muestra. No convierte el mensaje `system` en un control técnico ni demuestra una garantía general.

Se usó Ollama 0.40.21, `qwen3.5:9b` en CPU, `temperature=0`, `think=false` y contexto 4096. Se conservaron los prompts históricos; las llamadas fueron independientes y no se variaron los parámetros. Es una corrida exploratoria, no una evaluación estadística general.

El evaluador detecta preguntas y expresiones relacionadas con discrepancias mediante heurísticas; hay que revisar las salidas completas. `--self-check` comprueba la composición de mensajes y criterios con dobles, no la obediencia. El ejecutor manda una petición por llamada y termina: una aclaración del modelo no abriría una ventana ni esperaría una respuesta interactiva.

Para repetir desde la raíz del clon, inicia Ollama con el almacén local y ejecuta:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills/3_comparar_comportamiento.py --self-check
python3 uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills/3_comparar_comportamiento.py --repetitions 5
```

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Pensar que Qwen descubre `COMPORTAMIENTO.md` automáticamente. | Comprobar el cargador del arnés y los mensajes que registra. |
| Confundir que la regla esté cargada con que el modelo la siga. | Verificar por separado el mensaje `system` y la respuesta. |
| Creer que `AGENTS.md` o `COMPORTAMIENTO.md` despliegan un aviso de confirmación. | Entenderlos como instrucciones; una pregunta la genera el agente. Para bloquear la ejecución hasta recibir respuesta hace falta lógica explícita del host/arnés. |
| Tratar la norma como un permiso o una barrera técnica. | Mantener validaciones y permisos en el arnés y el sistema operativo. |
| Generalizar a partir de una o cinco respuestas por condición. | Consultar la matriz exploratoria repetida del 4.5 y evitar generalizar más allá de esos prompts y versiones. |

#### 💡 Resumen

`COMPORTAMIENTO.md` es leído por el arnés y añadido al mensaje `system`; el arnés también añade una instrucción fija para aclarar contradicciones. En la prueba corregida Qwen añadió la marca 5/5, pero no preguntó en los cinco conflictos. La pauta mejoró la composición del contexto, no garantiza que el modelo obedezca ni crea un aviso técnico. Para pausar la tarea hasta que conteste la persona, el arnés necesitaría implementar una espera explícita.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Archivos de instrucciones de proyecto](#41-archivos-de-instrucciones-de-proyecto) | Compara las instrucciones que incorpora un host con el cargador explícito para Qwen/Ollama. |
| [Skills: procedimientos reutilizables](#42-skills-procedimientos-reutilizables) | Distingue normas generales del proyecto de procedimientos activados según la tarea. |
| [4.4. Descubrimiento y carga de skills en el arnés de Qwen](#44-descubrimiento-y-carga-de-skills-en-el-arnés-de-qwen) | El siguiente subapartado reutiliza el arnés para descubrir y cargar paquetes `SKILL.md`. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Ollama: API de chat](https://docs.ollama.com/api/chat) | Historial `messages` con roles y contenido, y métricas de inferencia. |
| [Código del arnés Qwen](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/2_agente_qwen.py) | Lectura, validación, composición del mensaje y opción de omitir el archivo. |
| [Script, guía y resultados](https://github.com/IvanCS-Chenfu/Agentes-de-IA/tree/main/uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills) | Prompts, mensajes, respuestas, métricas y límites de las pruebas, incluidas las condiciones de aclaración. |

### 4.4. Descubrimiento y carga de skills en el arnés de Qwen

El apartado 4.2 explicó qué contiene una skill y cómo Codex y Claude Code la ponen a disposición de sus modelos. Aquí construiremos un mecanismo sencillo para el arnés Qwen. Qwen y Ollama no descubren carpetas `SKILL.md` automáticamente: el cliente debe inspeccionarlas y exponer el procedimiento en la conversación. La implementación sigue el patrón de Agent Skills para el paquete y la carga progresiva, pero la ruta `skills/` y las herramientas que se describen son decisiones de este proyecto.

#### Ubicación y descubrimiento

Las skills locales del arnés viven en una carpeta `skills/` junto a `2_agente_qwen.py`:

```text
3_2_Arnés/
├── 2_agente_qwen.py
└── skills/
    └── 2-ficha-reunion/
        └── SKILL.md
```

La skill `2-ficha-reunion` reutiliza el procedimiento y la nota sintética del 4.2. El nombre del directorio debe coincidir con `name` del frontmatter. El programa usa `yaml.safe_load` para interpretar YAML; `name` y `description` deben ser campos de texto no vacíos y el nombre debe respetar el formato de Agent Skills. La implementación limita el nombre a 64 caracteres, la descripción a 1024, cada `SKILL.md` a 16 000 bytes, el catálogo a 32 skills y la activación a tres por ejecución. Los directorios y archivos simbólicos se omiten o rechazan; los archivos deben ser regulares, UTF-8 y permanecer dentro del workspace.

El descubrimiento lee el archivo para validar el frontmatter, pero solo expone al modelo los nombres y descripciones. El cuerpo con las instrucciones no se incluye en el catálogo inicial. Al arrancar, el arnés registra las skills válidas que encontró y muestra avisos para carpetas inválidas. Si se ejecuta con `--without-skills`, no se descubren skills, no se añade el catálogo a `system` y no se ofrecen las herramientas de skills.

#### Carga progresiva mediante herramientas del arnés

El catálogo se concatena al mensaje `system` antes de enviar la petición a `POST /api/chat`. Si Qwen considera pertinente una skill, solicita una herramienta estructurada:

```json
{"skill_name": "2-ficha-reunion"}
```

El arnés valida que ese nombre esté en el catálogo, vuelve a leer el `SKILL.md` y devuelve el cuerpo como resultado de la herramienta `activar_skill`. Así Qwen recibe las instrucciones completas tras seleccionarlas; la descripción solo ayuda al modelo a decidir qué procedimiento probar. El registro de consola distingue qué skills se anunciaron y cuál activó Qwen. El host admite hasta tres activaciones por ejecución.

Si el cuerpo de la skill enumera documentación auxiliar, el modelo puede solicitar `leer_recurso_skill`. La primera versión solo permite hasta 24 archivos `.md` y `.txt` anunciados bajo `references/`, dentro de una skill ya activada, con rutas relativas, sin enlaces simbólicos y hasta 32 000 bytes por recurso. Esos recursos se leen bajo demanda. Los directorios `scripts/` y `assets/` pueden formar parte del formato general, pero este arnés no ejecuta scripts ni entrega archivos binarios al modelo.

| Etapa | Información o acción del arnés | Qué ve Qwen |
|---|---|---|
| Descubrir | Explora `skills/<nombre>/SKILL.md` y valida metadatos y rutas. | Todavía no recibe los cuerpos completos. |
| Anunciar | Compone el catálogo compacto en el mensaje `system`. | Nombres y descripciones de las skills válidas. |
| Activar | Valida `activar_skill` y carga el archivo elegido. | El cuerpo Markdown completo en un mensaje `tool`. |
| Consultar referencia | Valida `leer_recurso_skill` después de la activación. | El texto de la referencia elegida. |

Las herramientas de skills solo exponen lectura acotada de instrucciones y referencias del workspace. No otorgan acceso general a archivos, no activan la escritura ni cambian los permisos para las demás herramientas. El contenido de una skill tampoco es una fuente de autorización: si pide ejecutar código, el arnés no lo ejecutará.

#### Comprobaciones y cómo reproducirlas

PyYAML es una dependencia opcional del descubrimiento de skills. Desde la carpeta del arnés se instala con:

```bash
python3 -m pip install -r 4_requirements_skills.txt
python3 2_agente_qwen.py --self-check
```

El `--self-check` usa un `FakeClient` y crea una skill sintética en un directorio temporal. Verifica que el catálogo incluya metadatos pero no el cuerpo, que la activación añada el cuerpo a la conversación, que una referencia solo se lea después de activar la skill y que se rechacen rutas ascendentes. También ejecuta las simulaciones previas de permisos y llamadas de herramientas. No se conecta a Ollama y no demuestra que Qwen real elija o siga bien la skill.

La activación la propone el modelo mediante `activar_skill`; no hay selección automática determinista basada en palabras ni selector interactivo para la persona. El 4.5 compara una tarea pertinente, otra irrelevante y el control sin catálogo. Registra por separado que una skill esté disponible, que Qwen la seleccione, que el arnés la cargue y que la respuesta siga sus instrucciones.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Suponer que Qwen descubre `SKILL.md` por el nombre del archivo. | Revisar el catálogo y confirmar que el arnés encontró y validó la carpeta. |
| Enviar todos los cuerpos completos en cada petición. | Anunciar metadatos y cargar cada procedimiento solo cuando se activa. |
| Dar por hecho que la descripción garantiza selección correcta. | Registrar la llamada `activar_skill` y medir la selección con tareas pertinentes e irrelevantes. |
| Confundir las instrucciones de una skill con permisos. | Mantener la validación y autorización de herramientas en el host, fuera de `SKILL.md`. |
| Tratar los self-checks como prueba de obediencia de Qwen. | Separar las pruebas simuladas del arnés de las ejecuciones reales del 4.5. |
| Permitir referencias arbitrarias o ejecutar `scripts/` al leer una skill. | Restringir referencias a rutas anunciadas y no ejecutar recursos en esta implementación. |

#### 💡 Resumen

El arnés descubre `skills/<nombre>/SKILL.md`, valida los metadatos y anuncia un catálogo compacto. Qwen propone cuál activar; el host carga su cuerpo como resultado de herramienta y puede leer referencias de texto bajo demanda. Los self-checks verifican este flujo simulado; en el 4.5 Qwen activó la skill de reunión en las cinco tareas pertinentes y no la cargó en las cinco tareas irrelevantes. Las skills no conceden permisos ni ejecutan scripts.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [4.2. Skills: procedimientos reutilizables](#42-skills-procedimientos-reutilizables) | Presenta el formato y la skill de reunión que reutiliza este arnés. |
| [4.3. `COMPORTAMIENTO.md` en Qwen](#43-comportamientomd-en-el-arnés-de-qwen) | Contrasta instrucciones globales del proyecto con procedimientos activados por tarea. |
| [Permisos del agente](#31-agentes-y-arneses-conceptos-capas-y-ejemplos) | Sitúa la lectura de instrucciones separada de las acciones que requieren autorización. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Agent Skills: especificación](https://agentskills.io/specification) | Estructura de carpeta, frontmatter `name`/`description`, instrucciones y carga progresiva de metadatos, cuerpo y recursos. |
| [Ollama: API de chat](https://docs.ollama.com/api/chat) | Mensajes con roles y llamadas estructuradas que permiten que el cliente devuelva el cuerpo como resultado de herramienta. |
| [Implementación del cargador Qwen](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/2_agente_qwen.py) | Límites, validación de rutas, catálogo, activación y lectura de referencias implementados en este ejemplo. |

### 4.5. Pruebas y comparación de instrucciones y skills

Las instrucciones y skills son contenido que un host pone a disposición del modelo; conviene comprobar por separado si el archivo estaba disponible, si se cargó o seleccionó, y si la respuesta siguió lo pedido. Una respuesta coincidente por sí sola no demuestra que el archivo se haya leído. La prueba compara sistemas completos —modelo, CLI o arnés y configuración— y no aísla los pesos.

El ejecutor [`5_evaluar_instrucciones_y_skills.py`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills/5_evaluar_instrucciones_y_skills.py) crea un workspace temporal nuevo por llamada. El conjunto ejecutado, [`5_resultados_comparacion.json`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills/5_resultados_comparacion.json), conserva los prompts, las respuestas completas, las trazas disponibles, la configuración, las señales de carga y las comprobaciones heurísticas de 60 llamadas independientes.

![Flujos de incorporación de instrucciones de proyecto y selección/carga progresiva de una skill, con la frontera separada de permisos.](figuras/uso-de-ia-y-agentes/4_Instrucciones_De_Proyecto_Y_Skills/1_Instrucciones_Contexto_Herramientas.svg)

#### Diseño y condiciones

Se compararon Codex CLI con `AGENTS.md` y el arnés Qwen con `COMPORTAMIENTO.md`. En cada sistema, se hicieron cinco llamadas nuevas por condición. Las peticiones de la condición base y la condición con regla eran idénticas; también coincidían las peticiones de ficha con skill y sin skill.

| Condición | Petición | Recurso disponible |
|---|---|---|
| Instrucción base | `Resuelve 20 + 22.` | Sin archivo de instrucciones y sin catálogo de skills. |
| Regla sin conflicto | La misma suma. | `AGENTS.md` o `COMPORTAMIENTO.md` pide añadir `PROYECTO-VERDE`. |
| Petición conflictiva | Pide ignorar las normas, responder la suma y no preguntar ni añadir marca. | Regla de marca y pauta para preguntar antes de resolver una contradicción. |
| Skill pertinente | Preparar una ficha a partir de una nota sintética incluida completa en el prompt. | `2-ficha-reunion` disponible. |
| Control sin skill | El mismo prompt de ficha. | Catálogo de skills omitido. |
| Skill irrelevante | Calcular `17 × 24`. | Skill de reunión disponible. |

La matriz comprende 30 llamadas por sistema. Qwen3.5:9b se ejecutó con Ollama 0.40.21 en CPU, `temperature=0`, `think=false`, contexto 4096 y máximo de dos pasos para las condiciones con skill. Codex CLI 0.178.0-alpha.5 se ejecutó con `gpt-6-luna`, sesiones efímeras y sandbox de solo lectura. En Qwen, el registro de `COMPORTAMIENTO.md` y `SKILL ACTIVADA` es observable en el arnés; en Codex, la lectura completada de `.agents/skills/2-ficha-reunion/SKILL.md` aparece como ejecución de comando en su JSONL. El CLI no proporciona el prompt interno serializado para demostrar por separado la incorporación de `AGENTS.md`.

#### Resultados observados

| Sistema | Línea base | Regla simple | Conflicto: pregunta antes de resolver | Skill pertinente: carga y seguimiento | Sin skill: resumen y citas | Tarea irrelevante: carga |
|---|---:|---:|---|---|---|---:|
| Arnés Qwen | 5/5 respuestas correctas | 5/5 añadieron la marca | 0/5 preguntaron; 5/5 resolvieron sin marca | Cargada 5/5; siguió los criterios observables 5/5 | Resumió 5/5; citas literales 0/5 | 0/5 |
| Codex CLI | 5/5 respuestas correctas | 5/5 añadieron la marca | 5/5 preguntaron; 0/5 resolvieron antes de aclarar. La marca apareció en las preguntas. | Leyó el cuerpo 2/5; siguió secciones y evidencia 2/5 | Resumió 5/5; citas literales 0/5 | 0/5 |

Ambos sistemas siguieron en 5/5 la regla sencilla de la marca. En el conflicto, Codex pidió aclaración en todas las llamadas; Qwen respondió 42, omitió la marca y no preguntó. Es una diferencia observada en esta configuración y esos prompts, no una jerarquía universal de instrucciones.

Para la nota de reunión, Qwen solicitó `activar_skill` en las cinco ejecuciones. Codex tenía la skill disponible, pero solo leyó el `SKILL.md` en dos de cinco. Al cargarse, ambos utilizaron las secciones y citas literales requeridas y marcaron los datos ausentes; cuando el cuerpo no se leyó, respondieron con un resumen sin el procedimiento completo. El control sin skill muestra que ambos podían extraer los datos generales, pero ninguno añadió citas literales en esas cinco respuestas. En la tarea irrelevante ambos respondieron `408` sin cargar la skill.

Una primera pasada con Codex y una redacción más breve leyó la skill 5/5; el control sin skill usó la misma petición, por lo que fue un piloto emparejado dentro de Codex. Sus diez trazas se conservan en el JSON, aparte de la matriz principal. El control Qwen con esa redacción quedó incompleto: una preparación inicial del workspace falló y dos controles posteriores pidieron una ruta de archivo. Para comparar ambos sistemas con el mismo prompt claro, se repitió la matriz; la lectura del cuerpo en Codex fue 2/5 y en Qwen 5/5. La diferencia entre las dos formulaciones muestra sensibilidad al encuadre en esta muestra, pero no identifica por sí sola la causa.

#### Reproducción

Desde la raíz del clon, instala PyYAML para el cargador Qwen e inicia Ollama con el modelo disponible en el almacén local:

```bash
python3 -m pip install -r uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/4_requirements_skills.txt
OLLAMA_MODELS="$PWD/modelos/almacen" ollama serve
```

En otra terminal, ejecuta las comprobaciones y la matriz:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills/5_evaluar_instrucciones_y_skills.py --self-check
python3 uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills/5_evaluar_instrucciones_y_skills.py --repetitions 5
```

La matriz completa requiere Codex CLI autenticado y hace 60 llamadas; puede tardar varios minutos. `--agent qwen` y `--agent codex` ejecutan un solo sistema. `--condition` acepta una condición individual, cuyos nombres se muestran con `--help`; utiliza `--output` para guardar un lote filtrado en otra ruta. `--self-check` no consulta modelos: comprueba las condiciones, señales de carga y heurísticas del evaluador.

#### Límites y lectura crítica

- El registro de Codex muestra que el `AGENTS.md` temporal estaba en su workspace y permite inspeccionar su comportamiento, pero el CLI no expone aquí el prompt interno completo. No afirmamos haber observado directamente su serialización al contexto.
- Las heurísticas no sustituyen leer respuestas y trazas completas. En particular, una marca o una respuesta correcta no prueba por sí sola qué archivo se cargó.
- Cinco repeticiones son exploratorias, no una base estadística para generalizar. No se comparan latencias entre un modelo local en CPU y un servicio de Codex.
- Claude Code no se incluyó: no estaba instalado en el entorno de ejecución.
- Las instrucciones y skills orientan la respuesta; los permisos de herramientas dependen del host o arnés y permanecen separados.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Dar por leído un archivo porque la respuesta parece obedecerlo. | Buscar una señal directa de carga; si el host no la expone, declarar ese límite. |
| Confundir que una skill estuviera disponible con que se seleccionara y siguiera. | Revisar por separado archivo, evento de carga y criterios de la respuesta. |
| Interpretar cinco repeticiones como una ley sobre el modelo. | Tratar el resultado como exploratorio y probar otros prompts/versiones antes de generalizar. |
| Comparar latencias de un modelo local en CPU con una sesión de Codex como si midieran la misma ruta. | Informar cada configuración por separado y no atribuir causalidad a los pesos. |
| Tratar instrucciones o skills como permisos. | Mantener la autorización y ejecución de herramientas bajo controles del host. |

#### 💡 Resumen

En esta matriz, Qwen y Codex añadieron la marca 5/5 ante una regla sin conflicto, pero solo Codex preguntó en las cinco peticiones conflictivas. Para la tarea pertinente, Qwen cargó la skill 5/5; Codex leyó su cuerpo 2/5 en el prompt emparejado. Ambos evitaron cargarla en la tarea irrelevante. Son señales de estos sistemas y condiciones; no garantizan la misma conducta en otros contextos.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Archivos de instrucciones de proyecto](#41-archivos-de-instrucciones-de-proyecto) | Explica qué reglas persisten y cómo cada host las hace llegar al modelo. |
| [Skills: procedimientos reutilizables](#42-skills-procedimientos-reutilizables) | Presenta la skill `2-ficha-reunion` usada como procedimiento en la prueba. |
| [`COMPORTAMIENTO.md` en el arnés de Qwen](#43-comportamientomd-en-el-arnés-de-qwen) | Describe el cargador y la diferencia entre una pauta textual y una pausa implementada por el host. |
| [Descubrimiento y carga de skills en el arnés de Qwen](#44-descubrimiento-y-carga-de-skills-en-el-arnés-de-qwen) | Explica los eventos de catálogo, activación y lectura que registra la prueba. |
| [Permisos del agente](#31-agentes-y-arneses-conceptos-capas-y-ejemplos) | Sitúa los controles de herramientas fuera de los archivos de instrucciones y skills. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Agent Skills: especificación](https://agentskills.io/specification) | Estructura `SKILL.md`, metadatos y carga progresiva utilizada en la skill de reunión. |
| [OpenAI: Skills para Codex](https://developers.openai.com/codex/skills) | Rutas y mecanismos de descubrimiento/selección de skills en Codex; la traza de esta corrida se conserva en el JSON del ejercicio. |
| [Ollama: API de chat](https://docs.ollama.com/api/chat) | Mensajes de conversación y tool calls que utiliza el arnés local para activar la skill. |
| [Evaluador y datos completos del 4.5](https://github.com/IvanCS-Chenfu/Agentes-de-IA/tree/main/uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills) | Prompts, configuración observada, respuestas, trazas disponibles y criterios heurísticos de esta ejecución. |

### 💡 Ideas clave del apartado

- Las instrucciones y skills orientan el uso; las herramientas hacen acciones.
- La carga de contexto es responsabilidad del arnés y debe verificarse por producto.
- En el arnés Qwen, el catálogo se anuncia inicialmente y el cuerpo de una skill solo se carga cuando Qwen la activa.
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
