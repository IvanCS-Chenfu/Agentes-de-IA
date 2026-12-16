# 🛠️ Uso de IA y agentes — Modelo y contexto

> Este tema enseña cómo usar modelos LLM y SLM actuales desde una petición directa hasta un agente. Partiremos de un modelo local ejecutado por un runtime, estudiaremos generación, contexto, modalidades y servicio, y añadiremos recuperación y herramientas de forma gradual. Compararemos lo observable con Codex en VS Code.

## 📌 Ficha rápida

| Campo | Información |
|---|---|
| Nivel | Inicial → avanzado; terminal y código se explican al necesitarlos. |
| Requisitos | No requiere completar el tema 1. Se explican aquí modelo, runtime, cliente y arnés. |
| Ruta | Inspeccionar equipo y tareas → ejecutar y servir un modelo local → comprender mensajes, generación, modalidades y contexto → añadir recuperación y capacidades de agente. |
| Resultado | Explicar qué aportan modelo, runtime, cliente y arnés, y comparar sus efectos con Codex mediante pruebas observables. |

## 🧭 Antes de leer

El hilo conductor será el desarrollo gradual de un agente local. Primero enviaremos una petición a un modelo local por medio de un **runtime**, con una interfaz mínima que muestra su respuesta y no ejecuta herramientas. Después probaremos el servicio del modelo y sus opciones de generación; las pruebas multimodales dependerán del candidato y hardware elegidos. Más adelante construiremos un arnés que podrá administrar contexto, recuperar documentos y solicitar operaciones a herramientas. En todo el recorrido observaremos también Codex en VS Code.

Un modelo tiene desde el principio una ventana de contexto finita: es un límite del procesamiento del modelo y su configuración. Lo que no aporta un modelo por sí solo es una política de agente que busque archivos, mantenga el historial, elija y ejecute herramientas o revise cambios. En la primera prueba local esas funciones no estarán implementadas; el modelo recibe solo el contenido que le enviemos.

Codex será un sistema de comparación, no un segundo modelo local ni una garantía de que las dos configuraciones usen los mismos pesos. En cada prueba indicaremos qué se observó en la configuración concreta y qué parte no se puede comparar directamente. Las primeras acciones locales se limitarán a datos ficticios y un repositorio de práctica.

El modelo de trabajo se eligió en 1.3: Qwen3.5 9B con Ollama, probado en el equipo descrito allí. Sus resultados y límites pertenecen a esa configuración. Las funciones multimodales dependerán del candidato y hardware disponibles; no se atribuyen al modelo capacidades o mediciones que no se hayan comprobado.

## 📑 Índice maestro del tema

- [1. Elegir e instalar el entorno local](#1-elegir-e-instalar-el-entorno-local)

  - [1.1. Del ordenador a requisitos concretos](#11-del-ordenador-a-requisitos-concretos)

  - [1.2. Qué hace un modelo y qué aporta un runtime](#12-qué-hace-un-modelo-y-qué-aporta-un-runtime)

  - [1.3. Elegir, instalar y comprobar la base local](#13-elegir-instalar-y-comprobar-la-base-local)

  - [1.4. Memoria de inferencia, cuantización y carga desde disco](#14-memoria-de-inferencia-cuantización-y-carga-desde-disco)

  - [1.5. Servir un modelo: APIs, streaming y rendimiento](#15-servir-un-modelo-apis-streaming-y-rendimiento)

  - [1.6. Optimización avanzada de inferencia y escalado](#16-optimización-avanzada-de-inferencia-y-escalado)

- [2. Prompts, tokens y ventana de contexto](#2-prompts-tokens-y-ventana-de-contexto)

  - [2.1. Instrucciones, prompts y salidas comprobables](#21-instrucciones-prompts-y-salidas-comprobables)

  - [2.2. Tokens y tokenización](#22-tokens-y-tokenización)

  - [2.3. Ventana de contexto frente a contexto gestionado](#23-ventana-de-contexto-frente-a-contexto-gestionado)

  - [2.4. Compactación, caché de prompts y caché KV](#24-compactación-caché-de-prompts-y-caché-kv)

  - [2.5. Generación, parámetros y salidas estructuradas](#25-generación-parámetros-y-salidas-estructuradas)

  - [2.6. Modelos multimodales: texto, imagen, audio y vídeo](#26-modelos-multimodales-texto-imagen-audio-y-vídeo)

  - [2.7. Modelos de razonamiento y cómputo en inferencia](#27-modelos-de-razonamiento-y-cómputo-en-inferencia)

- [3. Del modelo al agente: arnés, herramientas y cambios](Codex-y-agente-local#3-del-modelo-al-agente-arnés-herramientas-y-cambios)

  - [3.1. Agentes y arneses: conceptos, capas y ejemplos](Codex-y-agente-local#31-agentes-y-arneses-conceptos-capas-y-ejemplos)

  - [3.2. Bucle del agente y llamadas a herramientas](Codex-y-agente-local#32-bucle-del-agente-y-llamadas-a-herramientas)

  - [3.3. Acceso confinado a archivos y cambios revisables](Codex-y-agente-local#33-acceso-confinado-a-archivos-y-cambios-revisables)

  - [3.4. Terminal, permisos y supervisión](Codex-y-agente-local#34-terminal-permisos-y-supervisión)

  - [3.5. Recuperación y RAG: aportar documentos relevantes](Codex-y-agente-local#35-recuperación-y-rag-aportar-documentos-relevantes)

  - [3.6. RAG avanzado: consultas, índices y recuperación en varias etapas](Codex-y-agente-local#36-rag-avanzado-consultas-índices-y-recuperación-en-varias-etapas)

- [4. Instrucciones de proyecto y skills](Codex-y-agente-local#4-instrucciones-de-proyecto-y-skills)

  - [4.1. Archivos de instrucciones de proyecto](Codex-y-agente-local#41-archivos-de-instrucciones-de-proyecto)

  - [4.2. Skills: procedimientos reutilizables](Codex-y-agente-local#42-skills-procedimientos-reutilizables)

  - [4.3. COMPORTAMIENTO.md en el arnés de Qwen](Codex-y-agente-local#43-comportamientomd-en-el-arnés-de-qwen)

  - [4.4. Descubrimiento y carga de skills en el arnés de Qwen](Codex-y-agente-local#44-descubrimiento-y-carga-de-skills-en-el-arnés-de-qwen)

  - [4.5. Pruebas y comparación de instrucciones y skills](Codex-y-agente-local#45-pruebas-y-comparacion-de-instrucciones-y-skills)

- [5. Herramientas, APIs y MCP](Codex-y-agente-local#5-herramientas-apis-y-mcp)

  - [5.1. Herramientas y APIs diseñadas para una tarea](Codex-y-agente-local#51-herramientas-y-apis-diseñadas-para-una-tarea)

  - [5.2. MCP: clientes, servidores y capacidades](Codex-y-agente-local#52-mcp-clientes-servidores-y-capacidades)

- [6. Comunicación y delegación entre agentes](Codex-y-agente-local#6-comunicación-y-delegación-entre-agentes)

  - [6.1. Roles, mensajes, estado y síntesis](Codex-y-agente-local#61-roles-mensajes-estado-y-síntesis)

  - [6.2. Construir una colaboración local y medir su coste](Codex-y-agente-local#62-construir-una-colaboración-local-y-medir-su-coste)

- [7. Evaluación, límites y seguridad](Evaluacion-y-automatizacion#7-evaluación-límites-y-seguridad)

  - [7.1. Comparación reproducible de capacidades](Evaluacion-y-automatizacion#71-comparación-reproducible-de-capacidades)

  - [7.2. Privacidad, contenido hostil y límites de acción](Evaluacion-y-automatizacion#72-privacidad-contenido-hostil-y-límites-de-acción)

  - [7.3. Automatización, hooks y agentes en CI/CD](Evaluacion-y-automatizacion#73-automatización-hooks-y-agentes-en-cicd)

- [Trabajo Final — Construir y evaluar un agente local por etapas](Evaluacion-y-automatizacion#trabajo-final--construir-y-evaluar-un-agente-local-por-etapas)

## 🧭 Mapa del tema

```mermaid
flowchart LR
    H["Hardware y tareas"] --> M["Modelo local y runtime"]
    M --> W["Memoria y carga de pesos"]
    W --> V["Servicio y rendimiento"]
    V --> I["Optimización de inferencia"]
    I --> P["Prompts, tokens y ventana"]
    P --> G["Generación y formatos"]
    G --> MM["Multimodalidad"]
    MM --> RC["Cómputo de razonamiento"]
    RC --> C["Contexto preparado por el arnés"]
    C --> RG["Recuperación y RAG"]
    RG --> A["Herramientas y acciones"]
    A --> SK["Skills, MCP y delegación"]
    SK --> E["Evaluación y seguridad"]
    click V "#15-servir-un-modelo-apis-streaming-y-rendimiento" "Servir y medir el modelo"
    click I "#16-optimización-avanzada-de-inferencia-y-escalado" "Escalar la inferencia"
    click G "#25-generación-parámetros-y-salidas-estructuradas" "Controlar generación"
    click MM "#26-modelos-multimodales-texto-imagen-audio-y-vídeo" "Explorar modalidades"
    click RC "#27-modelos-de-razonamiento-y-cómputo-en-inferencia" "Medir cómputo de inferencia"
    click RG "Codex-y-agente-local#35-recuperación-y-rag-aportar-documentos-relevantes" "Recuperar documentos"
    X["Codex en VS Code"] -. "comparación en cada etapa" .-> P
    X -.-> A
    X -.-> E
```

## 1. Elegir e instalar el entorno local

¿Qué combinación de modelo y software se ajusta a los recursos y condiciones de uso, y qué puede hacer el modelo antes de añadirle un agente? Primero se inspeccionará el equipo; después se separarán las capas que intervienen y se probará la base local antes de añadir herramientas. Las tareas y resultados comparativos se presentarán en los subapartados donde se ejecuten.

### 🧠 Mapa del apartado

```mermaid
flowchart LR
    T["Condiciones de uso"] --> H["Hardware disponible"]
    H --> R["Modelo y runtime candidatos"]
    R --> M["Memoria y carga de pesos"]
    M --> B["Prueba directa local"]
    B --> V["API, streaming y medición"]
    V --> I["Optimización y escalado"]
    B --> C["Comparación inicial con Codex"]
    click T "#11-del-ordenador-a-requisitos-concretos" "Condiciones de uso"
    click H "#11-del-ordenador-a-requisitos-concretos" "Inspeccionar el equipo"
    click R "#12-qué-hace-un-modelo-y-qué-aporta-un-runtime" "Entender las capas"
    click M "#14-memoria-de-inferencia-cuantización-y-carga-desde-disco" "Entender memoria y carga"
    click V "#15-servir-un-modelo-apis-streaming-y-rendimiento" "Servir y medir"
    click I "#16-optimización-avanzada-de-inferencia-y-escalado" "Optimizar la inferencia"
    click B "#13-elegir-instalar-y-comprobar-la-base-local" "Probar la base local"
    click C "#13-elegir-instalar-y-comprobar-la-base-local" "Comparar con Codex"
```

### 1.1. Del ordenador a requisitos concretos

Antes de descargar pesos, conviene conocer los límites del equipo y las condiciones de uso: qué datos pueden salir del ordenador, cuánto tiempo puede tardar una respuesta y qué espacio hay disponible. Las tareas concretas y sus criterios de éxito se presentarán en los subapartados donde comparemos modelos o sistemas; aquí nos centraremos en averiguar qué recursos ofrece este equipo.

También condicionan la elección la conexión de red, el presupuesto, la privacidad y el consumo de energía aceptable. Esta consulta de inventario no mide potencia eléctrica ni temperatura; tampoco se debe tratar el TDP publicado de un procesador como una medición del consumo de todo el equipo. Si esos límites son decisivos, habrá que registrarlos por separado con una herramienta de medición apropiada.

#### Qué observar del equipo

La ficha de hardware recoge sistema operativo y arquitectura, CPU, memoria RAM, GPU, memoria gráfica que el sistema expone, espacio libre y controladores. Conviene separar tres cosas: las especificaciones del fabricante, los recursos visibles ahora y la compatibilidad efectiva con el runtime que se vaya a instalar. La memoria disponible cambia con las aplicaciones abiertas; tener una GPU detectada tampoco demuestra que un runtime concreto pueda usarla.

La inferencia local puede ejecutarse en CPU, GPU compatible, acelerador dedicado o una combinación. En una GPU integrada, la memoria de gráficos puede depender de la RAM y de la reserva configurada por el firmware; no hay que atribuirle una cifra de VRAM dedicada que el sistema no haya informado. La compatibilidad con el runtime se comprobará más adelante, junto con la selección del modelo.

#### Inventario observado desde la terminal

Los siguientes comandos de solo lectura se ejecutaron en la terminal disponible para esta sesión el **10 de diciembre de 2026**. Las salidas pueden variar si cambia el uso del equipo, el sistema operativo o la ruta consultada.

**Sistema operativo**

De la salida completa, esta es la línea relevante:

```bash
$ cat /etc/os-release
PRETTY_NAME="Ubuntu 24.04.5 LTS"
```

La distribución informada es Ubuntu 24.04.5 LTS. Esto orienta qué comandos y runtimes podremos considerar; no determina por sí solo si un modelo concreto es compatible.

**CPU y arquitectura**

```bash
$ lscpu | grep -E '^(Architecture|Model name|CPU[(]s[)]|Thread[(]s[)] per core|Core[(]s[)] per socket):'
Architecture:                            x86_64
CPU(s):                                  16
Model name:                              AMD Ryzen 7 5700U with Radeon Graphics
Thread(s) per core:                      2
Core(s) per socket:                      8
```

El equipo informa 8 núcleos y 16 hilos de CPU. Los hilos son unidades de ejecución que el sistema operativo puede planificar; no equivalen a 16 núcleos físicos. AMD publica para el Ryzen 7 5700U 8 núcleos y 16 hilos, y especifica gráficos Radeon integrados. La CPU puede ejecutar inferencia, aunque el tiempo y tamaño de modelo admisible dependerán también de memoria, formato y runtime.

**RAM y memoria de intercambio**

```bash
$ free -h
               total        used        free      shared  buff/cache   available
Mem:            13Gi       5.5Gi       4.2Gi        68Mi       4.2Gi       8.0Gi
Swap:          4.0Gi       2.0Gi       2.0Gi
```

En el momento de la consulta, Linux veía 13 GiB de RAM utilizable y estimaba 8.0 GiB disponibles para iniciar aplicaciones sin recurrir a más intercambio. `free` significa memoria completamente desocupada; `available` es una estimación más útil para valorar una carga nueva porque tiene en cuenta memoria recuperable de cachés. También había 2.0 GiB de swap en uso. Estos valores son una fotografía del momento, no memoria garantizada para el modelo: el sistema y otros programas compiten por ella.

**Espacio libre en el sistema de archivos del workspace**

```bash
$ df -h /
Filesystem                         Size  Used Avail Use% Mounted on
/dev/mapper/ubuntu--vg-ubuntu--lv  466G  148G  294G  34% /
```

El sistema de archivos raíz tiene 466 GiB, con 294 GiB disponibles en esa consulta; el workspace y la carpeta de modelos de este entorno están en ese mismo sistema de archivos. `df` informa del sistema de archivos que contiene la ruta indicada, no del tamaño de cada archivo ni necesariamente de todo el almacenamiento físico. El tamaño del archivo de pesos se comparará con este espacio cuando se elija candidato en el apartado 1.3.

**GPU detectada y límite de esta sesión**

```bash
$ lspci -nn | grep -E 'VGA compatible controller|3D controller|Display controller'
03:00.0 VGA compatible controller [0300]: Advanced Micro Devices, Inc. [AMD/ATI] Lucienne [1002:164c] (rev c1)

$ lspci -k -s 03:00.0
03:00.0 VGA compatible controller: Advanced Micro Devices, Inc. [AMD/ATI] Lucienne (rev c1)
        Subsystem: Lenovo Lucienne
        Kernel driver in use: amdgpu
        Kernel modules: amdgpu
```

La consulta identifica gráficos AMD integrados de la familia Lucienne y muestra que el kernel tiene asociado el controlador `amdgpu`. La ficha de AMD del procesador especifica Radeon Graphics con 8 núcleos gráficos y una frecuencia gráfica de hasta 1.9 GHz. La salida de `lspci` no da una cantidad de memoria gráfica disponible para inferencia.

```bash
$ ls -l /dev/dri
ls: cannot access '/dev/dri': No such file or directory

$ glxinfo -B
Error: unable to open display :0
```

Esta sesión no expone `/dev/dri` y `glxinfo` no puede conectarse a una pantalla. Por ello, podemos registrar qué GPU y controlador detectó `lspci`, pero no confirmar desde esta sesión que el runtime vaya a acceder a la GPU, medir memoria gráfica utilizable ni verificar aceleración de cómputo. Esa compatibilidad queda pendiente para el apartado 1.3, en el entorno donde se instale el runtime. La ausencia de `/dev/dri` aquí describe el acceso de esta sesión; no demuestra que la GPU física del equipo no exista.

AMD publica las características del procesador y de sus gráficos, mientras que la documentación del controlador `amdgpu` distingue memoria de vídeo local y páginas de memoria del sistema accesibles a la GPU. Son datos de arquitectura; no sustituyen una medición de memoria libre ni una prueba del runtime concreto.

El perfil sirve para descartar supuestos y preparar la selección, no para declarar ya que un modelo cabe o que funcionará rápido. En el apartado 1.3 compararemos candidatos y contrastaremos estimaciones con la carga real. La comparación posterior con un servicio remoto tampoco convierte sus recursos de servidor en requisitos de hardware de este ordenador.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Elegir por número de parámetros sin medir memoria o compatibilidad. | Registrar la carga real, el uso de memoria y el backend disponible en el equipo. |
| Confundir la GPU instalada con una GPU compatible con cualquier runtime. | Comprobar soporte explícito de dispositivo, controlador y versión durante la selección. |
| Suponer que un servicio remoto requiere la GPU o la VRAM de este portátil. | Separar los requisitos del equipo local de los recursos de infraestructura que no se exponen al usuario. |

#### 💡 Resumen

El inventario ayuda a descartar supuestos sobre sistema, CPU, RAM, almacenamiento y GPU. La compatibilidad y el rendimiento de cada candidato se comprobarán al elegir e instalar un runtime.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Hardware y eficiencia](Hardware-y-familias-de-modelos#5-hardware-eficiencia-y-práctica-local) | Amplía memoria, aceleración y límites físicos de los modelos locales. |
| [Evaluación reproducible](Evaluacion-y-automatizacion#71-comparación-reproducible-de-capacidades) | Explica cómo fijar tareas, condiciones y criterios al realizar comparaciones posteriores. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [AMD Ryzen 7 5700U: especificaciones](https://www.amd.com/en/support/downloads/drivers.html/processors/ryzen/ryzen-5000-series/amd-ryzen-7-5700u.html) | Núcleos/hilos del procesador y características publicadas de sus gráficos Radeon integrados. |
| [`os-release(5)`](https://www.freedesktop.org/software/systemd/man/latest/os-release.html) | Define el propósito de campos como `PRETTY_NAME` que identifican la distribución. |
| [`lscpu(1)`](https://www.man7.org/linux/man-pages/man1/lscpu.1.html) | Campos de arquitectura, procesadores, hilos y núcleos que expone el comando. |
| [`free(1)`](https://www.man7.org/linux/man-pages/man1/free.1.html) | Diferencia entre memoria libre y la estimación `available`, además del estado de swap. |
| [`df(1)`](https://man7.org/linux/man-pages/man1/df.1.html) | Espacio del sistema de archivos que contiene la ruta consultada. |
| [`lspci(8)`](https://man7.org/linux/man-pages/man8/lspci.8.html) | Detección de dispositivos PCI y consulta de controladores asociados. |
| [Documentación del kernel Linux: controlador `amdgpu`](https://kernel.org/doc/html/v6.15/gpu/amdgpu/driver-core.html) | Distingue memoria de vídeo local de memoria del sistema accesible por la GPU, incluidas las APUs. |

### 1.2. Qué hace un modelo y qué aporta un runtime

Un modelo de lenguaje procesa una secuencia de tokens y calcula continuaciones posibles según los pesos aprendidos y el contexto recibido. Puede seguir instrucciones, responder preguntas y producir texto con una forma estructurada. Pero emitir el texto «voy a leer `notas.md`» no abre el archivo: para que ocurra una operación real, otro programa debe ejecutar esa lectura y entregar el resultado.

**RLHF** (*Reinforcement Learning from Human Feedback*, aprendizaje por refuerzo con retroalimentación humana) es una familia de técnicas para ajustar un modelo usando valoraciones o preferencias humanas. En una variante común, las personas comparan respuestas, sus preferencias sirven para entrenar una señal de recompensa y esa señal guía un ajuste adicional del modelo. Este proceso forma parte del desarrollo del modelo. Durante una conversación normal, el runtime utiliza los pesos resultantes; RLHF no es una herramienta que el modelo active para responder y no garantiza que sus respuestas sean correctas ni que el sistema respete permisos. Para situarlo dentro del ciclo de aprendizaje, véase [ajuste posterior y preferencias](Fundamentos-y-entrenamiento-de-modelos-de-IA#42-ajuste-posterior-y-preferencias).

#### Las capas que intervienen

| Capa | Responsabilidad | Lo que no implica por sí sola |
|---|---|---|
| Pesos del modelo | Parámetros aprendidos que determinan las salidas del modelo. | Ejecutar procesos o tener acceso al ordenador. |
| Tokenizer y plantilla de conversación | Convertir texto/mensajes al formato que espera el modelo y reconstruir la salida. | Mantener por sí solos historial o buscar archivos. |
| Runtime de inferencia | Cargar el modelo, ejecutar inferencia, gestionar recursos y exponer una interfaz. | Ser automáticamente un agente con permisos del sistema. |
| Cliente mínimo | Enviar una entrada al runtime y mostrar la respuesta. | Decidir una herramienta, ejecutarla y completar un bucle. |
| Arnés o agente | Organizar contexto, controlar el ciclo, validar solicitudes y decidir qué herramienta se ejecuta. | Garantizar que una acción sea correcta o segura sin controles adicionales. |
| Herramienta | Realizar una operación concreta, como leer un archivo o consultar una API. | Entender por sí sola la intención global del usuario. |

El runtime es necesario porque los pesos no son una aplicación ejecutable por sí mismos. El runtime implementa la inferencia adecuada para una arquitectura y dispositivo, y suele ofrecer una API. En la primera práctica local, prevista en [1.3](#13-elegir-instalar-y-comprobar-la-base-local), usaremos esa API a través de un cliente mínimo: el cliente enviará el mensaje y enseñará la respuesta. Aunque un runtime pueda admitir parámetros de herramientas, solo habrá una acción externa si existe código que interprete la llamada y ejecute una función autorizada.

#### Recorrido de la petición y de una herramienta

El diagrama separa el uso directo del modelo del ciclo que añade un arnés. La ejecución local y los resultados observados se mostrarán más adelante, en [1.3: elegir, instalar y comprobar la base local](#13-elegir-instalar-y-comprobar-la-base-local).

```mermaid
flowchart LR
    subgraph Directo["Modelo directo"]
        U1["Petición del usuario"] --> C["Cliente mínimo"]
        C --> API1["API del runtime"]
        API1 --> R1["Runtime de inferencia"]
        R1 -->|"prepara la entrada"| T1["Tokenizer y plantilla"]
        T1 -->|"tokens"| M1["Modelo y pesos"]
        M1 -->|"tokens generados"| T1
        T1 -->|"texto"| R1
        R1 --> API1
        API1 --> C
        C --> O1["Respuesta mostrada"]
    end

    subgraph Agente["Con arnés y herramienta"]
        U2["Petición del usuario"] --> H["Arnés o agente"]
        H --> API2["API del runtime"]
        API2 --> R2["Runtime de inferencia"]
        R2 -->|"prepara la entrada"| T2["Tokenizer y plantilla"]
        T2 -->|"tokens"| M2["Modelo y pesos"]
        M2 -->|"tokens generados"| T2
        T2 -->|"texto"| R2
        R2 --> API2
        API2 --> H
        H -->|"interpreta la salida y decide"| T["Herramienta"]
        T --> SO["Sistema operativo o servicio"]
        SO -->|"resultado de la operación"| T
        T --> H
        H -->|"incorpora el resultado"| API2
    end
```

El runtime ejecuta el modelo en ambos recorridos. En el segundo, el arnés interpreta la respuesta y coordina la herramienta; la herramienta produce el efecto externo y devuelve su resultado.

#### Comparar modelo directo y Codex

La prueba que mostrará esta diferencia se realizará en [1.3: elegir, instalar y comprobar la base local](#13-elegir-instalar-y-comprobar-la-base-local), una vez instalado el modelo. Allí registraremos la petición concreta y las respuestas observadas del modelo directo y de Codex. En este subapartado dejamos la distinción conceptual: el modelo directo solo recibe lo que envía el cliente; Codex puede recibir un archivo abierto o una selección que el usuario añada al contexto.

El cliente mínimo y la consulta de prueba se implementarán y ejecutarán en el apartado 1.3, junto con la instalación del runtime y el registro de resultados.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Decir que el modelo «abrió» un archivo porque describió su contenido. | Comprobar si el archivo se envió como entrada o si una herramienta lo leyó y devolvió evidencia. |
| Llamar agente al runtime. | Identificar si hay un bucle que decide, ejecuta herramientas y devuelve resultados al modelo. |
| Suponer que el modelo no puede producir una llamada estructurada. | Distinguir la salida estructurada de la ejecución: el programa anfitrión todavía debe interpretarla. |
| Tratar API, runtime y modelo como sinónimos. | Asignar a cada uno su responsabilidad en el flujo. |

#### 💡 Resumen

El modelo genera a partir de una entrada; el runtime ejecuta los pesos; el cliente transmite y muestra; el arnés organiza decisiones y contexto; la herramienta produce efectos. Para enseñar el límite inicial, la primera interfaz local no tendrá arnés agéntico.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Bucle del agente y llamadas a herramientas](Codex-y-agente-local#32-bucle-del-agente-y-llamadas-a-herramientas) | Desarrolla el salto desde una salida del modelo a una acción gestionada. |
| [Tokens y tokenización](#22-tokens-y-tokenización) | Explica la unidad de entrada que procesa el modelo. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Ollama: API de chat](https://docs.ollama.com/api/chat) | La API acepta un modelo y una lista de mensajes y devuelve un mensaje generado y métricas de inferencia. |
| [Ollama: tool calling](https://docs.ollama.com/capabilities/tool-calling) | Muestra que la app envía herramientas, recibe una llamada estructurada, ejecuta la función y devuelve el resultado en otro mensaje. |
| [Ouyang et al., InstructGPT](https://arxiv.org/abs/2203.02155) | Ejemplo primario de ajuste supervisado y posterior RLHF, y de que el ajuste mejora ciertos comportamientos pero no elimina errores. |

### 1.3. Elegir, instalar y comprobar la base local

Para esta práctica se eligió **Qwen3.5 9B** ejecutado localmente por **Ollama**. La decisión parte del inventario de 1.1 —13 GiB de RAM utilizable, unos 8 GiB disponibles en la consulta inicial, CPU Ryzen 7 5700U y gráficos AMD integrados cuya aceleración no se pudo confirmar en esa sesión— y se contrasta con la carga real. La etiqueta seleccionada corresponde a la cuantización `Q4_K_M`, con un artefacto de 6,6 GB en el registro de Ollama y 8,95 mil millones de parámetros según su ficha.

«Más potente» no define un orden universal entre familias de modelos. Para que la decisión sea comprobable, aquí significa elegir la variante de mayor tamaño de la familia Qwen3.5 cuyos pesos podamos cargar en este equipo con la cuantización disponible. Los parámetros orientan esa comparación, pero no garantizan por sí solos mayor calidad en cada tarea.

La tabla separa datos publicados de resultados observados en este equipo. Para GPT-6 Luna, OpenAI publica cómo usar el modelo hospedado, su ventana de contexto, modalidades y precios; la ficha consultada no informa el número de parámetros ni la GPU, VRAM o memoria de inferencia de sus servidores. Esos valores quedan como **no publicados en la documentación consultada**. Al ser un servicio remoto, sus recursos no se comparan como si fueran memoria disponible en este ordenador.

| Candidato/configuración | Datos publicados | Comprobación o decisión en este equipo |
|---|---|---|
| **Qwen3.5 9B, `Q4_K_M`** | 8,95B parámetros; artefacto de 6,6 GB; licencia Apache 2.0; admite texto, visión, herramientas y razonamiento. | **Elegido e instalado.** Ollama lo carga con contexto solicitado de 4096 tokens en CPU. La carga funciona, con presión de memoria y una generación de unos 4,5–5,3 tokens/s en las consultas breves registradas. |
| Qwen3.5 27B | La biblioteca publica una variante de 17 GB en `Q4_K_M` y otra de 20 GB. | Descartado: el archivo de pesos por sí solo supera los 13 GiB de RAM utilizable del equipo; contexto y runtime requerirían memoria adicional. |
| **GPT-6 Luna (OpenAI)** | Servicio hospedado; la ficha publica una ventana de contexto de 1.050.000 tokens y un máximo de salida de 128.000 tokens. | No se instala ni se mide en este ordenador. Número de parámetros y hardware de inferencia (GPU/VRAM) no publicados en la documentación del modelo consultada. |

El modelo quedó almacenado en `repo/modelos/almacen/`, que `.gitignore` excluye. Ollama se ejecuta desde una instalación local del usuario (versión `0.40.21`) y su variable `OLLAMA_MODELS` apunta a esa carpeta. En la sesión de prueba Ollama detectó una Radeon integrada mediante Vulkan, pero informó que la desactivaba por defecto; el reparto observado fue **100 % CPU**. Por tanto, no atribuyo la velocidad medida a aceleración de GPU.

**Comprobación de identidad y descarga.** Estos comandos se ejecutaron después de descargar el candidato:

```text
$ ollama show qwen3.5:9b
  architecture        qwen35
  parameters          9.0B
  context length      262144
  quantization        Q4_K_M
  requires            0.30.0
  ...
  License             Apache License, Version 2.0

$ ollama list
NAME          ID              SIZE
qwen3.5:9b    56671c2ab938    6.6 GB
```

`ollama show` confirma la configuración que el runtime tiene instalada; el contexto de 262.144 tokens anunciado por el modelo no significa que vayamos a reservarlo en este equipo. Para reducir la memoria de trabajo, el cliente de esta prueba solicita **4096 tokens**.

**Carga y recursos observados.** Con el modelo cargado, se ejecutaron `ollama ps` y `free -h`. Las líneas relevantes fueron:

```text
$ ollama ps
NAME          SIZE      PROCESSOR    CONTEXT    RUNNER
qwen3.5:9b    6.2 GB    100% CPU     4096       llamacpp

$ free -h
Mem:   total 13Gi   used 11Gi   available 2.4Gi
Swap:  total 4.0Gi  used 2.9Gi  free 1.1Gi
```

Son cifras de una sesión y pueden variar con otras aplicaciones. En la consulta de 1.1 había 8.0 GiB disponibles y 2.0 GiB de swap en uso; al cargar el modelo quedaron 2.4 GiB disponibles y el uso de swap observado subió a 2.9 GiB. La configuración de 9B, por tanto, **funciona pero deja poco margen**. Los 13 GiB no se deben interpretar como memoria íntegra para los pesos: también hacen falta recursos para contexto, buffers, runtime, sistema y otras aplicaciones. Si el equipo se queda sin memoria o se necesita más velocidad, convendrá reducir contexto/carga o probar una variante menor.

#### Hablar con Qwen desde la terminal

El script [3_hablar_con_qwen.sh](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/3_hablar_con_qwen.sh) prepara una sesión interactiva con Ollama. A diferencia del cliente Python, permite escribir varios turnos en la misma conversación.

Si has clonado el repositorio publicado, ejecútalo desde su raíz:

```bash
./uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/3_hablar_con_qwen.sh
```

En el workspace educativo completo de este proyecto, los recursos están dentro de `repo/`, por lo que la ruta equivalente desde su raíz es:

```bash
./repo/uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/3_hablar_con_qwen.sh
```

El script no instala Ollama. Primero comprueba que exista el comando y que se haya abierto desde una terminal. Después comprueba el servidor con `ollama list`: si no responde, ejecuta `ollama serve` en segundo plano y espera a que esté listo. Al iniciarlo de esa forma, define `OLLAMA_MODELS` para que los pesos descargados queden dentro del repositorio y excluidos de Git: en un clon descargado desde GitHub, la ruta es `modelos/almacen/`; dentro del workspace educativo completo es `repo/modelos/almacen/`.

Luego ejecuta `ollama show qwen3.5:9b` para comprobar si el modelo está disponible. Si falta, pregunta antes de descargarlo con `ollama pull qwen3.5:9b`; la descarga observada ocupa aproximadamente 6,6 GB. Finalmente, `ollama run qwen3.5:9b` abre el chat en la terminal. Escribe los mensajes en el prompt `>>>` y sal con `/bye`.

| Comando o instrucción | Función en el script |
|---|---|
| `command -v ollama` | Comprueba que Ollama esté instalado y accesible en `PATH`. |
| `OLLAMA_HOST=127.0.0.1:11434` | Hace que el cliente de línea de comandos se conecte al servidor local esperado. |
| `OLLAMA_MODELS="$MODEL_DIR" ollama serve` | Inicia el servidor y le indica dónde guardar los modelos nuevos. Esta variable solo configura el proceso que inicia el script. |
| `ollama list` | Comprueba si el servidor responde y lista los modelos locales. |
| `ollama show qwen3.5:9b` | Comprueba si la etiqueta del modelo está instalada. |
| `ollama pull qwen3.5:9b` | Descarga el modelo, pero solo después de que la persona lo acepte. |
| `ollama run qwen3.5:9b` | Inicia la conversación interactiva con el modelo. |
| `trap ... EXIT` y `kill` | Al salir, detienen el servidor únicamente si lo inició este script; un servidor preexistente se reutiliza y permanece activo. |

Si Ollama ya estaba activo, el script lo reutiliza. No puede cambiar el almacén que ese servidor ya tiene configurado, por lo que el modelo podría descargarse en la ruta establecida por esa instalación. Si el script inició el servidor, lo cierra al salir; si la persona inició Ollama por su cuenta, no lo detiene.

#### Ejecutar el cliente mínimo

El [cliente mínimo del proyecto](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/3_cliente_minimo.py) envía **una única petición** a Qwen, imprime el texto recibido y muestra las métricas de la API. No inicia una conversación interactiva, no conserva los turnos anteriores y no ejecuta herramientas.

Con Ollama activo, ejecuta desde la raíz del repositorio clonado:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/3_cliente_minimo.py "Responde exactamente con: MODELO DISPONIBLE"
```

Si trabajas desde la raíz del workspace educativo completo, añade `repo/` delante de esa ruta.

El texto entre comillas es el argumento obligatorio `prompt`; contiene el mensaje que se envía al modelo. Si se ejecuta el archivo sin ese argumento, `argparse` avisa que falta `prompt` y termina. Las opciones `--model`, `--url` y `--context` permiten cambiar, respectivamente, la etiqueta del modelo, la dirección de la API y el contexto solicitado. Por defecto usa `qwen3.5:9b`, `http://127.0.0.1:11434/api/chat` y 4096 tokens.

#### Qué petición envía a Ollama

El cliente construye este cuerpo JSON y lo envía por HTTP `POST`:

```python
payload = {
    "model": args.model,
    "messages": [{"role": "user", "content": args.prompt}],
    "stream": False,
    "think": False,
    "options": {
        "num_ctx": args.context,
        "num_predict": 256,
        "temperature": 0.2,
    },
}
```

`model` selecciona el modelo instalado; `messages` lleva el prompt como un único mensaje de usuario; `stream:false` espera la respuesta completa antes de mostrarla; `think:false` solicita una respuesta sin salida de razonamiento; y `options` fija el contexto pedido, el máximo de 256 tokens generados y la temperatura. El cliente no envía historial, herramientas ni semilla, por lo que distintas ejecuciones pueden producir textos distintos.

La petición se convierte en bytes JSON y se envía al endpoint configurado:

```python
request = Request(
    args.url,
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST",
)
with urlopen(request, timeout=600) as response:
    result = json.load(response)
```

Una llamada equivalente directamente con `curl`, sin ejecutar el archivo Python, es:

```bash
curl -sS http://127.0.0.1:11434/api/chat \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "qwen3.5:9b",
    "messages": [{"role": "user", "content": "Responde exactamente con: MODELO DISPONIBLE"}],
    "stream": false,
    "think": false,
    "options": {"num_ctx": 4096, "num_predict": 256, "temperature": 0.2}
  }'
```

Ollama devuelve un objeto JSON. El cliente imprime `message.content` y extrae `prompt_eval_count`, `eval_count` y las duraciones de carga, prompt y generación. Las duraciones de la API vienen en nanosegundos; la función `segundos` las divide por mil millones antes de mostrarlas. Si Ollama no está activo, la conexión falla y el programa presenta un mensaje de error.

La prueba breve de conexión recibió `MODELO DISPONIBLE`; eso confirmó que el cliente y Ollama se comunicaban, no que la respuesta del modelo fuera correcta. La comparación siguiente usa una tarea con resultado verificable.

| Recorrido | Script | Comportamiento |
|---|---|---|
| Conversación interactiva | `3_hablar_con_qwen.sh` | Usa `ollama run`; conserva el contexto de los turnos dentro de esa sesión de terminal. |
| Petición aislada | `3_cliente_minimo.py` | Hace un `POST` a `/api/chat` con un único mensaje y termina después de mostrar respuesta y métricas. |

La [guía README del repositorio](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/README.md) reúne los requisitos y los comandos para instalar Ollama, descargar Qwen y ejecutar cada recorrido desde un clon nuevo.

**Prueba común: cálculo de ventas.** En una ejecución se envió el mismo prompt a Codex y a Qwen, sin herramientas ni comandos:

```text
Lee estos registros de ventas, con formato fecha;producto;unidades;precio_unitario. Calcula el total por fecha multiplicando unidades por precio unitario, el total general y la fecha con mayores ventas. Resuelve sin usar herramientas ni ejecutar comandos. Devuelve únicamente JSON válido con esta estructura: {"por_dia":{"AAAA-MM-DD":0},"total":0,"dia_mayor_venta":"AAAA-MM-DD"}.

Registros:
2026-01-03;camiseta;2;12.50
2026-01-03;gorro;3;8.00
2026-01-04;camiseta;1;12.50
2026-01-04;bolsa;4;3.25
2026-01-05;gorro;2;8.00
```

| Sistema probado | Configuración observada | Tiempo de pared de la ejecución |
|---|---|---:|
| Codex CLI | `codex-cli 0.176.0-alpha.10`, modelo `gpt-6-luna`, esfuerzo de razonamiento `high`; sin herramientas. No es una medición de la interfaz de VS Code. | **6,18 s**, medidos con `/usr/bin/time -p`; incluye el arranque de la sesión CLI. |
| Qwen local | `qwen3.5:9b`, `Q4_K_M`, Ollama `0.40.21`, CPU, contexto 4096, temperatura 0,2, razonamiento desactivado; sin historial ni herramientas. | **37,75 s** de pared. Ollama desglosó 12,394 s de carga, 7,643 s de procesamiento del prompt y 17,581 s de generación; total informado por API: 37,622 s (4,49 tokens/s de generación). |

Estas dos medidas son tiempos de la ejecución en cada configuración, no una comparación aislada de la velocidad de los modelos: Codex mide el proceso de CLI y usa infraestructura hospedada, mientras que Qwen incluye carga del modelo y generación en la CPU de este portátil.

**Resultados obtenidos:**

**Codex:**

```json
{"por_dia":{"2026-01-03":49,"2026-01-04":25.5,"2026-01-05":16},"total":90.5,"dia_mayor_venta":"2026-01-03"}
```

**Qwen:**

```json
{"por_dia":{"2026-01-03":57.5,"2026-01-04":29.0,"2026-01-05":16.0},"total":102.5,"dia_mayor_venta":"2026-01-03"}
```

La comprobación independiente es: 2 × 12,50 + 3 × 8,00 = 49,00 el 3 de enero; 1 × 12,50 + 4 × 3,25 = 25,50 el 4 de enero; y 2 × 8,00 = 16,00 el 5 de enero. El total correcto es **90,50** y la fecha con mayores ventas es **2026-01-03**. En esta ejecución Codex acertó los tres subtotales y el total; Qwen acertó la fecha máxima, pero calculó mal los dos primeros subtotales y el total. Es una sola prueba ilustrativa, no un benchmark general ni una conclusión sobre qué sistema es mejor.

### Tres pruebas con el mismo prompt

Para aislar el efecto del modo de razonamiento repetimos literalmente el prompt de ventas mostrado arriba con `qwen3.5:9b` (`Q4_K_M`), en CPU, contexto solicitado de 4096 tokens, temperatura 0,2 y semilla fija 42. No se proporcionó historial ni herramientas. La comparación inicial Codex/Qwen fue una ejecución anterior sin semilla fija; por eso la salida de Qwen difiere. En la API de Ollama, `think:true` permite que el modelo genere tokens en el campo de razonamiento antes de la respuesta final; `num_predict` limita los tokens generados en total.

#### Prueba 1 — 256 tokens, sin thinking

Configuración: `think:false`, `num_predict:256`. El modelo no generó campo de razonamiento y devolvió una respuesta en **25,78 s** de tiempo de pared (81 tokens generados; 25,647 s informados por la API).

```json
{"por_dia":{"2026-01-03":72.5,"2026-01-04":29.75,"2026-01-05":16.0},"total":118.25,"dia_mayor_venta":"2026-01-03"}
```

La respuesta no es correcta: los totales del 3 y 4 de enero y el total general están mal. Solo coincide la fecha con mayores ventas. El resultado correcto, comprobado con las multiplicaciones del prompt, es 49, 25,5 y 16 por día, y 90,5 en total.

#### Prueba 2 — 256 tokens, con thinking

Configuración: `think:true`, `num_predict:256`. Ollama devolvió el campo `message.thinking`, pero agotó los **256 tokens** sin escribir una respuesta en `message.content`. El tiempo de pared fue **75,26 s** (75,144 s informados por la API).

```text
message.thinking: presente
message.content: ""
eval_count: 256
```

Por tanto, el modelo no llegó a entregar el JSON que se le pidió. Activar thinking con el mismo límite no corrigió el cálculo: no hubo respuesta final que evaluar.

#### Prueba 3 — thinking con límites crecientes

Mantuvimos `think:true` y el resto de la configuración. Aumentamos `num_predict` progresivamente para comprobar si el modelo llegaba a terminar. En cada intento agotó el presupuesto completo y `message.content` quedó vacío:

| `num_predict` | Tokens generados | Respuesta final | Tiempo de pared |
|---:|---:|---|---:|
| 512 | 512 | Vacía | 173,74 s |
| 1024 | 1024 | Vacía | 307,01 s |
| 1536 | 1536 | Vacía | 364,65 s |
| 2048 | 2048 | Vacía | 494,96 s |
| 3072 | 3072 | Vacía | 749,49 s |

Con **3072 tokens**, Qwen tardó **12 min 29 s** y todavía no produjo la respuesta final. Se inició después una prueba con 4096, pero no se completó: el cliente cortó el primer intento al llegar a su timeout de 900 s y la repetición se interrumpió antes de recibir respuesta. No contamos esos intentos como resultados.

### Qué podemos concluir de estas pruebas

En esta tarea concreta, el modo sin thinking contestó relativamente antes, pero calculó mal; con thinking activado, el modelo dedicó cada límite probado al razonamiento y no llegó a contestar, incluso con 3072 tokens. En este equipo —Qwen3.5 9B cuantizado, Ollama en CPU y esta configuración— el coste de tiempo es demasiado alto para usarlo como razonador general y tampoco obtuvimos fiabilidad desactivando thinking.

Esto **no demuestra que Qwen no esté diseñado para razonar en general**: su ficha oficial describe capacidades de razonamiento y de uso de herramientas. La conclusión de este ensayo se limita al modelo, runtime, hardware, prompt y parámetros medidos aquí. Para las tareas de este proyecto no dependeremos de Qwen para cálculos o razonamiento largo.

Más adelante probaremos otra función: usar el modelo como despachador acotado que identifica qué agente o herramienta corresponde y le pasa la petición, por ejemplo a Codex para una tarea de agenda. El arnés tendría que proporcionarle ese mapa de agentes y ejecutar la llamada; no damos por demostrado todavía que Qwen seleccione bien o lo haga con rapidez. Un arnés puede delegar el trabajo, pero no convierte por sí mismo una respuesta errónea en una respuesta correcta.

En los siguientes apartados añadiremos contexto, servicio, recuperación y herramientas una a una. Así podremos distinguir lo que aporta el modelo de lo que construye el cliente o arnés. Las comparaciones de tareas posteriores conservarán el prompt y sus criterios junto al subapartado correspondiente. Una respuesta generada no queda validada solo porque el runtime haya funcionado.

#### 📷 Conversación interactiva con Qwen

![Captura de una conversación en la que Qwen recuerda el nombre indicado en el turno anterior y muestra las métricas de cada respuesta.](figuras/uso-de-ia-y-agentes/1_Elegir_Instalar_Entorno_Local/3_Conversacion_Qwen.png)

En esta sesión interactiva, el usuario primero indica su nombre y después pregunta cuál es; Qwen recupera el dato del historial de la conversación. La terminal también muestra el tiempo y los tokens de cada respuesta. La imagen ilustra el contexto mantenido durante una sesión abierta, no una memoria persistente entre sesiones.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Considerar una tarjeta de modelo o benchmark suficiente para elegir. | Medir una tarea representativa en el equipo y registrar versiones/configuración. |
| Seleccionar runtime antes de revisar backend y compatibilidad. | Verificar soporte del sistema y dispositivo para la versión exacta. En esta sesión Ollama desactivó por defecto la GPU integrada y usó CPU. |
| Descargar un modelo de origen o licencia poco claros. | Revisar la tarjeta y licencia de la fuente oficial antes de usarlo. |
| Cambiar modelo, prompt y contexto a la vez. | Congelar la tarea y modificar una variable por comparación. |
| Interpretar que una respuesta significa que el modelo calculó correctamente. | Comprobar la salida contra los datos; en la prueba común Qwen devolvió subtotales incorrectos. |

#### 💡 Resumen

Qwen3.5 9B es la variante de mayor tamaño seleccionada para esta configuración porque carga en el equipo, mientras que la descarga de 27B excede la RAM física. La carga funciona en CPU, aunque deja poco margen de memoria. En la prueba común, sin thinking dio una respuesta rápida pero incorrecta; con thinking no produjo respuesta final ni siquiera con 3072 tokens y 12 min 29 s. Este montaje no resulta práctico para razonamiento largo. En subapartados posteriores comprobaremos si puede servir como despachador limitado que delega en herramientas o agentes; esa posibilidad aún no está validada.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Elección de hardware](#11-del-ordenador-a-requisitos-concretos) | Proporciona los recursos visibles y límites físicos del equipo. |
| [Comparación reproducible](Evaluacion-y-automatizacion#71-comparación-reproducible-de-capacidades) | Define cómo conservar una línea base. |
| [Memoria de inferencia y cuantización](#14-memoria-de-inferencia-cuantización-y-carga-desde-disco) | Desglosa memoria de pesos, buffers y caché del contexto. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Ollama: API de chat](https://docs.ollama.com/api/chat) | Campos de petición y métricas que pueden registrarse para una ejecución local. |
| [Ollama: CLI](https://docs.ollama.com/cli) | Uso de `ollama serve`, `list`, `show`, `pull` y `run`, y conversación interactiva desde la terminal. |
| [Ollama: descarga e instalación para Linux](https://ollama.com/download/linux) | Procedimiento de instalación del runtime y disponibilidad de la descarga manual. |
| [Ollama: biblioteca de Qwen3.5](https://ollama.com/library/qwen3.5) | Etiquetas, tamaños, cuantizaciones, capacidades y licencia que publica el registro para los modelos de la familia. |
| [Qwen3.5-9B: ficha oficial del modelo](https://huggingface.co/Qwen/Qwen3.5-9B) | Arquitectura, capacidades declaradas de razonamiento y uso de herramientas, licencia e información de Qwen-Agent; no sustituyen las mediciones de este portátil. |
| [Ollama: llamadas a herramientas](https://docs.ollama.com/capabilities/tool-calling) | Cómo se definen herramientas para que un modelo las solicite y el cliente devuelva sus resultados; la integración futura aún debe probarse con esta configuración local. |
| [OpenAI API: GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna) | Modalidades, ventana de contexto y límites de salida documentados para el servicio; la ficha consultada no informa parámetros ni GPU/VRAM de inferencia. |
### 1.4. Memoria de inferencia, cuantización y carga desde disco

Que el archivo de un modelo quepa en el SSD no significa que pueda ejecutarse con la memoria disponible. Durante inferencia compiten por recursos los pesos, los buffers y estados temporales del runtime, la caché KV, el sistema operativo y otras aplicaciones. Como primera aproximación, el presupuesto debe contemplar **pesos + memoria de trabajo del runtime + caché KV + sistema y aplicaciones**; no es una fórmula exacta, porque el formato, el backend y la forma de medir cada componente cambian el resultado. Registra por separado el tamaño del archivo y las medidas de memoria, indicando si describen el proceso del modelo o el sistema completo.

En la prueba de 1.3, el archivo de Qwen3.5 9B ocupa 6,6 GB y el equipo tiene 13 GiB de RAM. Durante la ejecución se observaron 2,4 GiB disponibles y 2,9 GiB de swap en uso. Esos valores muestran presión sobre la memoria, pero `free` mide el sistema completo: por sí solos no aíslan cuánta memoria pertenecía a los pesos, al runtime o a otros procesos.

El **swap** es espacio de almacenamiento que el sistema operativo puede usar para páginas de memoria que no mantiene en RAM. No equivale a RAM ni al *streaming* de pesos que organiza un runtime: el sistema operativo y la aplicación toman esas decisiones en capas distintas. Un valor de swap en uso es una señal que conviene registrar, no una medida directa del trabajo realizado por el modelo.

![Diagrama de checkpoint en SSD, pesos y buffers en RAM/VRAM, caché KV y las diferencias entre cuantización y carga bajo demanda.](figuras/uso-de-ia-y-agentes/1_Elegir_Instalar_Entorno_Local/4_Memoria_Inferencia.svg)

El diagrama resume dos decisiones distintas: **cuántos bytes representan los pesos** y **en qué nivel de memoria residen mientras se usan**. La caché KV es otro consumidor y depende, entre otras cosas, del contexto y la arquitectura. Los nombres RAM y VRAM señalan niveles habituales, pero un equipo integrado puede compartir memoria física; no hay que sumar cifras como si siempre fueran bancos independientes.

El [SVG del diagrama](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Figuras/1_Elegir_Instalar_Entorno_Local/4_Memoria_Inferencia.svg) también está disponible como archivo editable en el repositorio de materiales.

#### Cuantización y movimiento de pesos

La **cuantización** representa pesos con menos bits para reducir su tamaño y, según el runtime y el hardware, facilitar una inferencia menos exigente en memoria. No hace el mismo trabajo que el *offloading* o el *streaming*: cuantizar cambia la representación numérica de los pesos; moverlos desde SSD o RAM a la unidad de cómputo cambia dónde residen los datos durante la inferencia. Una versión cuantizada puede alterar la precisión y no garantiza la misma salida token por token.

Algunos runtimes pueden mantener parte de los pesos en RAM/VRAM y cargar o mapear otras partes desde el almacenamiento cuando las necesitan. Esto reduce la cantidad que debe residir simultáneamente en memoria rápida, pero cada lectura desde SSD tiene latencia y ancho de banda limitados. El SSD no se convierte en RAM: se intercambia capacidad por tiempo de acceso. La configuración, el formato, la arquitectura, el sistema operativo y el runtime determinan si esta estrategia existe y cuánto ayuda.

#### Caso de estudio: Kimi K3 en `kimi-k3-in-c`

El proyecto público [`kimi-k3-in-c`](https://github.com/FareedKhan-dev/kimi-k3-in-c) implementa inferencia para Kimi K3 en C y publica una ejecución con un presupuesto de memoria de 8 GB. La documentación describe un checkpoint de 1,56 TB y lectura de partes de los pesos desde NVMe. Kimi K3 es una arquitectura *Mixture of Experts* (MoE): el enrutador selecciona expertos para cada token y esta implementación administra qué partes del modelo mantiene residentes y cuáles vuelve a leer. Es una estrategia muy específica del modelo y del motor; no se puede trasladar sin más a cualquier checkpoint o runtime.

Hay que interpretar el titular con cuidado. La campaña publicada se ejecutó en una máquina AMD EPYC 7763 con 124 vCPU, 228 GiB de RAM y NVMe medido a 3,2 GB/s; el presupuesto de 8 GB se impuso con un límite de memoria. En esa fila se informa de 8,24 GB de RSS máximo y 32,69 segundos por token. El documento también comunica una dispersión del 33,1 % entre tres ejecuciones idénticas. Por tanto, esos segundos describen una medición concreta y ruidosa, no una promesa de velocidad ni una comparación estable con un portátil. El espacio en disco, el ancho de banda, la CPU, el contexto y la duración de la generación siguen siendo relevantes.

El proyecto informa de secuencias de tokens idénticas para los doce presupuestos probados con el mismo binario y prompt. Ese resultado pertenece a esa implementación, checkpoint, tarea y método de decodificación; no significa que cualquier modo de *streaming*, cuantización, runtime o muestreo produzca siempre la misma salida.

#### 🧪 Ejemplo integrado: separar carga y ejecución con tres contextos

El programa [`4_medicion_memoria.py`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/4_medicion_memoria.py) compara Qwen3.5 9B con contextos de 2048, 4096 y 8192 tokens. Para cada valor descarga el modelo, lo carga con una petición vacía y registra esa fase. Después envía el mismo prompt de prueba, ya con el modelo residente, y mide por separado la generación. El prompt produjo 1721 tokens y la respuesta 26, por lo que cabe incluso en la ventana de 2048.

En una ejecución de referencia con Ollama sobre CPU y 13,5 GiB de RAM, la carga tardó entre 13,16 y 13,44 s. Durante la generación, el RSS máximo agregado del servidor y sus procesos `llama-server` aumentó al crecer la ventana:

| Contexto | RSS tras cargar el modelo | RSS máximo durante la generación | Mínimo de RAM disponible | Tiempo total de solicitud |
|---:|---:|---:|---:|---:|
| 2048 | 6579 MiB | 6777 MiB | 1878 MiB | 81,94 s |
| 4096 | 6643 MiB | 6841 MiB | 1776 MiB | 83,44 s |
| 8192 | 6771 MiB | 7066 MiB | 1593 MiB | 83,17 s |

En esta ejecución, el RSS máximo con contexto 8192 fue unos 289 MiB mayor que con 2048; el tiempo total se mantuvo parecido. El CSV también muestra memoria global y swap, pero esas medidas incluyen otros procesos. Cada valor se probó una vez y en orden fijo: el resultado permite ver una diferencia en este equipo, no estimar un efecto general ni un benchmark reproducible.

```bash
python3 uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/4_medicion_memoria.py
```

La [guía del ejercicio](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/README.md) explica los requisitos y las columnas `load_*` y `execution_*`. La prueba necesita Linux, Ollama activo y el modelo descargado; no descarga pesos ni prueba *offloading/streaming*.

#### 💬 Ejemplo integrado: una conversación con 2048 y 8192 tokens

El script [`4_conversacion_contexto.py`](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/4_conversacion_contexto.py) repite en dos sesiones la misma secuencia de mensajes: saludo, nombre, afición, preguntas de recuerdo y cálculo, y tres notas largas que hacen crecer el historial. Cada turno envía a Ollama el historial anterior junto con el mensaje nuevo, como requiere la [API de chat](https://github.com/ollama/ollama/blob/main/docs/api.md). El límite de contexto determina cuántos tokens puede procesar el modelo y un tamaño mayor requiere más memoria, según la [documentación de contexto de Ollama](https://github.com/ollama/ollama/blob/main/docs/context-length.mdx).

Esta ejecución de Qwen3.5 9B sobre CPU registra el tiempo total de cada respuesta y los tokens procesados:

| Turno | Mensaje | Tokens 2048 | Respuesta 2048 | Tokens 8192 | Respuesta 8192 |
|---:|---|---:|---:|---:|---:|
| 1 | Saludo | 48 | 4,38 s | 48 | 5,74 s |
| 2 | Nombre | 73 | 4,56 s | 73 | 6,15 s |
| 3 | Afición | 101 | 9,97 s | 101 | 11,15 s |
| 4 | Recuerdo del nombre | 147 | 5,35 s | 147 | 5,75 s |
| 5 | Cálculo | 181 | 5,54 s | 181 | 5,85 s |
| 6 | Recuerdo de la afición | 210 | 4,63 s | 210 | 4,85 s |
| 7 | Nota larga 1 | 1344 | 57,68 s | 1344 | 60,29 s |
| 8 | Nota larga 2 | 1202 | 59,85 s | 2505 | 61,61 s |
| 9 | Nota larga 3 | 1203 | 59,42 s | 3667 | 54,12 s |
| 10 | Recuerdo final | 1281 | 14,12 s | 3718 | 11,69 s |

Ollama aceptó todas las peticiones de ambas sesiones. Con 2048, el recuento de tokens procesados bajó de 1344 a unos 1200 al crecer la conversación; al final el modelo ya no recordó el nombre ni la afición. Con 8192, el historial llegó a 3718 tokens y el modelo respondió correctamente «Jose Luis», «ingeniería» y «180». En esta prueba el límite pequeño no detuvo la API: el efecto visible fue perder información antigua del contexto.

Las latencias de las respuestas cortas fueron parecidas y no crecieron de forma uniforme con el contexto. Las notas largas tardaron unos 54–62 s en ambos casos; el coste dominante fue procesar una entrada extensa. Cada tamaño se ejecutó una vez, por lo que estos tiempos describen esta máquina y no establecen que uno sea siempre más rápido. La guía del ejercicio documenta la ejecución, el CSV y sus límites.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Inferir la RAM necesaria únicamente del tamaño del checkpoint. | Añadir cachés, buffers, contexto y procesos del sistema; medir el pico real. |
| Interpretar la memoria disponible del sistema como RSS del modelo. | Indicar si cada cifra procede del sistema completo, de Ollama o del proceso de inferencia; no atribuirlas a otra capa. |
| Afirmar que los pesos “se buscan en disco” sin explicar el coste. | Indicar lecturas por token, ancho de banda, capacidad de disco y latencia. |
| Suponer que cuantizar y hacer *streaming* son la misma técnica. | Separar cambio de precisión de movimiento y carga de pesos. |
| Tomar el caso Kimi de 8 GB como garantía para un portátil corriente. | Citar el equipo y las condiciones de la medición, además del límite de memoria. |

#### 💡 Resumen

Cuantización reduce bits por peso; *offloading* y *streaming* reducen cuántos pesos deben permanecer a la vez en memoria rápida. Ambos pueden ayudar a ejecutar modelos mayores, pero tienen límites y compromisos distintos. El caso Kimi demuestra una posibilidad técnica concreta, no rendimiento universal.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Hardware y eficiencia](Hardware-y-familias-de-modelos#5-hardware-eficiencia-y-práctica-local) | Amplía tamaños, memorias y estimaciones de recursos. |
| [Caché KV](#24-compactación-caché-de-prompts-y-caché-kv) | Explica otro consumidor de memoria de inferencia, distinto de los pesos. |
| [Elección e instalación](#13-elegir-instalar-y-comprobar-la-base-local) | Aplicará estas diferencias a los candidatos que se midan en el equipo. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Kimi K3 in C: repositorio](https://github.com/FareedKhan-dev/kimi-k3-in-c) | Implementación, arquitectura y modo de inferencia en un presupuesto de memoria limitado. |
| [Kimi K3 in C: datos de medición](https://github.com/FareedKhan-dev/kimi-k3-in-c/blob/main/docs/data/README.md) | Equipo y almacenamiento usados en la campaña de medición; limitación de los resultados. |
| [Kimi K3 in C: rendimiento](https://github.com/FareedKhan-dev/kimi-k3-in-c/blob/main/docs/PERFORMANCE.md) | Presupuestos medidos, RSS, lecturas por token, latencia y dispersión entre ejecuciones. |
| [Ollama: API de chat](https://docs.ollama.com/api/chat) | Métricas que devuelve el runtime para una petición, como tokens y duraciones; no son una medición directa de toda la RAM del sistema. |
| [Hardware y familias de modelos](Hardware-y-familias-de-modelos#5-hardware-eficiencia-y-práctica-local) | Cuantización, memoria de pesos y rendimiento local. |

### 1.5. Servir un modelo: APIs, streaming y rendimiento

Usar un modelo local desde una aplicación suele implicar un proceso que recibe peticiones y devuelve resultados. Ese proceso puede ejecutarse solo para el usuario o escuchar como servidor local para que varios clientes lo consulten. Un cliente HTTP, una interfaz gráfica y un arnés pueden hablar con el mismo servidor; cada capa cumple una función distinta. Una API “compatible” con otra facilita reutilizar clientes, pero no garantiza que soporte todos sus campos, modelos o comportamientos.

#### APIs de Ollama: qué ofrece cada interfaz

En una instalación local, la dirección base habitual es `http://localhost:11434`. La API nativa añade rutas bajo `/api`; Ollama también ofrece interfaces compatibles con OpenAI bajo `/v1` y compatibilidad con el formato de mensajes de Anthropic.

| Interfaz documentada | Base local | Acceso cloud directo | Autenticación indicada por Ollama |
|---|---|---|---|
| API nativa | `http://localhost:11434/api` | `https://ollama.com/api` | Local: no requiere clave. Cloud directo: API key. |
| Compatibilidad OpenAI | `http://localhost:11434/v1` | `https://ollama.com/v1` | Local: el SDK puede exigir un valor `api_key`, que Ollama ignora. Cloud directo: API key. |
| Compatibilidad Anthropic Messages | Base local `http://localhost:11434`; el cliente añade `/v1/messages` | Base `https://ollama.com`; el endpoint es `/v1/messages` | Local: token de marcador ignorado. Cloud directo: API key. |

Estas son las bases que aparecen en la documentación vigente; no implica que todos los modelos o todas las funciones estén disponibles en ambos destinos. Comprueba la versión, la autenticación y las capacidades del modelo que realmente se esté usando.

| Ruta nativa | Método | Para qué sirve | Ejemplo de respuesta o uso |
|---|---|---|---|
| `/api/chat` | `POST` | Genera turnos a partir de `messages`; permite streaming, llamadas a herramientas, imágenes en modelos de visión y respuesta estructurada con `format`. | Devuelve texto en `message.content` y, si el modelo pide una herramienta, una llamada estructurada. El historial se envía en cada petición: el servidor no conserva por sí solo la conversación del cliente. |
| `/api/generate` | `POST` | Genera a partir de un `prompt`; admite plantilla/system, imágenes, sufijo para *fill-in-the-middle*, opciones de generación, modo JSON/esquema y streaming. | `response` contiene el texto; el evento final añade conteos y duraciones. |
| `/api/embed` | `POST` | Convierte uno o varios textos en vectores para búsqueda semántica, agrupación o recuperación documental. | `embeddings` contiene vectores numéricos, no texto conversacional. La dimensión y la calidad dependen del modelo. |
| `/api/tags`, `/api/ps`, `/api/version` | `GET` | Enumera modelos locales, modelos cargados en memoria y versión del servidor. | Consultas de inventario y estado; no generan contenido. |
| `/api/show` | `POST` | Inspecciona la ficha/configuración y capacidades de un modelo instalado. | Ayuda a descubrir formatos, plantilla y funciones que declara esa etiqueta. |
| `/api/pull`, `/api/push`, `/api/create`, `/api/copy` | `POST` | Descarga/publica modelos, crea una variante desde un Modelfile o importa pesos GGUF/Safetensors, y copia una etiqueta. | Operaciones de ciclo de vida del almacén; algunas requieren iniciar sesión, cargar blobs o acceder al registro. No son inferencia. |
| `/api/delete` | `DELETE` | Elimina una etiqueta/modelo del almacén local. | Acción destructiva; comprueba el identificador antes de invocarla. |
| `/api/blobs/:digest` | `HEAD` / `POST` | Comprueba si existe o carga un blob identificado por su SHA-256, como paso de importación de pesos para `/api/create`. | Ruta de bajo nivel para importar archivos; normalmente no se necesita en un cliente de chat. |

La API nativa también ofrece rutas de bajo nivel para crear blobs de modelos. El [índice oficial de endpoints](https://github.com/ollama/ollama/blob/main/docs/api.md#endpoints) sirve como referencia del catálogo completo y sus cambios; las rutas administrativas requieren más cuidado que una llamada de generación.

#### Funciones que pueden llevar las peticiones de inferencia

Además de texto normal, la API puede transportar capacidades distintas según ruta, versión y modelo:

| Función | Cómo se pide y para qué se usa | Límite que conviene recordar |
|---|---|---|
| Instrucciones y parámetros | Mensajes `system`/`user`/`assistant`, temperatura, top-p, límite de salida, secuencias de parada y opciones del runtime. | Los nombres admitidos y sus efectos dependen del modelo, de Ollama y del endpoint. |
| Streaming | `stream:true` entrega fragmentos durante la generación; `stream:false` devuelve el objeto completo al final. | El formato del flujo cambia por interfaz: JSON por líneas en la API nativa, eventos de streaming en varias rutas compatibles. |
| Llamada a herramientas | El cliente define funciones/esquemas; el modelo puede devolver argumentos para una herramienta. El arnés ejecuta la función y devuelve el resultado al modelo. | El servidor Ollama no ejecuta automáticamente cualquier herramienta del equipo; el modelo debe soportar tool calling y el cliente conserva el control. |
| Salidas estructuradas | `format:"json"` o un esquema JSON restringe la forma de la respuesta, útil para extracción y validación de datos. | Se debe validar el JSON recibido. La documentación actual indica que la salida estructurada no está disponible en Ollama Cloud. |
| Visión | Se adjuntan imágenes a los mensajes o al prompt para describirlas, clasificarlas o responder preguntas visuales. | Se requiere un modelo multimodal compatible; la API REST nativa espera imágenes codificadas en base64. |
| Razonamiento/logprobs | Algunos modelos aceptan controles de *thinking* y pueden devolver razonamiento separado; otros endpoints exponen probabilidades de tokens. | Son capacidades específicas del modelo y pueden consumir tokens de salida; no todos los SDKs/API compatibles exponen los mismos campos. |
| Embeddings | Se envían textos al endpoint de embeddings para convertirlos en vectores y luego compararlos en una base vectorial. | Se necesita un modelo de embeddings; el endpoint no responde preguntas ni crea por sí solo un sistema RAG. |

#### Interfaces compatibles y modalidades

La compatibilidad con OpenAI facilita reutilizar algunos SDKs y clientes, pero Ollama implementa un subconjunto y añade diferencias propias. Las rutas que documenta hoy incluyen:

| Ruta compatible | Usos que cubre la documentación de Ollama | Límites o requisitos |
|---|---|---|
| `POST /v1/chat/completions` | Chat, streaming, herramientas, visión, JSON, resultados reproducibles y controles de razonamiento/logprobs según modelo. | No todos los campos de OpenAI están disponibles; la lista de campos soportados está en la referencia oficial. |
| `POST /v1/completions` | Continuar/completar un prompt de texto, en modo completo o streaming, con algunos parámetros de generación. | `prompt` acepta una cadena; es una interfaz de completions, no el historial estructurado de chat. |
| `POST /v1/embeddings` | Obtener vectores desde un texto o un conjunto de textos. | Necesita modelo de embeddings; no ejecuta recuperación documental. |
| `GET /v1/models` y `GET /v1/models/{model}` | Enumerar modelos/etiquetas visibles para el cliente compatible. | La lista y metadatos reflejan el servidor al que se llamó. |
| `POST /v1/responses` | En la documentación actual: entrada/instrucciones, streaming, herramientas y resúmenes de razonamiento. | No ofrece continuidad stateful con `previous_response_id` o `conversation`; comprobar que la versión instalada incorpore esta ruta. |
| `POST /v1/audio/speech` | Texto a voz con un modelo de voz y formato de audio seleccionado. | Requiere modelo de voz compatible; la documentación indica incorporación desde Ollama 0.40.8. |
| `POST /v1/audio/transcriptions` | Transcribir un archivo de audio; idioma, texto/subtítulos y streaming parcial según modelo. | Depende de modelos de transcripción compatibles y de la versión instalada. |
| `POST /v1/audio/translations` | Traducir voz de un archivo a texto en otro idioma. | La documentación indica incorporación desde Ollama 0.40.12; idioma y formato dependen del modelo/campos admitidos. |

La interfaz compatible con Anthropic usa `POST /v1/messages` y permite mensajes multiturno, streaming, imágenes, herramientas y razonamiento en modelos compatibles. También es parcial: la documentación actual señala límites, entre ellos controles `tool_choice`, batches, caché de prompts y PDF; las imágenes se pasan en base64 y no mediante URL. No debe inferirse que una función anunciada para la API de Anthropic esté implementada sin cambios en Ollama.

La documentación oficial también publica [SDK para Python](https://github.com/ollama/ollama-python) y [SDK para JavaScript](https://github.com/ollama/ollama-js) para la API nativa. El ejercicio de este apartado usa HTTP con `urllib` para que se vean directamente la URL, el JSON enviado y la respuesta; el ejemplo con el SDK OpenAI muestra la alternativa compatible.

En la instalación examinada (`0.40.21`) probamos `/api/version`, `/api/tags`, `/api/ps`, `/api/chat`, `/v1/models` y `/v1/chat/completions`. No probamos en este apartado embeddings, herramientas, imágenes ni audio: aparecen aquí como capacidades documentadas, no como resultados de esta máquina. En particular, el catálogo actual puede incluir endpoints que una versión anterior no tiene; comprueba el número de versión y las capacidades del modelo antes de depender de ellos.

La misma solicitud de chat puede enviarse con `curl`:

```bash
curl http://localhost:11434/api/chat \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "qwen3.5:9b",
    "messages": [{"role": "user", "content": "Explica qué es una API en una frase."}],
    "stream": false,
    "options": {"temperature": 0}
  }'
```

En Python, el cliente prepara y envía la petición HTTP, y lee el JSON recibido; Ollama ejecuta la inferencia en el servidor. El ejemplo completo del repositorio usa `urllib` de la biblioteca estándar. También se puede adaptar un cliente del SDK de OpenAI a la ruta compatible; el paquete `openai` es una dependencia adicional y el argumento `api_key` de ese ejemplo local se requiere por el constructor del SDK, pero la documentación de Ollama indica que se ignora en el servidor local.

```python
from openai import OpenAI

cliente = OpenAI(base_url="http://localhost:11434/v1/", api_key="ollama")
respuesta = cliente.chat.completions.create(
    model="qwen3.5:9b",
    messages=[{"role": "user", "content": "Responde hola."}],
)
print(respuesta.choices[0].message.content)
```

En el uso local habitual no se necesita API key. Ollama enlaza por defecto a `127.0.0.1:11434`; si se cambia la dirección para aceptar conexiones de la red, una API key ficticia no protege el servidor. Hay que limitar quién puede alcanzar el puerto y, cuando se permita acceso remoto, colocar delante un proxy o una capa de autenticación y controles de red adecuados.

En una respuesta normal, el cliente espera al resultado completo. Con **streaming**, el servidor transmite partes de la respuesta a medida que se generan, lo que permite mostrar antes el primer texto aunque no reduzca necesariamente el tiempo total. Para medir el servicio conviene separar **latencia hasta el primer token** (TTFT), intervalo entre tokens o tiempo por token de salida (ITL/TPOT), duración completa y tokens por segundo. El resultado depende del tamaño de la entrada, la longitud de salida, hardware, concurrencia, cachés y configuración; no compares medidas hechas con cargas distintas.

Los servidores pueden agrupar trabajo de varias peticiones mediante *batching* o procesamiento continuo. Esto puede aumentar el rendimiento agregado del hardware y también introducir espera entre solicitudes. Para el objetivo del proyecto basta entender el compromiso entre rapidez percibida de una petición, rendimiento total y uso de recursos; el diseño de despliegues distribuidos queda fuera del alcance.

Servir por red también crea una frontera de seguridad. Una API enlazada solo a `localhost` puede quedar disponible en el propio equipo; una dirección accesible desde la red amplía quién puede intentar llamarla. Autenticación, límites y configuración de red dependen del servidor concreto. No expongas un servidor de inferencia a una red pública solo porque acepte una API key: comprueba qué endpoints protege y qué permisos concede.

En Codex compararemos solo la experiencia observable —cuándo aparece la primera parte de la respuesta, el tiempo total y las métricas que presenta la interfaz—. No inferiremos el protocolo, las colas, el batching ni la infraestructura interna que no estén expuestos.

#### Práctica: mismo prompt, tres formas de servicio

El [cliente Python de la API de Ollama](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/5_cliente_api_ollama.py) envía el mismo prompt con `/api/chat` en tres condiciones: respuesta completa, streaming y dos clientes simultáneos. Antes de medir, realiza una petición corta de calentamiento para cargar el modelo; el calentamiento queda fuera de las filas comparadas. Fija semilla, temperatura, contexto solicitado y máximo de salida para reducir diferencias entre casos. No descarga modelos ni inicia o detiene el servidor.

![Diagrama del cliente Python, las rutas de la API de Ollama, el servidor con su runtime y modelo, y las dos formas de devolver la respuesta.](figuras/uso-de-ia-y-agentes/1_Elegir_Instalar_Entorno_Local/5_API_Ollama.svg)

El archivo [SVG editable del diagrama](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Figuras/1_Elegir_Instalar_Entorno_Local/5_API_Ollama.svg) separa petición y respuesta y sitúa el límite de red.

El cliente registra TTFT solo para streaming. Con respuesta completa, el cliente recibe el cuerpo cuando termina la generación, así que el TTFT no se observa. El tiempo entre fragmentos no es necesariamente ITL por token: un fragmento puede contener varios tokens. La API ofrece `prompt_eval_count`, `eval_count`, `prompt_eval_duration` y `eval_duration`; de estos últimos se calcula la tasa de generación que aparece en la tabla. La duración de pared añade la experiencia completa que observa el cliente.

| Condición | Duración pared | TTFT | Prefill API | Generación API | Tokens/s API | Tokens/s pared |
|---|---:|---:|---:|---:|---:|---:|
| Completa (`stream:false`) | 14,989 s | No observable | 2,395 s | 12,535 s | 3,351 | 2,802 |
| Streaming (`stream:true`) | 13,078 s | 0,488 s | 0,479 s | 12,589 s | 3,336 | 3,211 |
| Dos clientes, cliente 1 | 26,773 s | 13,419 s | 0,502 s | 13,357 s | 3,144 | 1,569 |
| Dos clientes, cliente 2 | 12,907 s | 0,464 s | 0,453 s | 12,439 s | 3,377 | 3,254 |

La tabla procede de una ejecución con Ollama **0.40.21**, `qwen3.5:9b` en cuantización `Q4_K_M`, Ryzen 7 5700U, 13 GiB de RAM y ejecución en CPU. Se calentó el modelo antes de medir. Todas las filas usaron la misma frase de prompt, `num_ctx=2048`, máximo de 80 tokens de salida, temperatura 0 y semilla 42; cada petición produjo 42 tokens. Es una sola pasada, sin intervalos de confianza ni repeticiones, por lo que solo describe esta máquina y esta ejecución.

Cada respuesta de streaming llegó en 41 fragmentos; la mediana entre fragmentos fue de 0,298–0,318 s. Esa separación no equivale a ITL por token. La respuesta completa no expone el instante del primer token al cliente. Streaming mostró contenido en aproximadamente medio segundo cuando la petición se atendió de inmediato; en concurrencia, una de las solicitudes esperó unos 13,4 segundos antes de su primer fragmento. Los tiempos ilustran latencia y espera visibles; no permiten afirmar cómo Ollama planificó la cola o si agrupó internamente las peticiones. No se midió memoria ni se extrapoló capacidad para más clientes.

En una comprobación separada, `/api/version`, `/api/tags`, `/api/ps` y `/v1/models` respondieron, igual que las solicitudes POST a `/api/chat` y `/v1/chat/completions`. En la ruta compatible, un primer límite de cinco tokens se consumió en razonamiento y terminó con `finish_reason=length` y contenido vacío; al permitir 80 tokens y enviar `reasoning_effort:"none"`, Qwen devolvió `COMPATIBLE`. Esto muestra que hay que ajustar los campos y límites al modelo. La tabla de rendimiento compara la API nativa `/api/chat` y sí recibió contenido completo en todas las peticiones.

Para repetirla desde la raíz del repositorio clonado, con Ollama activo y `qwen3.5:9b` descargado:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/5_cliente_api_ollama.py
```

La salida estándar es CSV y se puede guardar para analizarla:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/5_cliente_api_ollama.py > /tmp/ollama_api.csv
```

El código incluye errores HTTP y de conexión en la salida. No guarda claves ni escribe la respuesta del modelo en el CSV; las respuestas se muestran aparte por `stderr`.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Llamar runtime, servidor y API al mismo componente. | Identificar el proceso que ejecuta los pesos, el proceso que recibe peticiones y el contrato que usa el cliente. |
| Suponer que compatibilidad con una API significa compatibilidad total. | Revisar campos, endpoints y limitaciones de la versión desplegada. |
| Interpretar streaming como una respuesta que termina antes. | Separar cuándo aparece el primer token del tiempo total de generación. |
| Publicar el servidor en toda la red para que otro cliente lo encuentre. | Revisar dirección de escucha, autenticación, firewall y endpoints expuestos. |
| Comparar tokens/s con peticiones de longitudes distintas. | Registrar entrada, salida, concurrencia, hardware y parámetros de la prueba. |

#### 💡 Resumen

Un servidor permite consultar el modelo desde clientes; una API define cómo se comunican. Streaming mejora la entrega progresiva, mientras que los indicadores de latencia y rendimiento describen partes diferentes de la experiencia. La dirección de red y la autenticación determinan quién puede alcanzar el servicio.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Runtime e inferencia](#12-qué-hace-un-modelo-y-qué-aporta-un-runtime) | Sitúa el servidor y el cliente entre el runtime y el arnés. |
| [Generación y parámetros](#25-generación-parámetros-y-salidas-estructuradas) | Los parámetros configurados afectan a la salida y a las mediciones. |
| [Comparación reproducible](Evaluacion-y-automatizacion#71-comparación-reproducible-de-capacidades) | Fija carga, métricas y condiciones para comparar resultados. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Ollama: introducción a la API](https://docs.ollama.com/api/introduction) | URL base local y cloud, familias de interfaz y llamadas iniciales. |
| [Ollama: índice de endpoints nativos](https://github.com/ollama/ollama/blob/main/docs/api.md#endpoints) | Rutas de generación, modelos, blobs, embeddings y operaciones del servidor local. |
| [Ollama: API nativa de chat](https://docs.ollama.com/api/chat) | Mensajes, streaming, opciones y métricas de una respuesta. |
| [Ollama: API de generación](https://docs.ollama.com/api/generate) | Generación a partir de un prompt y campos de la respuesta. |
| [Ollama: API de embeddings](https://docs.ollama.com/api/embed) | Representación de texto mediante vectores. |
| [Ollama: tool calling](https://docs.ollama.com/capabilities/tool-calling) | Esquemas de herramientas, respuesta del modelo, ejecución por el cliente y envío del resultado. |
| [Ollama: visión](https://docs.ollama.com/capabilities/vision) | Envío de imágenes a modelos multimodales y requisitos de codificación de la API REST. |
| [Ollama: salidas estructuradas](https://docs.ollama.com/capabilities/structured-outputs) | Modo JSON, esquemas, validación y diferencia documentada con Ollama Cloud. |
| [Ollama: compatibilidad con OpenAI](https://docs.ollama.com/api/openai-compatibility) | Subconjunto de rutas y campos compatibles, streaming y limitaciones. |
| [Ollama: compatibilidad con Anthropic](https://docs.ollama.com/api/anthropic-compatibility) | Uso de clientes Messages de Anthropic, streaming, herramientas y compatibilidad parcial. |
| [Ollama: autenticación](https://docs.ollama.com/api/authentication) | Diferencia entre acceso local y solicitudes cloud autenticadas. |
| [Ollama: FAQ de servidor](https://docs.ollama.com/faq#how-can-i-expose-ollama-on-my-network) | Dirección de escucha por defecto y configuración para acceso desde red. |
| [vLLM: métricas de benchmark](https://docs.vllm.ai/en/stable/benchmarking/cli/) | Diferencias entre TTFT, ITL, TPOT, latencia y medidas de servicio. |

### 1.6. Optimización avanzada de inferencia y escalado

El rendimiento de inferencia depende de cuánto trabajo hay que hacer y de cómo el runtime organiza ese trabajo sobre CPU, GPU, memoria y red. Las técnicas avanzadas optimizan objetivos diferentes: reducir la memoria por petición, atender más peticiones, reducir el tiempo al primer token o acelerar cada token generado. No existe una opción que mejore todas las métricas a la vez.

#### Programación de varias peticiones y memoria KV

Con batching estático, un conjunto de peticiones se procesa como una unidad y una petición corta puede quedar esperando a la larga. El **continuous batching** vuelve a planificar el lote a medida que terminan o aparecen solicitudes. Para que las longitudes diferentes no obliguen a reservar una región contigua grande para cada caché, runtimes como vLLM administran la caché KV en bloques paginados. La paginación puede reducir fragmentación y facilitar compartir prefijos; la caché KV sigue consumiendo memoria y debe limitarse. El **chunked prefill** divide el procesamiento de prompts largos para que no acapare toda la GPU e impida avanzar peticiones que ya están generando.

#### Prefill, decode y speculative decoding

El **prefill** procesa los tokens de entrada y crea el estado/caché necesario. El **decode** genera tokens de salida uno tras otro. En algunos servicios se separan en grupos de máquinas diferentes (*disaggregated prefill/decode*) para dimensionar cada etapa y aislar sus cargas. Esto exige transferir estado KV entre instancias y puede ser excesivo para una sola máquina.

El **speculative decoding** usa un modelo borrador o un método de propuesta para sugerir varios tokens; el modelo objetivo verifica cuáles acepta según su distribución. Cuando las propuestas coinciden con el modelo objetivo, puede aumentar la velocidad sin cambiar la distribución objetivo bajo el procedimiento de verificación compatible. El borrador ocupa recursos y no siempre se acepta lo suficiente para compensar: se mide con el modelo, hardware, tráfico y longitud de salida reales.

#### Adaptadores existentes durante la inferencia

Un adaptador **LoRA** entrenado guarda una actualización pequeña que se aplica a un modelo base compatible. Durante la inferencia, un runtime puede cargar uno o varios adaptadores junto con la base y seleccionar cuál usa una solicitud. Compartir la base puede ahorrar duplicar sus pesos si hay varias variantes especializadas, pero cargar y cambiar adaptadores también usa memoria y puede añadir latencia. El formato, arquitectura base y runtime deben ser compatibles. Aquí estudiaremos carga y serving de un adaptador ya preparado; cómo se entrenó pertenece a [Fundamentos y entrenamiento](Fundamentos-y-entrenamiento-de-modelos-de-IA#4-cómo-se-entrena-y-se-adapta-un-modelo).

#### Ejecutar entre varias GPU o nodos

| Estrategia | Qué reparte o replica | Para qué sirve y qué cuesta |
|---|---|---|
| Tensor parallelism | Divide operaciones/pesos dentro de capas entre GPU. | Puede hacer caber o acelerar una réplica; necesita comunicación frecuente y una interconexión adecuada. |
| Pipeline parallelism | Coloca grupos de capas en etapas distintas. | Reparte modelos muy profundos o grandes; puede dejar etapas esperando si el pipeline no se llena. |
| Data parallelism | Replica el modelo y procesa peticiones independientes en réplicas. | Aumenta capacidad para más solicitudes si hay memoria para cada réplica. |
| Expert parallelism | Distribuye expertos de una arquitectura Mixture-of-Experts. | Aprovecha que cada token activa parte de los expertos; el balanceo y el tráfico entre GPU condicionan el rendimiento. |

Estas formas se pueden combinar en sistemas multi-GPU y multi-nodo. Antes de distribuir, se compara con una GPU capaz de alojar el modelo: comunicación, coordinación, fallos y configuración pueden anular la ganancia. La lectura de pesos desde SSD descrita en 1.4, la cuantización y el paralelismo resuelven cuellos de botella distintos. Ninguna permite deducir rendimiento solo a partir del tamaño del checkpoint.

Para el itinerario local basta con comprender las métricas y medir optimizaciones que soporte el runtime y el hardware escogido. El diagrama de sistemas grandes enseña la arquitectura, pero no se presentará como práctica local si no hay los aceleradores necesarios.

#### Práctica: dos clientes y el límite paralelo de Ollama

El cliente [6_comparar_paralelismo.py](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/6_comparar_paralelismo.py) envía dos peticiones iguales primero en secuencia y después a la vez. Compara dos configuraciones de servidor, `OLLAMA_NUM_PARALLEL=1` y `2`. Calienta el modelo antes de medir, así que las tablas reflejan ejecución con el modelo residente. El contexto solicitado es 2048 tokens y la salida está limitada a 64.

La configuración se fija al arrancar el servidor, no desde cada petición. Con el servidor Ollama cerrado, inicia cada caso desde la raíz del clon:

```bash
OLLAMA_MODELS="$PWD/modelos/almacen" OLLAMA_NUM_PARALLEL=1 ollama serve
```

En otra terminal, desde la raíz del clon, ejecuta el cliente y guarda su CSV:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/6_comparar_paralelismo.py --server-parallelism 1 > /tmp/ollama_paralelo_1.csv
```

Detén Ollama con `Ctrl+C`, vuelve a iniciarlo con `OLLAMA_NUM_PARALLEL=2` y repite el cliente con `--server-parallelism 2`. Conserva la salida de inicio para comprobar el ajuste: en esta ejecución Ollama lanzó el runner con `-c 2048 -np 1` y `-c 4096 -np 2`, respectivamente. `--server-parallelism` queda registrado en el CSV como etiqueta; el programa no puede verificar por sí solo el entorno efectivo del proceso servidor.

![Diagrama del ciclo prefill/decode y la caché KV, el reemplazo de peticiones en batching continuo, el efecto de permitir una o dos solicitudes paralelas y la verificación de tokens especulativos.](figuras/uso-de-ia-y-agentes/1_Elegir_Instalar_Entorno_Local/6_Optimizacion_Inferencia.svg)

El [SVG editable](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Figuras/1_Elegir_Instalar_Entorno_Local/6_Optimizacion_Inferencia.svg) ayuda a distinguir mecanismos que reducen espera, reutilizan memoria o proponen tokens. El experimento mide el efecto visible de la concurrencia configurada; no demuestra que este runtime use el batching continuo o la paginación KV de vLLM.

Las dos configuraciones se ejecutaron una vez, con Ollama 0.40.21, Qwen3.5 9B `Q4_K_M`, Ryzen 7 5700U, 13 GiB de RAM y ejecución en CPU. El modelo se calentó antes de medir. En cada solicitud la API informó 58 tokens de entrada y 38 de salida; las cuatro respuestas de cada caso copiaron el texto esperado. La memoria se muestreó cada 0,1 s aproximadamente.

| Límite del servidor | Cliente concurrente | TTFT | Tiempo de respuesta | Generación API | Tokens/s API |
|---:|---|---:|---:|---:|---:|
| 1 | 1 | 11,749 s | 22,941 s | 11,191 s | 3,395 |
| 1 | 2 | 0,479 s | 11,285 s | 10,805 s | 3,517 |
| 2 | 1 | 1,077 s | 15,168 s | 14,089 s | 2,697 |
| 2 | 2 | 0,422 s | 14,888 s | 14,461 s | 2,628 |

| Configuración durante las dos peticiones simultáneas | Tiempo hasta que terminan ambas | Tokens/s agregados de pared | RSS máximo de Ollama | RAM disponible mínima | Swap usado máximo |
|---|---:|---:|---:|---:|---:|
| `OLLAMA_NUM_PARALLEL=1` | 22,941 s | 3,31 | 6744 MiB | 1823 MiB | 2608 MiB |
| `OLLAMA_NUM_PARALLEL=2` | 15,168 s | 5,01 | 6963 MiB | 1627 MiB | 2609 MiB |

Con una ranura, una solicitud empezó mientras la otra esperaba; con dos, ambas se procesaron a la vez. En esta pasada, las dos terminaron unos 7,8 segundos antes con el límite 2 y la tasa agregada subió, aunque cada cliente generó más despacio porque compartían CPU. El RSS máximo aumentó unos 219 MiB y la RAM disponible mínima bajó unos 196 MiB. El swap ya estaba alrededor de 2,6 GiB, así que esta medición no indica que toda esa cantidad la causara la prueba.

Son resultados de una pasada y de esta carga concreta, no una estimación estadística ni una predicción para otras máquinas. Se ejecutó primero el límite 1 y después el 2; además, las cachés del sistema y del runtime pueden afectar los tiempos. La API y el cliente permiten observar respuesta, cola y recursos, pero no atribuirlos a un algoritmo interno concreto. Para comparar de forma rigurosa conviene repetir y alternar el orden de las configuraciones.

#### Ejercicio: elegir el paralelismo

Asocia cada escenario con una estrategia y justifica qué coste de comunicación o memoria aceptarías:

| Escenario | Estrategia que investigarías | Pregunta para comprobar la elección |
|---|---|---|
| Un modelo no cabe en una GPU, pero hay varias con interconexión rápida. | Tensorial | ¿La comunicación frecuente entre capas compensa repartir sus operaciones? |
| Un modelo profundo se coloca por grupos de capas en varios dispositivos. | Pipeline | ¿Las etapas se mantienen ocupadas o una etapa lenta deja las demás esperando? |
| Hay varias GPU con memoria suficiente y muchas peticiones independientes. | Datos | ¿Cuánta capacidad adicional aporta replicar el modelo en lugar de repartirlo? |
| Un modelo MoE reparte sus expertos entre dispositivos. | Expertos | ¿Cómo afectan el balanceo de tokens y el tráfico hacia los expertos al resultado? |

La práctica está preparada para repetirse desde [la guía del apartado 1](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/README.md#concurrencia-y-paralelismo-del-servidor). Su salida informa peticiones individuales; el resumen de arriba calcula tiempo de finalización y rendimiento agregado a partir de ambas.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Creer que throughput alto implica baja latencia para cada petición. | Medir latencia por petición y tokens por segundo agregados, a distintas concurrencias. |
| Suponer que el KV cache desaparece con continuous batching. | Medir y limitar memoria KV por secuencia y por servidor. |
| Activar speculative decoding sin revisar tasa de aceptación. | Comparar latencia, memoria y distribución/salida sobre las tareas reales. |
| Confundir las cuatro formas de paralelismo. | Dibujar qué se divide, replica o mueve y qué comunicación introduce. |
| Suponer que un clúster acelera una petición sin costo. | Incluir transferencia, sincronización, tamaño de lote y utilización de cada etapa. |
| Cargar cualquier adaptador sobre cualquier checkpoint. | Comprobar arquitectura/base y versión; probar calidad, memoria y latencia tras cargarlo. |

#### 💡 Resumen

Los servidores modernos reorganizan la inferencia mediante batching continuo, gestión de KV, prefill/decode, especulación y paralelismo. Los adaptadores existentes pueden especializar una base compartida, con requisitos de compatibilidad. Son técnicas dependientes del workload y del hardware; se validan con latencia, rendimiento, memoria y calidad, no por el nombre de la técnica.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Memoria de inferencia](#14-memoria-de-inferencia-cuantización-y-carga-desde-disco) | Separa memoria de pesos, buffers y caché KV. |
| [Caché KV](#24-compactación-caché-de-prompts-y-caché-kv) | Explica el estado de atención que el servidor administra. |
| [Observabilidad de producción](Evaluacion-y-automatizacion#74-observabilidad-fiabilidad-y-operación-en-producción) | Reúne métricas y operación sostenida del servicio. |
| [Ajuste y LoRA](Fundamentos-y-entrenamiento-de-modelos-de-IA#4-cómo-se-entrena-y-se-adapta-un-modelo) | Explica el entrenamiento que produce adaptadores; aquí se estudia su uso al servir. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [vLLM: características del motor](https://docs.vllm.ai/en/stable/) | PagedAttention, continuous batching, chunked prefill, speculative decoding, prefijo cacheado y paralelismo. |
| [Ollama 0.40.21: FAQ de concurrencia](https://github.com/ollama/ollama/blob/v0.40.21/docs/faq.mdx#how-does-ollama-handle-concurrent-requests) | Ajuste `OLLAMA_NUM_PARALLEL`, solicitudes en cola y aumento de memoria/contexto al permitir concurrencia en la versión probada. |
| [vLLM: speculative decoding](https://docs.vllm.ai/en/latest/features/speculative_decoding/) | Propósito, métodos, workloads donde puede ayudar y necesidad de medir aceptación/costo. |
| [vLLM: paralelismo y escalado](https://docs.vllm.ai/en/latest/serving/parallelism_scaling/) | Estrategias de una o varias GPU/nodos y sus criterios de uso. |
| [vLLM: serving distribuido de prefill/decode](https://docs.vllm.ai/en/latest/features/disagg_prefill/) | Separación experimental de etapas y transferencia de caché KV. |
| [Hugging Face: PEFT en inferencia](https://huggingface.co/docs/transformers/peft) | Cargar, activar o desactivar adaptadores sobre el modelo base. |
| [vLLM: serving de LoRA](https://docs.vllm.ai/en/latest/features/lora/) | Servir adaptadores LoRA y cargarlos dinámicamente en runtimes compatibles. |

### 💡 Ideas clave del apartado

- La selección comienza en las tareas y en las limitaciones medidas del equipo.
- El runtime ejecuta el modelo, pero no por eso gestiona un agente.
- Peso del modelo, caché KV y buffers consumen memoria de manera distinta.
- Streaming desde disco puede reducir memoria residente a cambio de más lecturas y latencia.
- El servicio añade una interfaz de red/cliente y permite medir latencia y rendimiento sin confundirlos con calidad del modelo.
- Las optimizaciones de serving y los adaptadores se eligen según la carga, compatibilidad y hardware; deben medirse en vez de asumirse.

## 2. Prompts, tokens y ventana de contexto

¿Qué información llega al modelo, cómo se representa y cuánto puede procesar en una interacción? Estos conceptos se probarán primero con el cliente local directo y Codex; cuando el agente local pueda gestionar contexto, repetiremos la comparación para identificar lo que añadió el arnés.

### 🧠 Mapa del apartado

```mermaid
flowchart LR
    P["Prompt y criterios"] --> T["Tokenización"]
    T --> W["Presupuesto de ventana"]
    W --> C["Selección de contexto por el sistema"]
    C --> K["Compactación y cachés"]
    K --> G["Parámetros y salidas estructuradas"]
    G --> MM["Entradas y salidas multimodales"]
    MM --> RC["Cómputo adicional en inferencia"]
    click P "#21-instrucciones-prompts-y-salidas-comprobables" "Diseñar el prompt"
    click T "#22-tokens-y-tokenización" "Ver tokens"
    click W "#23-ventana-de-contexto-frente-a-contexto-gestionado" "Entender la ventana"
    click C "#23-ventana-de-contexto-frente-a-contexto-gestionado" "Comparar contexto gestionado"
    click K "#24-compactación-caché-de-prompts-y-caché-kv" "Distinguir cachés y compactación"
    click G "#25-generación-parámetros-y-salidas-estructuradas" "Controlar generación"
    click MM "#26-modelos-multimodales-texto-imagen-audio-y-vídeo" "Procesar varios tipos de contenido"
    click RC "#27-modelos-de-razonamiento-y-cómputo-en-inferencia" "Medir cómputo en inferencia"
```

### 2.1. Instrucciones, prompts y salidas comprobables

Un prompt es la entrada que prepara una petición al modelo; en productos conversacionales suele formar parte de una serie de mensajes con roles y metadatos. Un buen prompt reduce ambigüedades al declarar objetivo, datos que puede usar, límites y resultado requerido. Aun así, una instrucción detallada no garantiza que la respuesta sea cierta ni que se cumpla.

La aplicación normalmente no concatena los roles como etiquetas improvisadas. Cada modelo de chat puede esperar una **plantilla de conversación** que convierte mensajes `system`, `user`, `assistant` y, cuando corresponda, resultados de herramientas en tokens y marcadores específicos. La plantilla forma parte del contrato de uso del modelo: dos modelos pueden recibir la misma conversación con una serialización diferente. Se debe usar la plantilla o processor que corresponda al checkpoint y verificar si el cliente la aplica automáticamente.

Para cada comparación fijaremos antes una rúbrica. En una tarea de notas ficticias, por ejemplo, pediremos una lista de acuerdos y que cada elemento cite el fragmento fuente. En una tarea de programación, pediremos explicar el cambio antes de aplicarlo y definiremos qué prueba debe confirmarlo. Después se ejecuta el mismo prompt en el cliente mínimo y Codex, manteniendo las entradas y criterios. La persona revisa resultado y errores, no solo el tono convincente.

Codex puede recibir archivos abiertos o selecciones añadidas al prompt del IDE. El cliente mínimo local no descubrirá por sí solo esos archivos; la entrada se proporciona explícitamente. Más adelante el arnés local podrá preparar contexto y comparar cómo cambia el resultado, pero no cambia la naturaleza probabilística de la generación.

#### Práctica: dos prompts en dos entornos

Usamos las mismas notas ficticias de una reunión y repetimos **cada texto de prompt literalmente** en los dos entornos. Así quedan cuatro ejecuciones: Qwen con el prompt inicial y el mejorado, y GPT-6 Luna con esos mismos dos textos. La rúbrica se fija antes de examinar las salidas. Se usó Qwen3.5 9B `Q4_K_M` con Ollama 0.40.21 en un Ryzen 7 5700U con 13 GiB de RAM; Codex CLI 0.177.3 llamó a `gpt-6-luna` con esfuerzo `none`. Ollama recibió temperatura 0, semilla 42, contexto 4096 y máximo de salida 512; cada celda es una sola ejecución, no un benchmark estadístico.

Los dos textos exactos (incluidas las notas) fueron:

**Prompt P1 — inicial:**

```text
Resume estas notas de la reunión y dime qué se decidió:

Notas ficticias de la reunión del proyecto Atlas (12 de junio):
[N1] Participan José, Marta y Pablo.
[N2] José propone probar el prototipo del sensor en el banco antes del viernes.
[N3] Marta fija como límite de presupuesto 250 €, pero aclara que la compra no está aprobada y pide dos ofertas antes de decidir.
[N4] Pablo dice que puede hacer la prueba el jueves a las 16:00. José responde: «Mañana confirmo si esa hora nos sirve».
[N5] El grupo acuerda preparar una comparativa de dos sensores. Marta se encarga de hacerla antes del miércoles.
[N6] No consta una decisión final sobre la compra ni una fecha confirmada para la prueba.
```

**Prompt P2 — mejorado:**

```text
Analiza las notas de la reunión del proyecto Atlas que aparecen abajo. Usa únicamente esa información. Separa los acuerdos confirmados de las propuestas y los asuntos pendientes; no conviertas una propuesta en acuerdo ni completes datos ausentes.

Devuelve dos secciones:
1. Acuerdos: una tabla con acción, responsable, plazo y evidencia (ID de nota).
2. Pendiente de confirmar: decisiones o fechas que las notas dejan abiertas, también con su ID.

Si un campo no está indicado, escribe «no indicado». Sé conciso y no inventes información.

Notas:
[N1] Participan José, Marta y Pablo.
[N2] José propone probar el prototipo del sensor en el banco antes del viernes.
[N3] Marta fija como límite de presupuesto 250 €, pero aclara que la compra no está aprobada y pide dos ofertas antes de decidir.
[N4] Pablo dice que puede hacer la prueba el jueves a las 16:00. José responde: «Mañana confirmo si esa hora nos sirve».
[N5] El grupo acuerda preparar una comparativa de dos sensores. Marta se encarga de hacerla antes del miércoles.
[N6] No consta una decisión final sobre la compra ni una fecha confirmada para la prueba.
```

P1 y P2 se enviaron completos, sin historial previo. Cada texto se reutilizó sin cambios con ambos modelos; la siguiente tabla compara las cuatro respuestas. El [script](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/1_comparar_prompts.py) conserva esos literales y su construcción.

| Ejecución | Cómo se introdujo | Resultado observado | Rúbrica |
|---|---|---|---:|
| Qwen + P1 | Un mensaje `user` en `POST /api/chat`; sin historial, mensaje `system` ni herramientas. | Identifica el acuerdo principal y conserva la compra y la fecha de prueba como pendientes. No cita IDs de notas. | 2 + 2 + 2 + 0 = **6/8** |
| Qwen + P2 | El mismo endpoint y estructura; cambia únicamente el texto de `content`. | Devuelve la tabla de acuerdos y separa los pendientes; incluye IDs como evidencia. | 2 + 2 + 2 + 2 = **8/8** |
| GPT-6 Luna + P1 | El texto completo se pasó por `stdin` a `codex exec --model gpt-6-luna -`. | Resume correctamente el acuerdo y los asuntos abiertos, pero no aporta IDs para verificar cada afirmación. | 2 + 2 + 2 + 0 = **6/8** |
| GPT-6 Luna + P2 | Igual canal y ajustes de Codex; solo cambia el texto enviado por `stdin`. | Organiza acuerdos y pendientes en tablas y añade referencias `[N#]`. | 2 + 2 + 2 + 2 = **8/8** |

**Rúbrica manual común** — cada dimensión vale 0, 1 o 2 puntos, en el orden de la columna anterior: factualidad + acuerdo/cobertura + incertidumbre + trazabilidad. La evaluación se hizo sobre las respuestas guardadas; no la calculó ningún modelo.

| Criterio | Qué se comprueba |
|---|---|
| Factualidad | Que no contradiga ni añada hechos ajenos a las notas. |
| Acuerdo y cobertura | Que identifique la comparativa, a Marta y el plazo del miércoles. |
| Incertidumbre | Que mantenga la prueba y la compra como propuestas o pendientes, no como decisiones cerradas. |
| Trazabilidad | Que cite los IDs de las notas suficientes para revisar las afirmaciones clave. |

En esta ejecución, P1 obtuvo los tres primeros criterios completos en ambos entornos, pero cero en trazabilidad. P2 obtuvo la puntuación máxima en los cuatro criterios. La mejora observada fue sobre todo de **auditabilidad y forma**: los modelos ya encontraron el acuerdo principal con P1, así que esta única prueba no demuestra que P2 aumente la exactitud factual en general.

#### Cómo recibió el prompt cada entorno

**Qwen vía Ollama.** El cliente Python envía cada texto como el contenido de un mensaje con rol `user`. Ollama lo procesa con la plantilla de conversación asociada al modelo; el cliente no concatena manualmente etiquetas de roles ni reenvía turnos anteriores.

```json
{
  "model": "qwen3.5:9b",
  "messages": [{"role": "user", "content": "<texto literal de P1 o P2, con las notas>"}],
  "stream": false,
  "think": false,
  "options": {"temperature": 0, "seed": 42, "num_ctx": 4096, "num_predict": 512}
}
```

**GPT-6 Luna vía Codex CLI.** El programa abre una ejecución independiente de Codex para cada texto y lo escribe en la entrada estándar. El guion `-` indica a Codex que `stdin` contiene el prompt completo. Se usaron sandbox de solo lectura, sesión efímera y esfuerzo de razonamiento `none`.

```bash
codex exec --model gpt-6-luna \
  --sandbox read-only --ephemeral --skip-git-repo-check \
  --ignore-user-config -c model_reasoning_effort=none -
```

La llamada de Codex incorpora también el arnés e instrucciones de sistema de Codex; por eso esta comparación **no aísla solo los pesos de GPT-6 Luna frente a Qwen**. Los tiempos se guardan para repetir y revisar la ejecución, pero no se comparan como si ambos caminos midieran el mismo servicio: Qwen corre en CPU local y Codex consulta un servicio gestionado mediante su CLI.

![Diagrama: mismos datos, dos prompts, dos vías de entrada y una rúbrica común.](figuras/uso-de-ia-y-agentes/2_Prompts_Tokens_Y_Ventana_De_Contexto/1_Estructura_Prompt.svg)

- [Código ejecutable y guía de repetición](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/README.md).
- [Script Python de las cuatro llamadas](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/1_comparar_prompts.py).
- [Respuestas y metadatos de esta ejecución](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/1_resultados_comparacion.json).
- [SVG editable de la comparación](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Figuras/2_Prompts_Tokens_Y_Ventana_De_Contexto/1_Estructura_Prompt.svg).

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Pedir una respuesta «correcta» sin definir qué cuenta como correcta. | Fijar criterios observables antes de comparar. |
| Añadir contexto ilimitado esperando precisión automática. | Incluir solo evidencia pertinente y comprobar citas o salidas. |
| Considerar una instrucción escrita como una garantía de cumplimiento. | Separar guiar al modelo de validar y controlar efectos. |

#### 💡 Resumen

Una petición clara permite evaluar mejor, pero no elimina errores. Entradas, restricciones y criterios se fijan antes de la comparación.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Ventana de contexto](#23-ventana-de-contexto-frente-a-contexto-gestionado) | Determina cuánto material puede enviarse junto a la petición. |
| [Archivos de instrucciones de proyecto](Codex-y-agente-local#41-archivos-de-instrucciones-de-proyecto) | Explica cómo los arneses incorporan reglas y contexto del repositorio. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Ollama: API de chat](https://docs.ollama.com/api/chat) | Define la entrada conversacional como mensajes con roles y contenido. |
| [Codex CLI: modo no interactivo](https://learn.chatgpt.com/docs/non-interactive-mode) | Documenta `codex exec`, el prompt completo por `stdin`, el modo efímero y el sandbox de solo lectura. |
| [GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna) | Confirma el identificador de modelo y que `reasoning.effort` admite `none`. |
| [Codex IDE extension](https://developers.openai.com/codex/ide) | Describe cómo adjuntar un archivo abierto, selección o chat al contexto de la petición. |
| [Hugging Face: chat templates](https://huggingface.co/docs/transformers/chat_templating) | Explica cómo roles y contenido se convierten al formato que espera cada modelo conversacional. |

### 2.2. Tokens y tokenización

El modelo no recibe palabras como unidades universales. Un tokenizer convierte una secuencia de texto en identificadores de tokens según el vocabulario y las reglas de un modelo. Un token puede representar una palabra frecuente, parte de una palabra, espacios, signos u otros símbolos. Por eso el número de tokens depende del tokenizer, el texto, el idioma y el formato.

Los tokens importan porque la entrada y la generación consumen espacio de la ventana y afectan a métricas y coste cuando se usa un servicio medido por tokens. No todos los productos exponen un conteo completo o el mismo tokenizer; cualquier comparación debe indicar si el dato es medido, estimado o no disponible.

#### Visualización con el tokenizer del modelo local

El ejercicio usa **Qwen3.5 9B** y su `tokenizer.json` oficial. El programa `2_visualizar_tokens.py` codifica el texto literal sin añadir tokens especiales, muestra cada pieza junto a su ID y verifica el archivo descargado mediante SHA-256. Se prueban frases en español, acentos, signos, código Python y JSON. Las piezas no pretenden ser palabras ni unidades de significado: por ejemplo, «ingeniería» queda partida entre ` ingen` e `iería` en este tokenizer.

![La misma entrada se mide con el tokenizer aislado de Qwen, en una petición de chat a Ollama y con el contador de entrada directo de GPT-6 Luna, sin ejecutar Codex.](figuras/uso-de-ia-y-agentes/2_Prompts_Tokens_Y_Ventana_De_Contexto/2_Tokenizacion_Qwen.svg)

#### Comparación de conteos de entrada

La tabla reúne cinco cadenas enviadas literalmente al tokenizer oficial de Qwen y, para las dos APIs, a peticiones que contienen únicamente esa entrada. Las APIs también cuentan marcadores de formato de sus mensajes; el tokenizer aislado de Qwen no los añade. Por eso se comparan dos conteos de petición directa entre sí y se conserva el conteo literal como referencia.

| Ejemplo | Texto literal con tokenizer Qwen | Ollama `prompt_eval_count` | GPT-6 Luna API `input_tokens` | Ollama: tiempo de pared |
|---|---:|---:|---:|---:|
| `Hola, mundo.` | 4 | 16 | 10 | 1,248 s |
| `La ingeniería requiere medidas fiables.` | 8 | 20 | 12 | 1,690 s |
| `¿Me llamo José? ¡Sí!` | 9 | 21 | 15 | 2,102 s |
| Código Python breve | 14 | 26 | 20 | 2,003 s |
| Objeto JSON breve | 14 | 26 | 19 | 1,873 s |

- **Qwen aislado:** el programa pasa exactamente la cadena a `encode(..., add_special_tokens=False)`. Por ejemplo, `Hola, mundo.` da cuatro IDs; la figura muestra las piezas del ejemplo con acentos.
- **Ollama:** se envía un único mensaje `user` a `/api/chat`, sin historial ni mensaje `system`. La API devuelve `prompt_eval_count` para la petición que procesa, incluidos el formato de chat y los marcadores de la serialización que corresponda. Para `Hola, mundo.` devuelve 16. No se debe restar 4 y tratar el resultado como un recuento universal de la plantilla: es la métrica completa del runtime para esa petición.
- **GPT-6 Luna directo:** se envía solo la cadena al endpoint `POST /v1/responses/input_tokens`, sin Codex, instrucciones, herramientas ni historial. Para `Hola, mundo.` devuelve 10. El contador de OpenAI incluye tokens de formato de la petición, así que se compara con el conteo de la petición Ollama con la misma cadena, no con los cuatro tokens del texto aislado.

El endpoint de conteo de OpenAI no genera una respuesta; su documentación indica que es gratuito y no consume cuota normal de inferencia. Las cinco consultas registradas se hicieron el 13 de diciembre de 2026. Si Codex se ejecuta por separado, su métrica sigue incluyendo el contexto del arnés: en la prueba anterior los turnos rondaron los 13 000 tokens, por lo que ese dato queda como referencia y se excluye de la comparación principal.

Ollama se calentó antes de medir. La llamada de calentamiento queda fuera de las cinco filas; se mantuvieron `temperature=0`, `seed=42`, `num_ctx=4096` y `num_predict=1`. Los tiempos son de pared, de una sola pasada en este equipo con Qwen3.5 9B `Q4_K_M` sobre CPU; sirven para ilustrar esta ejecución y **no** para concluir que un texto o número de tokens produce siempre esa latencia. La API de GPT-6 Luna solo contó entradas: no se generaron respuestas ni se comparó calidad.

El JSON `2_resultados_tokenizacion.json` conserva cadenas, piezas, IDs, métricas y versiones para repetir o inspeccionar el resultado. Durante la comprobación, los IDs del tokenizer oficial coincidieron con los del tokenizer interno del runner GGUF local para cuatro cadenas. El script educativo no depende de esa interfaz interna: usa el archivo oficial versionado por hash.

- [Guía de instalación y repetición](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/README.md).
- [Código Python del visualizador y medición](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/2_visualizar_tokens.py).
- [Resultados JSON de esta ejecución](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/2_resultados_tokenizacion.json).
- [SVG editable de los tres alcances](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Figuras/2_Prompts_Tokens_Y_Ventana_De_Contexto/2_Tokenizacion_Qwen.svg).

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Suponer que un token equivale siempre a una palabra. | Inspeccionar el tokenizer y comparar ejemplos de varios idiomas y formatos. |
| Comparar conteos obtenidos con tokenizers distintos como si fueran idénticos. | Anotar el tokenizer y el método de cada conteo. |
| Estimar tokens multiplicando palabras por un factor fijo. | Usar estimaciones solo como aproximación y medir la entrada real. |
| Tratar `prompt_eval_count` y `input_tokens` de productos distintos como conteos del texto literal. | Describir el alcance de cada métrica: texto aislado, petición serializada o turno completo con su arnés. |

#### 💡 Resumen

Tokens son unidades de representación dependientes del tokenizer. El conteo sirve para razonar sobre entradas y límites, pero hay que indicar cómo se obtuvo.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Ventana de contexto](#23-ventana-de-contexto-frente-a-contexto-gestionado) | Usa tokens para expresar parte de su límite. |
| [Anatomía de un LLM](Fundamentos-y-entrenamiento-de-modelos-de-IA#3-anatomía-de-un-llm) | Amplía tokenización y procesamiento de secuencias. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Qwen3.5 9B: `tokenizer.json`](https://huggingface.co/Qwen/Qwen3.5-9B/blob/main/tokenizer.json) | Vocabulario y configuración del tokenizer usado para visualizar piezas e IDs. |
| [Hugging Face Tokenizers: API de `Tokenizer`](https://huggingface.co/docs/tokenizers/api/tokenizer) | Codificación de texto y opciones de tokens especiales. |
| [Ollama: API de chat](https://docs.ollama.com/api/chat) | Mensajes de la petición y métricas `prompt_eval_count`/`eval_count` en la respuesta. |
| [OpenAI Help: comprensión y conteo de tokens](https://help.openai.com/en/articles/4936856-understanding-and-counting-tokens) | El endpoint gratuito `POST /v1/responses/input_tokens` cuenta la entrada de la Responses API sin generar una respuesta; el conteo incluye la estructura del mensaje. |
| [Codex CLI: modo no interactivo](https://learn.chatgpt.com/docs/non-interactive-mode) | El evento JSONL `turn.completed` expone el uso total del turno; se conserva como dato auxiliar, no como conteo de la muestra. |

### 2.3. Ventana de contexto frente a contexto gestionado

La **ventana de contexto** limita cuántos tokens procesa el modelo en una llamada. Dentro de ese presupuesto caben la entrada, los mensajes previos que se vuelven a enviar, las instrucciones, la evidencia y el espacio previsto para generar la respuesta. La ventana pertenece al modelo y a su configuración de ejecución.

El **contexto gestionado** es información que prepara una aplicación o arnés para el modelo: puede mantener y volver a enviar historial, resumirlo, seleccionar texto de un archivo o recuperar fragmentos. Que un archivo exista en el disco no significa que el modelo lo haya leído. Algún componente debe leerlo y añadir el contenido o un resultado relevante a la entrada. La aplicación puede decidir qué conservar y qué descartar, pero cada llamada sigue sujeta a la ventana finita.

El apartado 1.4 ya mostró que cambiar el contexto solicitado a Ollama afecta a la conversación local. Aquí aislamos otra pregunta: **¿está la evidencia disponible en la entrada, y quién la introduce?**

#### Prueba con un documento sintético

El código genera un marcador aleatorio y lo inserta en una plantilla de informe ficticio de 4 780 caracteres. La pregunta es idéntica en las tres condiciones y cada llamada es independiente, sin historial.

1. **Qwen directo, pregunta sola:** el cliente envía un único mensaje `user`. El documento no se carga ni se añade. El criterio es que el modelo no devuelva el marcador y se abstenga.
2. **Qwen directo, pregunta más documento:** el mismo cliente añade el informe completo al mensaje. El criterio es recuperar exactamente el marcador.
3. **Codex CLI con el archivo en el workspace temporal:** el prompt contiene la pregunta y el nombre del archivo, no el documento. Se solicita una lectura de solo lectura y se registra el comando en los eventos JSONL. La herramienta observada ejecutó `rg -n -C 2 'Código de verificación' documento_sintetico.md`; su salida proporcionó la evidencia para responder.

![Tres rutas del mismo marcador: Qwen no lo ve si se envía solo la pregunta, Qwen lo recupera al incluir el documento en el mensaje y Codex lo recupera después de leer el archivo del workspace con una herramienta.](figuras/uso-de-ia-y-agentes/2_Prompts_Tokens_Y_Ventana_De_Contexto/3_Rutas_Al_Contexto.svg)

#### Resultados de la ejecución

| Condición | Qué recibió o leyó el sistema | Métrica de entrada observada | Resultado |
|---|---|---:|---|
| Qwen sin documento | Solo la pregunta, un mensaje `user`, sin historial ni `system`. | `prompt_eval_count=60`; 4,014 s | Respondió `NO DISPONIBLE`; no devolvió el marcador. |
| Qwen con documento | La misma pregunta seguida del informe completo en el mensaje `user`. | `prompt_eval_count=1167`; 55,101 s | Recuperó correctamente `27C9288F`. |
| Codex con archivo | La pregunta y el nombre de archivo; Codex ejecutó un `rg` de solo lectura y recibió la línea coincidente. | `input_tokens_turn_total=26259`; 6,071 s | Recuperó correctamente `27C9288F`; se observó el comando de lectura en JSONL. |

#### Cómo leer estos resultados

El marcador aleatorio funciona como un dato que el modelo no puede conocer si no se le proporciona. En la primera condición no estaba en la petición, así que Qwen hizo lo correcto al responder `NO DISPONIBLE`. En la segunda, el cliente añadió el informe y Qwen encontró el valor. En la tercera, Codex usó una herramienta para buscarlo en el archivo; los eventos permiten comprobar esa lectura.

Los **60 y 1167 tokens** son el tamaño de la petición que Ollama procesó en cada caso, según `prompt_eval_count`; incluyen el mensaje y el formato de la conversación, no solo el texto visible. El aumento indica que se envió más información. El contexto estaba configurado en **4096 tokens** y la petición mayor ocupó 1167: **no se llenó ni se agotó la ventana**.

Los **26 259 tokens de Codex** cuentan la entrada del turno completo, incluidas las instrucciones y el arnés de Codex. No son el tamaño del informe ni una medida directamente comparable con los conteos de Ollama.

Los **55,1 segundos** del segundo caso local tampoco indican saturación. De ese tiempo, aproximadamente **50,9 segundos** se emplearon en procesar la entrada larga y **4,1 segundos** en generar la respuesta. Sin el informe, Qwen tardó unos **4,0 segundos** en total. Son mediciones de una sola ejecución en CPU, útiles para entender esta prueba pero no para establecer un rendimiento general. Los **6,1 segundos de Codex** corresponden a un servicio remoto y no permiten decidir cuál sistema es más rápido.

En Qwen se solicitó `num_ctx=4096`, `temperature=0`, `seed=42`, `num_predict=64` y `think=false`; la versión local fue Ollama 0.40.21 con Qwen3.5 9B `Q4_K_M` sobre CPU. La petición con informe ocupó 1167 tokens según `prompt_eval_count`, así que en esta prueba no se alcanzó el límite solicitado. La prueba trata de disponibilidad y selección de evidencia, no vuelve a medir saturación de contexto.

Codex informó tokens de entrada de todo el turno, con su arnés e instrucciones; ese total no se compara directamente con `prompt_eval_count` de Ollama. Las latencias tampoco forman un benchmark: la ruta Qwen fue local y la ruta Codex usa el servicio gestionado, y se realizó una sola ejecución de cada condición. El marcador cambia en cada repetición; la ejecución guardada y el hash de su documento sintético están en el JSON.

El ejercicio usa Codex CLI en un workspace temporal para hacer observable la lectura de archivo; no afirma que el contenido estuviera adjunto manualmente en la extensión de VS Code. La documentación de la extensión permite añadir archivos abiertos y selecciones al prompt. En el apartado 3, cuando exista un arnés local con herramienta de lectura, repetiremos la misma tarea y podremos inspeccionar qué fragmento seleccionó.

- [Guía de ejecución, parámetros y límites](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/README.md).
- [Código Python de la comparación](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/3_comparar_contexto.py).
- [Plantilla del documento sintético](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/3_documento_sintetico.md).
- [Resultados JSON de esta ejecución](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/3_resultados_contexto.json).
- [SVG editable de las tres rutas](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Figuras/2_Prompts_Tokens_Y_Ventana_De_Contexto/3_Rutas_Al_Contexto.svg).

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Decir que el modelo directo carece de ventana de contexto. | Explicar que sí tiene una ventana finita, aunque el cliente mínimo no gestione historial o archivos. |
| Llamar memoria al historial que la aplicación vuelve a enviar. | Mostrar qué mensajes se envían en cada petición y dónde se conservan. |
| Suponer que un archivo abierto siempre se adjunta completo al prompt. | Comprobar qué archivo, selección o referencia se incorporó realmente. |
| Creer que aumentar el límite asegura usar todo el documento correctamente. | Medir recuperación de evidencia en varias posiciones y revisar la respuesta. |
| Suponer que un modelo puede leer cualquier archivo del ordenador. | Verificar que un cliente o herramienta haya leído el archivo y devuelto evidencia a la llamada. |

#### 💡 Resumen

El modelo tiene un límite propio; el arnés decide qué información entra en ese límite y cómo mantener continuidad entre llamadas. El acceso a un archivo requiere que la aplicación lo lea y lo envíe o exponga mediante una herramienta.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Memoria de inferencia y ventanas de contexto](#14-memoria-de-inferencia-cuantización-y-carga-desde-disco) | Aporta las mediciones previas de contextos 2048/8192 y conversación creciente. |
| [Acceso confinado a archivos](Codex-y-agente-local#33-acceso-confinado-a-archivos-y-cambios-revisables) | Muestra el paso de incluir datos a dar acceso controlado mediante una herramienta. |
| [Tokens](#22-tokens-y-tokenización) | Permiten medir longitud de entrada y generación según tokenizer. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Ollama: API de chat](https://docs.ollama.com/api/chat) | El historial conversacional se representa mediante una lista de mensajes en la petición. |
| [Codex CLI: modo no interactivo](https://learn.chatgpt.com/docs/non-interactive-mode) | `codex exec`, sandbox, entrada por `stdin` y eventos JSONL con el uso del turno. |
| [Codex IDE extension](https://developers.openai.com/codex/ide) | Los archivos abiertos y selecciones pueden añadirse al prompt desde la extensión del IDE. |
| [Hugging Face: Tokenizer](https://huggingface.co/docs/transformers/main_classes/tokenizer) | La tokenización y truncación operan con límites de longitud especificados. |

### 2.4. Compactación, caché de prompts y caché KV

Compactación y cachés aparecen al gestionar interacciones largas, pero resuelven problemas diferentes. La **compactación de contexto** resume o selecciona información previa para que una conversación quepa en el presupuesto disponible; una aplicación debe conservar los hechos y decisiones necesarios, porque lo omitido ya no estará disponible salvo que vuelva a recuperarlo. La **caché de prompts** reutiliza cómputo de un prefijo de entrada repetido cuando el servicio lo admite. La **caché KV** guarda tensores key/value calculados por capas de atención para reutilizar los tokens anteriores durante la generación autoregresiva.

| Mecanismo | Qué conserva o modifica | Para qué sirve | Qué no significa |
|---|---|---|---|
| Compactación de contexto | El arnés transforma el historial en un resumen/selección más corto. | Liberar presupuesto de tokens y conservar continuidad útil. | No amplía la ventana ni garantiza que el resumen retenga cada detalle. |
| Caché de prompts | Un runtime o servicio puede reutilizar estados intermedios ya calculados para un prefijo repetido; en algunos sistemas esos estados incluyen pares KV. | Reducir latencia y, según el servicio, coste de procesar entradas repetidas. | No es una memoria general de conversaciones ni acceso a archivos. |
| Caché KV | Estados key/value de tokens previos para las capas de atención. | Evitar recalcular estados previos en cada nuevo token. | No guarda los pesos completos del modelo ni el texto “recordado” como un resumen. |

La KV cache es una estructura de ejecución: con frecuencia aumenta al crecer la secuencia y el número de solicitudes simultáneas; la cantidad concreta depende de arquitectura, número de capas/cabezas KV, precisión y estrategia de caché. Puede llegar a ser una parte importante del consumo de RAM o VRAM y competir con los pesos. Por eso un contexto permitido por el modelo puede no caber con comodidad en una máquina concreta.

Las cachés de prefijo suelen requerir que una parte inicial de la entrada coincida, según las reglas del servicio; cambiar ese prefijo puede impedir la reutilización. No siempre son dos almacenes separados: una función de prompt caching puede conservar y reutilizar estados KV del prefijo, mientras que **KV cache** nombra la estructura de datos que evita recalcular estados de atención durante generación. Algunos productos y runtimes gestionan estos mecanismos de forma interna y no dejan inspeccionarlos. En la comparación con Codex describiremos solo los efectos observables o las métricas que el producto exponga, no supondremos que conocemos su implementación interna.

#### Comparar dos formas de ahorrar trabajo

Un resumen compacto cambia la información que se presenta al modelo; una caché intenta reutilizar cálculos para una entrada repetida. Reducir contexto o cuantizar la caché KV puede bajar memoria, pero puede afectar información retenida, velocidad u otras métricas según la implementación. La caché KV en disco también existe en sistemas especializados, pero es distinta del streaming de pesos de Kimi: una caché KV contiene estados de activación del contexto; el checkpoint contiene pesos aprendidos.

#### Más contexto y búsqueda delegada

Añadir información puede ayudar si aporta evidencia, pero no garantiza una respuesta más precisa. En tareas y modelos estudiados, la recuperación puede variar según la posición de la evidencia: algunos resultados empeoran cuando el pasaje relevante queda en medio de un contexto largo. Este fenómeno no implica que todos los modelos fallen siempre ni que cualquier contexto amplio sea perjudicial; depende de la tarea, el modelo y la organización de la entrada.

Un subagente puede buscar en una parte delimitada del material y devolver hallazgos con sus fuentes. Su contexto separado puede mantener cada búsqueda más enfocada; aquí «su memoria» significa el contexto de trabajo de esa tarea, no una memoria persistente que conserve automáticamente entre sesiones. El agente principal aún debe revisar y combinar los resultados. Eso es una estrategia de reparto de trabajo y contexto, no una caché ni una mejora de precisión garantizada. En [6.1, roles y mensajes](Codex-y-agente-local#61-roles-mensajes-estado-y-síntesis) se explicará el traspaso de contexto; la comparación de agente único y delegado se probará en [6.2](Codex-y-agente-local#62-construir-una-colaboración-local-y-medir-su-coste), incluyendo exactitud, evidencia y coste.

#### Prueba local: historial, posición, caché y resumen

El programa usa una conversación ficticia de doce turnos y un código aleatorio. Con la misma pregunta, primero amplía el historial de 4 a 8 y 12 turnos; después desplaza el dato al principio, al medio y al final de un historial del mismo tamaño. Repite exactamente una petición completa y, por último, pide a Qwen resumir el historial para hacer la pregunta usando solo el resumen. El calentamiento queda excluido de las mediciones.

![Comparación visual entre compactación, caché de prompt y caché KV; la franja inferior conecta la delegación con la prueba futura del apartado 6.2.](figuras/uso-de-ia-y-agentes/2_Prompts_Tokens_Y_Ventana_De_Contexto/4_Compactacion_Y_Caches.svg)

En esta ejecución, Ollama 0.40.21 sirvió Qwen3.5 9B `Q4_K_M` en CPU, con `num_ctx=4096`, temperatura 0 y semilla 42. La pregunta solicitaba el código `0FCA654A`. Las respuestas de las siete condiciones contenían el valor exacto:

| Condición | Tokens de prompt | Tokens leídos de caché | Prefill (s) | Tiempo total (s) | Código recuperado |
|---|---:|---:|---:|---:|---|
| Historial de 4 turnos, marcador inicial | 354 | 0 | 13.164 | 14.997 | Sí |
| Historial de 8 turnos, marcador inicial | 613 | 0 | 22.661 | 24.453 | Sí |
| Historial de 12 turnos, primera petición | 864 | 101 | 28.667 | 30.447 | Sí |
| Misma petición completa, repetida | 864 | 860 | 0.396 | 2.193 | Sí |
| 12 turnos, marcador en medio | 864 | 0 | 32.272 | 34.196 | Sí |
| 12 turnos, marcador al final | 864 | 352 | 23.021 | 25.314 | Sí |
| Pregunta tras compactar el historial | 184 | 0 | 7.045 | 9.108 | Sí |

#### Cómo interpretar la prueba

Al añadir turnos, la petición creció de 354 a 613 y 864 tokens; en las tres longitudes Qwen encontró el código. Moverlo al medio o al final de la conversación de 12 turnos tampoco provocó un fallo. Este historial es corto —muy por debajo de los 4096 tokens configurados—, así que **no reproduce una degradación de contexto largo ni demuestra que la posición nunca importe**. La investigación enlazada arriba encontró sensibilidad a la posición en tareas y modelos estudiados; aquí solo registramos lo que hizo esta combinación local.

La API sí informó `prompt_eval_cached_count`. La primera petición de 12 turnos ya reutilizó 101 tokens del prefijo; al repetir exactamente esa entrada, informó 860 de 864 tokens en caché. Su tiempo de prefill pasó de 28,667 a 0,396 segundos. En esta versión la medida acredita reutilización de tokens del prompt; no revela cuántos bytes ocupa toda la caché KV.

Qwen generó el resumen desde el historial completo en 61,210 segundos (897 tokens de entrada y 85 de salida), conservando el código. La pregunta posterior necesitó 184 tokens de prompt frente a 864 con el historial íntegro: **78,7 % menos tokens**, y respondió correctamente. Sin embargo, resumen más pregunta tardó 70,318 segundos, frente a 30,447 segundos de la primera petición completa. En esta ejecución única, compactar redujo el contexto posterior, pero no aceleró el primer uso; el coste del resumen solo podría amortizarse al reutilizarlo, algo que no medimos aquí.

El RSS máximo muestreado de los procesos Ollama visibles osciló entre 6868 y 7647 MiB; la memoria global disponible mínima estuvo entre 1078 y 1984 MiB y el swap usado máximo entre 2815 y 4079 MiB. Son muestras del sistema y del proceso en este orden de ejecución; **no aíslan la memoria de la KV cache** ni permiten atribuir el aumento a un único mecanismo. El JSON conserva cada muestra y las métricas de API.

La comparación multiagente no se hace en este subapartado: queda para [6.2, donde se medirá la colaboración local](Codex-y-agente-local#62-construir-una-colaboración-local-y-medir-su-coste), frente a una línea base de agente único. Allí se comprobará si dividir la búsqueda mejora evidencia y respuesta lo suficiente para compensar llamadas y coordinación.

- [Código ejecutable](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/4_medicion_compactacion_cache.py).
- [Conversación ficticia usada como entrada](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/4_conversacion_sintetica.json).
- [Resultados completos y resumen generado](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/4_resultados_compactacion_cache.json).
- [Guía de ejecución](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/README.md).
- [SVG editable de los mecanismos](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Figuras/2_Prompts_Tokens_Y_Ventana_De_Contexto/4_Compactacion_Y_Caches.svg).

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Llamar caché KV a un resumen conversacional. | Identificar si se guardan tensores de atención o texto seleccionado por el arnés. |
| Confundir caché de prompt con memoria a largo plazo. | Comprobar qué prefijo se reutiliza, durante cuánto y en qué servicio. |
| Suponer que compactar conserva todo. | Verificar decisiones, números y citas importantes contra el historial original. |
| Concluir que contexto grande es gratis porque el modelo lo admite. | Medir memoria, latencia y concurrencia con la configuración real. |
| Afirmar que más información siempre reduce la precisión. | Comparar longitudes, posiciones y tareas concretas; no generalizar desde una ejecución. |
| Suponer que delegar una búsqueda mejora siempre la respuesta. | Medirla frente a un agente único con la misma evidencia, verificación y coste. |

#### 💡 Resumen

La ventana es un límite; la compactación cambia qué historial se envía; la caché de prompts es una optimización para prefijos repetidos; la KV cache guarda estados internos de atención para generación incremental y puede ser la información que se reutiliza entre peticiones. No son nombres intercambiables, aunque algunos sistemas conectan ambos mecanismos.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Tokens](#22-tokens-y-tokenización) | Permiten expresar longitud de entradas y presupuestos. |
| [Memoria de inferencia y Kimi K3](#14-memoria-de-inferencia-cuantización-y-carga-desde-disco) | Separa memoria para pesos de memoria para KV cache. |
| [Contexto gestionado](#23-ventana-de-contexto-frente-a-contexto-gestionado) | Explica quién selecciona, recupera o resume información. |
| [Roles y mensajes entre agentes](Codex-y-agente-local#61-roles-mensajes-estado-y-síntesis) | Explica cómo limitar el contexto delegado y verificar lo que vuelve. |
| [Prueba de colaboración local](Codex-y-agente-local#62-construir-una-colaboración-local-y-medir-su-coste) | Comparará la búsqueda delegada con el agente único y medirá su coste. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Hugging Face Transformers: caching](https://huggingface.co/docs/transformers/en/cache_explanation) | Función de la KV cache durante generación autoregresiva y reutilización de pares previos. |
| [OpenAI API: prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching) | Reutilización de prefijos y condiciones de caché de prompts en la API de OpenAI. |
| [Hugging Face Transformers: cache strategies](https://huggingface.co/docs/transformers/en/kv_cache) | Opciones de gestión de memoria para cachés KV y dependencias de arquitectura. |
| [Ollama: Usage metrics](https://docs.ollama.com/api/usage) | Contadores de tokens de prompt, tokens reutilizados de caché y duraciones expuestas por la API. |
| [Lost in the Middle](https://arxiv.org/abs/2307.03172) | Resultados de recuperación en contexto largo y efecto de la posición de la evidencia en tareas evaluadas. |
| [OpenAI: Multi-agent](https://developers.openai.com/api/docs/guides/agents-api/multi-agent) | Contexto propio de los subagentes, tareas delimitadas y coordinación. |
| [OpenAI: guía práctica para construir agentes](https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf) | La delegación puede añadir complejidad y coste; recomienda empezar con un agente único cuando baste. |

### 2.5. Generación, parámetros y salidas estructuradas

En un modelo generativo, cada paso produce puntuaciones para los tokens posibles; la estrategia de generación transforma esas puntuaciones en el siguiente token. Repite el proceso con el contexto actualizado hasta llegar a un límite o token de parada. La explicación detallada de la red neuronal corresponde a [la anatomía del LLM](Fundamentos-y-entrenamiento-de-modelos-de-IA#3-anatomía-de-un-llm); aquí nos interesa qué controles suele exponer el cliente y cómo afectan a la salida.

**Greedy decoding** elige el token de puntuación mayor en cada paso. En estrategias de muestreo, parámetros como `temperature`, `top-k` o `top-p` modifican cuáles opciones permanecen y con qué probabilidad se seleccionan. `max_new_tokens` limita la longitud generada y las secuencias de parada pueden finalizar antes. El significado exacto, los valores predeterminados y la disponibilidad dependen del runtime, del endpoint y, a veces, del modelo. Reducir temperatura no vuelve verdadera una respuesta; puede hacer más repetible la selección sin corregir información incorrecta.

En la prueba local registraremos los parámetros realmente configurados. Codex solo sería comparable si expusiera esos mismos controles; en esta ejecución no lo añadimos porque Codex CLI no ofrece aquí `temperature`, `top-k` y `top-p` como opciones observables equivalentes. No atribuimos valores internos que la interfaz no muestre.

Para integrar una salida con un programa, podemos pedir JSON en el prompt. Eso solo guía el modelo: puede devolver texto mal formado o valores que contradicen la tarea. Algunos servidores admiten **salida estructurada** con JSON Schema, gramáticas u otras restricciones durante la decodificación. Esta opción reduce errores de formato, pero no demuestra que los datos sean ciertos ni que cumplan reglas de negocio. La aplicación debe validar sintaxis, tipos, rangos y significado antes de usar la salida.

| Control o comprobación | Qué afecta | Límite que conviene recordar |
|---|---|---|
| `temperature`, `top-k`, `top-p` | Selección entre posibles tokens en cada paso. | Los nombres y valores predeterminados varían entre runtimes; no son una medida de conocimiento. |
| Máximo de tokens y parada | Cuándo se detiene la generación. | Una respuesta cortada puede parecer completa aunque no lo sea. |
| Prompt que solicita JSON | La forma que el modelo intenta producir. | No impone por sí solo un formato válido. |
| JSON Schema/gramática restringida | Limita las secuencias válidas que puede generar una implementación compatible. | Una salida sintácticamente válida puede ser falsa o semánticamente inválida. |

#### 🧪 Ejemplo integrado: extracción estructurada

El ejercicio usa un pedido ficticio con una respuesta conocida. Envía la misma petición a Qwen mediante la API de Ollama en tres modos: JSON solicitado en el prompt, `format: "json"` y un esquema JSON enviado en `format`. Mantiene fija la tarea y los controles `top_p` y `top_k`; después cambia únicamente `temperature` de 0 a 0,8 en la condición con esquema.

El cliente comprueba tres cosas por separado: si puede parsear la salida, si cumple los campos y tipos esperados, y si los valores coinciden con la fuente y el cálculo del pedido. El JSON de resultados incluye además un control didáctico creado por el programa: el mismo tipo de objeto con un total falso. Pasa sintaxis y estructura, pero falla la comprobación semántica; no es una salida generada por el modelo. El validador del ejercicio comprueba este esquema concreto; no sustituye una biblioteca general de validación JSON Schema.

![Flujo de generación token a token y validación de una respuesta JSON](figuras/uso-de-ia-y-agentes/2_Prompts_Tokens_Y_Ventana_De_Contexto/5_Generacion_Y_Validacion.svg)

- [Código ejecutable](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/5_comparar_generacion_json.py).
- [Datos ficticios y respuesta esperada](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/5_datos_extraccion.json).
- [Resultados completos](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/5_resultados_generacion_json.json).
- [Guía de ejecución](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/README.md).
- [Figura SVG editable](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Figuras/2_Prompts_Tokens_Y_Ventana_De_Contexto/5_Generacion_Y_Validacion.svg).

La tabla de abajo resume esta ejecución pequeña; no es una tasa general de éxito ni un benchmark. Las condiciones reutilizan el mismo texto de entrada, por lo que las peticiones posteriores pueden beneficiarse de la caché de prompt. Por esa razón las latencias se conservan para inspección, pero no se interpretan como una comparación limpia de velocidad entre formatos.

La tarea sintética contenía el pedido `PED-2042`: tres lámparas a 18,50 EUR cada una y 5,00 EUR de transporte, con un total indicado de 60,50 EUR. Las ocho salidas acertaron los siete campos. En las dos muestras con `temperature=0.8`, una cambió el espaciado y produjo 89 tokens frente a 82; los valores extraídos siguieron siendo iguales. Esta muestra pequeña no demuestra que subir la temperatura mejore o empeore la calidad.

| Modo | Temperature | JSON válido | Estructura correcta | Valores y cálculo correctos | Tokens generados | Generación media |
|---|---:|---:|---:|---:|---:|---:|
| JSON pedido en el prompt | 0 | 2/2 | 2/2 | 2/2 | 82 | 27,36 s |
| `format: "json"` | 0 | 2/2 | 2/2 | 2/2 | 82 | 28,15 s |
| Esquema JSON en `format` | 0 | 2/2 | 2/2 | 2/2 | 82 | 25,10 s |
| Esquema JSON en `format` | 0,8 | 2/2 | 2/2 | 2/2 | 82 y 89 | 26,77 s |

**Configuración:** Qwen3.5 9B `Q4_K_M`, Ollama 0.40.21, CPU; `top_p=0.9`, `top_k=40`, contexto 4096, salida máxima 160 y `think=false`. Se calentó el modelo antes de medir. La ejecución publicada usa dos repeticiones por condición (el programa ejecuta tres por defecto). La API informó 207 tokens en cada prompt: la primera petición tuvo 0 tokens de prompt en caché y las siete siguientes reutilizaron 203. Por ello, el primer prefill fue 10,43 s y los posteriores estuvieron entre 0,42 y 0,80 s; las latencias de pared mezclan condiciones fría y cacheada. Son dos repeticiones por condición y una sola tarea, por lo que los tiempos son descriptivos, no una comparación de rendimiento.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Pensar que temperatura es un control de “inteligencia”. | Tratarla como un parámetro de selección y medir su efecto en la tarea. |
| Suponer que los parámetros tienen el mismo valor por defecto en todos los runtimes. | Registrar endpoint, versión y configuración efectiva. |
| Confundir petición de JSON con salida garantizada. | Parsear y validar la respuesta; usar restricciones solo si el runtime las soporta. |
| Dar por correcta una salida porque cumple un esquema. | Comprobar también evidencia, valores permitidos y reglas semánticas. |

#### 💡 Resumen

Los parámetros influyen en cómo se eligen tokens y cuándo termina la generación. El formato puede pedirse en lenguaje natural o restringirse técnicamente si el runtime lo permite. Validez de formato y corrección de contenido son comprobaciones distintas.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Instrucciones y prompts](#21-instrucciones-prompts-y-salidas-comprobables) | El prompt define objetivo y forma esperada, pero no sustituye validación. |
| [Tokens](#22-tokens-y-tokenización) | La generación avanza y suele medirse en tokens del tokenizer del modelo. |
| [Bucle del agente](Codex-y-agente-local#32-bucle-del-agente-y-llamadas-a-herramientas) | El arnés puede interpretar una llamada estructurada, validarla y ejecutar una herramienta. |
| [Evaluación reproducible](Evaluacion-y-automatizacion#71-comparación-reproducible-de-capacidades) | Una tarea con resultado esperado permite comprobar estructura y contenido sin puntuar solo por impresión. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Ollama: parámetros del Modelfile](https://docs.ollama.com/modelfile#valid-parameters-and-values) | Parámetros `temperature`, `top-k`, `top-p`, longitud máxima y parada; los valores dependen del runtime. |
| [Ollama: structured outputs](https://docs.ollama.com/capabilities/structured-outputs) | Campo `format` para JSON o esquema y validación de la respuesta en la aplicación. |
| [Hugging Face: parámetros de generación](https://huggingface.co/docs/transformers/main_classes/text_generation) | Descripción general de estrategias de selección y parámetros; su implementación concreta varía entre runtimes. |

En el runtime local `0.40.21`, la petición con JSON Schema fue aceptada y ejecutada. La disponibilidad y los valores predeterminados deben verificarse para la versión y el endpoint que se usen.

### 2.6. Modelos multimodales: texto, imagen, audio y vídeo

Un modelo **multimodal** puede procesar más de una modalidad, pero la interfaz suele preparar cada medio antes de la inferencia. Una imagen puede convertirse en parches o recortes; el audio puede transformarse en tokens de audio o texto; un vídeo puede representarse como una secuencia de fotogramas muestreados. El modelo puede compartir parte de su arquitectura entre modalidades o integrarse en un sistema que encadena componentes especializados. Por eso hay que revisar la tarjeta del modelo y su processor, no inferir capacidades por el nombre del producto.

| Entrada/salida | Qué suele hacer el sistema | Coste o límite a observar |
|---|---|---|
| Imagen | Decodifica y escala la imagen; el processor crea la representación que espera el modelo. | Resolución, cantidad de recortes/parches, memoria y tokens visuales. |
| Audio de entrada | Recibe audio para transcribirlo o interpretarlo; algunos modelos procesan audio directamente y otros usan una etapa de reconocimiento. | Duración, frecuencia de muestreo, ruido, idioma y latencia. |
| Audio de salida | Genera voz o audio, a veces junto a texto y fragmentos alineados. | Tiempo de generación, calidad, voz disponible y soporte del runtime. |
| Vídeo | Selecciona fotogramas o procesa una secuencia visual junto con marcas temporales. | Duración, frecuencia de muestreo, resolución y coste acumulado de fotogramas. |

En este tema probamos **entrada de imagen** con Qwen3.5 9B en Ollama y con GPT-6 Luna desde Codex CLI. La prueba no implica que estos dos clientes reciban el archivo de la misma manera ni permite atribuir al modelo todo lo que hace el sistema. La ruta de audio y vídeo depende de compatibilidad comprobada; aquí no se presentan resultados de esas modalidades.

Los archivos multimedia también pueden contener datos sensibles o instrucciones hostiles. Antes de enviarlos a un servicio remoto se identifica dónde se procesan y qué información sale del equipo. En un flujo local, imágenes de alta resolución y vídeos largos pueden desbordar memoria o presupuesto: seleccionar recortes o fotogramas también es una decisión del arnés/processor.

#### 🧪 Prueba práctica: la misma imagen en Qwen y Codex

La imagen siguiente es un bodegón sintético creado para esta prueba. Su contenido esperado es deliberadamente sencillo: una taza amarilla a la izquierda, un cactus verde en una maceta de terracota en el centro y un libro azul a la derecha. Se usa el mismo archivo y el mismo texto de pregunta en las dos ejecuciones.

![Imagen sintética de prueba: taza amarilla a la izquierda, cactus en el centro y libro azul a la derecha](figuras/uso-de-ia-y-agentes/2_Prompts_Tokens_Y_Ventana_De_Contexto/6_Imagen_Prueba_Vision.png)

**Pregunta enviada literalmente a ambos sistemas:** «Observa la imagen adjunta. Enumera los tres objetos de izquierda a derecha e indica el color principal de cada uno. Indica también cuál aparece en el centro. Limítate a lo que se ve en la imagen y responde en una frase concisa.»

#### Cómo se enviaron la imagen y la pregunta

En ambos casos se envió el mismo prompt mostrado arriba y el mismo archivo PNG. El programa guarda los hashes SHA-256: `1df02aaf146bd36a960fb07fa7e1a7e9839f2a45b22686bb414e15b998dcffa3` para el texto y `3242c3213fa7c8c5bf652c17541e465a08968084b7c1ab766638755a95598167` para la imagen. También comprobó que la copia temporal adjunta a Codex tenía el hash de la imagen original.

**Qwen3.5 9B con Ollama:** el cliente codifica el archivo en Base64 y lo incluye junto al texto en el mensaje `user` de `POST /api/chat`. La REST API de Ollama espera la imagen codificada en Base64 en `images` ([documentación de visión](https://docs.ollama.com/capabilities/vision)). El fragmento esencial usado por el programa es:

```python
image_b64 = base64.b64encode(image_bytes).decode("ascii")
payload = {
    "model": model,
    "messages": [{
        "role": "user",
        "content": prompt,
        "images": [image_b64],
    }],
    "stream": False,
    "think": False,
    "options": {
        "temperature": 0,
        "seed": 42,
        "num_ctx": 4096,
        "num_predict": 160,
    },
}
response = post_json(f"{base_url.rstrip('/')}/api/chat", payload, timeout)
```

**GPT-6 Luna mediante Codex CLI:** el programa copia los mismos bytes a un directorio temporal y llama a `codex exec`. `--image` adjunta ese archivo al prompt inicial; el texto exacto del prompt se entrega por la entrada estándar (`stdin`, indicada con `-`). Codex CLI permite aportar contexto visual inicial con `--image` ([documentación de Codex CLI](https://developers.openai.com/codex/cli)). La invocación usada equivale a:

```bash
codex exec \
  --image <imagen_temporal.png> \
  --model gpt-6-luna \
  --sandbox read-only \
  --ephemeral \
  --skip-git-repo-check \
  --ignore-user-config \
  -c model_reasoning_effort=none \
  --json -
```

El programa ejecuta ese comando desde la carpeta temporal y pasa `input=prompt` a `subprocess.run`; por eso el prompt entra por `stdin`. La carpeta solo contiene la imagen, y la ejecución usa sandbox de solo lectura y sesión efímera. Los [fragmentos exactos del cliente Ollama](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/6_comparar_vision.py#L96-L136) y de [la llamada a Codex](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/6_comparar_vision.py#L165-L212) están en el repositorio.

![Diagrama: el mismo archivo de imagen y pregunta se envían a Ollama/Qwen mediante la API y a Codex CLI mediante --image; las respuestas se puntúan con la misma rúbrica](figuras/uso-de-ia-y-agentes/2_Prompts_Tokens_Y_Ventana_De_Contexto/6_Rutas_Entrada_Imagen.svg)

El ejercicio en [el repositorio de recursos](https://github.com/IvanCS-Chenfu/Agentes-de-IA/tree/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto) incluye el programa reproducible, la pregunta, una rúbrica manual y el [JSON con los resultados y metadatos completos](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/6_resultados_vision.json). El programa comprueba las capacidades declaradas por Ollama, calienta Qwen antes de medir y guarda por separado su respuesta y la de Codex. También conserva hashes para comprobar que la pregunta y la imagen se mantuvieron iguales.

La rúbrica concede un punto por cada criterio: orden espacial, asociación correcta de colores y objeto central. Se aplicó a las respuestas literales guardadas; no se usó un segundo modelo como juez. Ambas obtuvieron 3/3. La imagen muestra un libro —no permite afirmar que sea un cuaderno— y ambos sistemas lo llamaron libro. Una respuesta correcta aquí solo caracteriza esta imagen y pregunta; no mide una capacidad general de visión.

| Sistema | Respuesta literal | Puntuación | Medidas registradas en esta ejecución |
|---|---|---:|---|
| Qwen3.5 9B con Ollama | «De izquierda a derecha: taza amarilla, cactus verde en maceta terracota (centro), libro azul; el objeto central es el cactus.» | 3/3 | 141,306 s de pared; carga 0,150 s; prefill/procesamiento de entrada 129,313 s; generación 11,416 s; 1603 tokens de entrada y 34 generados, según Ollama. |
| GPT-6 Luna mediante Codex CLI | «De izquierda a derecha: una taza amarilla, un cactus verde y un libro azul; en el centro aparece el cactus.» | 3/3 | 5,882 s de pared para el proceso `codex exec`; 14 927 tokens de entrada en el turno (9472 en caché), 29 de salida y 0 de razonamiento, según el evento de uso de Codex. |

#### Cómo interpretar la diferencia de tiempo y tokens

**No hemos demostrado que Codex tarde menos por su arnés.** El arnés incluye instrucciones y preparación de la petición, es decir, trabajo adicional que puede aumentar el contexto y el tiempo. En este experimento, el tiempo de Codex tampoco está desglosado para separar el coste del arnés, la comunicación con el servicio, el preprocesamiento visual y la inferencia remota. No conocemos aquí el hardware ni la ruta interna del servicio remoto.

Sí conocemos una diferencia grande del entorno: Qwen se ejecutó localmente en CPU. Ollama registró tres bloques de procesamiento visual y casi todo el tiempo medido de Qwen ocurrió antes de generar la respuesta (129,313 s frente a 11,416 s). Codex se ejecutó como cliente de un servicio remoto; su cronómetro abarca desde el inicio del proceso CLI hasta que este termina, y no separa las fases internas. Los 5,882 s observados no prueban una ventaja general de Codex ni identifican por sí solos su causa.

Los conteos tampoco son equivalentes. Ollama informa `prompt_eval_count` para la petición que procesa ese runtime; Codex informa el uso del turno completo, incluido su arnés, instrucciones y tokens de entrada en caché. Por ello, 1603 y 14 927 no representan el mismo alcance. Del mismo modo, el cronómetro de pared de cada cliente envuelve etapas distintas. Para medir qué modelo es más rápido habría que controlar hardware, servicios, versiones, calentamiento, carga, preparación de imagen y límites de medición; esta prueba es didáctica y de una sola pasada, no un benchmark.

Esta prueba cubre visión con una imagen fija. **No se ha medido entrada/salida de audio ni comprensión de vídeo**: no se deben inferir esas capacidades a partir de este resultado. Para estudiar vídeo se necesitaría fijar y documentar cómo se extraen fotogramas y marcas temporales; para audio, el formato, la duración y si se procesa directamente o mediante transcripción.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Suponer que todos los modelos de chat entienden imágenes o audio. | Consultar las modalidades y formatos que soportan el checkpoint y runtime exactos. |
| Llamar multimodal al sistema completo cuando usa modelos distintos en cadena. | Dibujar cada componente y qué transformación realiza. |
| Enviar el vídeo completo creyendo que el modelo observa cada instante. | Revisar el muestreo de fotogramas, marcas temporales y límites del modelo. |
| Comparar una entrada de texto con otra que también contiene imagen sin registrarlo. | Mantener modalidades y medios iguales en las condiciones comparadas. |
| Ignorar privacidad al adjuntar imágenes o audio a una API remota. | Comprobar el destino del procesamiento y eliminar datos sensibles del ejemplo. |

#### 💡 Resumen

Las modalidades requieren formatos y preprocesamiento específicos. Revisar qué componentes procesan el medio, cuánto contexto y memoria consume y dónde se ejecuta permite distinguir la capacidad del modelo de la que aporta el sistema alrededor.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Elegir modelo y runtime](#13-elegir-instalar-y-comprobar-la-base-local) | La selección debe verificar modalidades admitidas y requisitos reales. |
| [Tokens y tokenización](#22-tokens-y-tokenización) | El contenido visual y de audio también tiene una representación que afecta al presupuesto. |
| [Memoria de inferencia](#14-memoria-de-inferencia-cuantización-y-carga-desde-disco) | Processor, activaciones y caché usan recursos además de los pesos. |
| [Privacidad y contenido hostil](Evaluacion-y-automatizacion#72-privacidad-contenido-hostil-y-límites-de-acción) | Los medios también pueden contener información privada o instrucciones no confiables. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Ollama: visión](https://docs.ollama.com/capabilities/vision) | Modelos que aceptan imágenes junto al texto y codificación Base64 exigida por la API REST. |
| [OpenAI: Codex CLI](https://developers.openai.com/codex/cli) | Ejecución repetible con `codex exec` y adjuntar contexto visual inicial con `--image`. |
| [Hugging Face: plantillas multimodales](https://huggingface.co/docs/transformers/main/chat_templating_multimodal) | Contenido tipado para imagen/vídeo y preprocesamiento mediante `Processor`. |
| [Hugging Face: patrones de contenido de chat](https://huggingface.co/docs/transformers/chat_content_patterns) | Formatos de mensajes que combinan texto, imagen, vídeo y audio. |
| [Hugging Face: tarea image-text-to-text](https://huggingface.co/docs/transformers/main/tasks/image_text_to_text) | Flujo de processor/modelo para recibir imagen y texto y generar una respuesta. |

### 2.7. Modelos de razonamiento y cómputo en inferencia

Un modelo ya contiene capacidades aprendidas en sus pesos. Además, un sistema puede asignar más cómputo durante una petición difícil: generar más tokens, explorar soluciones candidatas, buscar, llamar a una herramienta de verificación o aplicar una regla determinista. A este uso de recursos durante la inferencia se le suele llamar *test-time compute* o escalado de cómputo en inferencia. No es entrenamiento en línea ni implica que los pesos cambien después de resolver el problema.

Algunos modelos y servicios ofrecen un control de **esfuerzo de razonamiento** o presupuesto de salida. El nombre, los niveles y su disponibilidad cambian por producto y versión; siempre se verifica la documentación vigente. En modelos locales se puede controlar longitud, muestreo o llamadas de un arnés, aunque esos controles no son equivalentes a un modo de razonamiento propietario. Los tokens internos que un sistema usa para razonar pueden no estar disponibles para inspección, y no deben confundirse con una explicación fiel de cómo llegó a la respuesta.

#### Patrones para dedicar más cómputo

- **Una generación más larga:** dar más espacio a descomposición, análisis o respuesta. Aumenta latencia y puede añadir texto inútil; más tokens no garantizan mejor respuesta.
- **Múltiples candidatas (*best-of-N*):** generar varias soluciones y usar un verificador para elegir. El gasto puede crecer aproximadamente con el número de intentos; hace falta un criterio externo o evaluador que discrimine calidad.
- **Self-consistency:** muestrear soluciones distintas y comparar respuestas finales o pasos verificables. El acuerdo entre muestras es una señal, no prueba de verdad, especialmente si comparten el mismo sesgo.
- **Búsqueda o planificación:** recorrer alternativas con una puntuación o presupuesto, o descomponer preguntas en consultas; se usa en conjunto con modelos, herramientas y un arnés.
- **Verificación ejecutable:** comprobar código, cálculos, esquemas o restricciones con pruebas deterministas cuando existan. Un verificador también puede tener errores y debe probarse.

Estas estrategias se comparan con una tarea cuya respuesta pueda comprobarse, manteniendo el presupuesto de tiempo y llamadas. Evaluar solo una respuesta que “parece razonada” no permite saber si los pasos son correctos. En Codex se observarán los controles y resultados visibles; no se afirmará qué proceso interno utilizó.

#### 🧪 Prueba práctica: una respuesta frente a tres muestras

La prueba usa ocho problemas aritméticos sintéticos con respuestas exactas. Para cada problema se envía el mismo prompt de usuario a Qwen3.5 9B mediante Ollama y a GPT-6 Luna mediante Codex CLI. Ese prompt contiene la pregunta y la instrucción de devolver un entero; la clave se conserva aparte y solo se consulta después, al puntuar. Codex añade su propio arnés e instrucciones, que quedan como parte de su sistema.

Ejemplo de prompt y problema:

```text
Resuelve el siguiente problema usando solo la información indicada. Devuelve únicamente el resultado final como un número entero, sin unidades, explicación ni formato Markdown.

Problema: Una imprenta envía 37 cajas con 24 folletos cada una y recibe una devolución de 18 cajas con 13 folletos cada una. ¿Cuántos folletos conserva tras la devolución?

Respuesta:
```

El mismo candidato inicial sirve para las dos condiciones. **N=1** puntúa la primera salida. **N=3** genera otras dos salidas y selecciona un entero solo si al menos dos de las tres coinciden; si no hay mayoría estricta, no selecciona respuesta. La clave correcta no participa en la votación.

![Diagrama del experimento: mismo problema, tres muestras, la primera como condición N=1 y las tres como votación de N=3; ambas se puntúan después con una clave independiente](figuras/uso-de-ia-y-agentes/2_Prompts_Tokens_Y_Ventana_De_Contexto/7_Escalado_Compute_Inferencia.svg)

La regla de mayoría está implementada de forma determinista:

```python
from collections import Counter

votes = [item["parsed_answer"] for item in candidates if item.get("parsed_answer") is not None]
counts = Counter(votes)
if not counts:
    return None
answer, count = counts.most_common(1)[0]
if count <= len(candidates) / 2:
    return None  # no hubo mayoría estricta
return answer
```

#### Configuración y recursos

| Sistema | Configuración de las muestras | Límite de comparación |
|---|---|---|
| Qwen3.5 9B con Ollama | Temperatura 0,7; `top_p=0.9`; `top_k=40`; contexto 4096; máximo 24 tokens; semillas 42, 43 y 44 por problema. La respuesta con semilla 42 es N=1 y también forma parte de N=3. | Se registran duración de carga, prefill, generación, tokens y tokens de prompt leídos de caché. El modelo se calienta antes y esa petición se excluye. |
| GPT-6 Luna mediante Codex CLI | Tres ejecuciones independientes con el mismo prompt, modelo fijado y esfuerzo visible `none`; sandbox de solo lectura y sesión efímera. | En este flujo no se fijan temperatura ni semilla equivalentes a Ollama. Las tres llamadas sirven para comparar N=1 y N=3 dentro de Codex, no para igualar el muestreo entre modelos. |

El script [7_comparar_compute.py](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/7_comparar_compute.py) guarda cada salida literal, su entero parseado, las tres candidatas, el voto, aciertos, llamadas, tokens y tiempos. El conjunto [7_problemas_raciocinio.json](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/7_problemas_raciocinio.json) conserva las ocho preguntas y la clave usada solo para puntuar. Los resultados completos están en [7_resultados_compute.json](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/7_resultados_compute.json), y la guía de ejecución está en el [README de los ejercicios](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/README.md).

> [!NOTE]
> Las llamadas repetidas a Ollama pueden reutilizar un prefijo de prompt; por eso el JSON registra `prompt_eval_cached_count`. La caché permanece activa y forma parte del comportamiento observado. Codex puede informar tokens de entrada en caché, pero su uso corresponde al turno completo e incluye el arnés; no se equipara con el conteo de Ollama.

#### Resultados de esta ejecución

| Sistema | Exactitud N=1 → N=3 | Candidatas correctas en N=3 | Tareas con mayoría N=3 |
|---|---:|---:|---:|
| Qwen3.5 9B con Ollama | 0/8 → 0/8 | 0/24 | 0/8 |
| GPT-6 Luna mediante Codex CLI | 8/8 → 7/8 | 22/24 | 8/8 |

| Sistema | Llamadas N=1 → N=3 | Tiempo total N=1 → N=3 (s) | Tokens de entrada N=1 → N=3 | Tokens de salida N=1 → N=3 |
|---|---:|---:|---:|---:|
| Qwen3.5 9B con Ollama | 8 → 24 | 38,03 → 54,85 | 756 → 2268 (1448 en caché en N=3) | 34 → 98 |
| GPT-6 Luna mediante Codex CLI | 8 → 24 | 32,73 → 100,87 | 104 441 → 313 327 (56 832/211 712 en caché) | 41 → 123 |

En esta ejecución Qwen no acertó ninguno de los ocho problemas y sus tres respuestas nunca coincidieron por mayoría; el muestreo adicional aumentó llamadas, tokens y tiempo sin encontrar una candidata correcta. Codex acertó los ocho con la primera salida. Con tres, 22 de 24 candidatas fueron correctas, pero en P01 dos respuestas erróneas (657) vencieron por mayoría a la primera respuesta correcta (654), y la exactitud seleccionada bajó a 7/8. El caso muestra por qué más muestras pueden aumentar la probabilidad de contener una respuesta correcta sin garantizar que el selector la elija.

El tiempo agregado creció dentro de ambos sistemas al pasar de ocho a 24 llamadas. No se comparan las cifras absolutas de Qwen y Codex: son entornos, arneses y métricas distintos, y los tokens de Codex incluyen el turno completo. Qwen se ejecutó localmente en CPU (AMD Ryzen 7 5700U); Codex se ejecutó mediante su servicio y arnés. En Ollama, 1448 tokens de prompt se informaron como cacheados en N=3. Esta es una ejecución de ocho problemas sintéticos, no un benchmark ni una conclusión general sobre esos modelos.

#### Resultados detallados: operación y tres repeticiones

En cada línea, **R1** es la primera generación, **R2** y **R3** son las dos siguientes. N=1 usa R1; N=3 aplica la mayoría estricta a las tres. ✓ indica que el resultado coincide con la clave; ✗, que no coincide. «Sin mayoría» significa que las tres salidas numéricas fueron distintas y el selector se abstuvo.

Los programas guardaron las respuestas finales, no una traza verificable de los pasos internos. Por eso podemos mostrar los números de cada repetición y compararlos con el cálculo, pero no afirmar en qué operación concreta se equivocó Qwen cuando el número no coincide. La instrucción pedía solo el entero final.

1. **P01 — cajas de folletos.** Cálculo: `37 × 24 − 18 × 13 = 888 − 234 = 654`.
   - Qwen: R1 `790` ✗, R2 `798` ✗, R3 `850` ✗ → N=1 `790` ✗; N=3 **sin mayoría**.
   - Codex: R1 `654` ✓, R2 `657` ✗, R3 `657` ✗ → N=1 `654` ✓; N=3 seleccionó `657` ✗.

2. **P02 — piezas en cinco lotes.** Cálculo: `(864 ÷ 12 + 37) × 5 = (72 + 37) × 5 = 545`.
   - Qwen: R1 `6049` ✗, R2 `905` ✗, R3 `9025` ✗ → N=1 `6049` ✗; N=3 **sin mayoría**.
   - Codex: R1 `545` ✓, R2 `545` ✓, R3 `545` ✓ → N=1 y N=3 `545` ✓.

3. **P03 — saldo de créditos.** Cálculo: `148 + 6 × 27 − 95 = 148 + 162 − 95 = 215`.
   - Qwen: R1 `205` ✗, R2 `307` ✗, R3 `301` ✗ → N=1 `205` ✗; N=3 **sin mayoría**.
   - Codex: R1 `215` ✓, R2 `215` ✓, R3 `215` ✓ → N=1 y N=3 `215` ✓.

4. **P04 — unidades que quedan en el almacén.** Cálculo: `950 − 8 × (37 + 19) = 950 − 448 = 502`.
   - Qwen: R1 `748` ✗, R2 `642` ✗, R3 `643` ✗ → N=1 `748` ✗; N=3 **sin mayoría**.
   - Codex: R1 `502` ✓, R2 `502` ✓, R3 `502` ✓ → N=1 y N=3 `502` ✓.

5. **P05 — piezas después de una donación.** Cálculo: `5 × 24 + 3 × 17 − 41 = 120 + 51 − 41 = 130`.
   - Qwen: R1 `101` ✗, R2 `295` ✗, R3 `29` ✗ → N=1 `101` ✗; N=3 **sin mayoría**.
   - Codex: R1 `130` ✓, R2 `130` ✓, R3 `130` ✓ → N=1 y N=3 `130` ✓.

6. **P06 — entradas con descuento y tarifa.** Cálculo: `6 × (48 − 7) + 19 = 6 × 41 + 19 = 265`.
   - Qwen: R1 `250` ✗, R2 `253` ✗, R3 `255` ✗ → N=1 `250` ✗; N=3 **sin mayoría**.
   - Codex: R1 `265` ✓, R2 `265` ✓, R3 `265` ✓ → N=1 y N=3 `265` ✓.

7. **P07 — litros en el depósito.** Cálculo: `1200 − 4 × 85 + 3 × 62 = 1200 − 340 + 186 = 1046`.
   - Qwen: R1 `1034` ✗, R2 `978` ✗, R3 `974` ✗ → N=1 `1034` ✗; N=3 **sin mayoría**.
   - Codex: R1 `1046` ✓, R2 `1046` ✓, R3 `1046` ✓ → N=1 y N=3 `1046` ✓.

8. **P08 — asistentes al evento.** Cálculo: `14 × 23 − 57 + 4 × 18 = 322 − 57 + 72 = 337`.
   - Qwen: R1 `505` ✗, R2 `609` ✗, R3 `607` ✗ → N=1 `505` ✗; N=3 **sin mayoría**.
   - Codex: R1 `337` ✓, R2 `337` ✓, R3 `337` ✓ → N=1 y N=3 `337` ✓.

En esta muestra Qwen falló los ocho cálculos incluso en su primera respuesta. Son problemas aritméticos corrientes, de nivel básico, aunque varios requieren combinar operaciones y traducir el enunciado a una expresión. El resultado es una señal concreta de bajo rendimiento de esta ejecución en estas tareas; ocho problemas no bastan para calificar toda la capacidad del modelo. Codex resolvió las ocho primeras respuestas, pero su votación perjudicó P01. La diferencia observada es clara para este conjunto; no demuestra una clasificación general de los dos sistemas.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Confundir cómputo de inferencia con actualización de pesos. | Identificar si cambió el modelo/checkpoint o solo el presupuesto y las llamadas de una petición. |
| Suponer que una respuesta más larga es más correcta. | Usar una rúbrica externa y medir tasa de acierto por costo/latencia. |
| Tratar acuerdo entre muestras como consenso independiente. | Verificar fuentes o resultados con un método que no repita el mismo sesgo. |
| Registrar razonamiento privado como explicación probada. | Puntuar resultados verificables y guardar solo trazas necesarias y autorizadas. |
| Comparar distintos presupuestos como si fueran la misma condición. | Informar número de generaciones, tokens, herramientas, tiempo y límites. |

#### 💡 Resumen

Un sistema puede invertir más recursos en inferencia mediante generación, búsqueda, herramientas y verificadores. El presupuesto adicional solo conviene si mejora una métrica de tarea lo suficiente para compensar latencia y costo; no modifica por sí mismo los pesos del modelo.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Parámetros y salidas estructuradas](#25-generación-parámetros-y-salidas-estructuradas) | Establece cómo se genera y limita una candidata. |
| [Herramientas](Codex-y-agente-local#51-herramientas-y-apis-diseñadas-para-una-tarea) | Un agente puede consultar verificadores mediante herramientas. |
| [Evaluación y Test-Time Compute](Evaluacion-y-automatizacion#71-comparación-reproducible-de-capacidades) | Fija medidas, presupuestos y ciclos de prueba. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [OpenAI: modelos de razonamiento](https://developers.openai.com/api/docs/guides/reasoning) | Controles y límites de los modelos de razonamiento de la API; las opciones dependen del modelo. |
| [Wang et al., Self-Consistency Improves Chain of Thought Reasoning (2022)](https://arxiv.org/abs/2203.11171) | Propone muestrear rutas de razonamiento y seleccionar la respuesta final más consistente; las mejoras dependen de la tarea y del método. |
| [Snell et al., Scaling LLM Test-Time Compute (2024)](https://arxiv.org/abs/2408.03314) | Estudia presupuestos de inferencia y búsqueda/verificación en problemas con respuestas evaluables. |
| [Yao et al., Tree of Thoughts (2023)](https://arxiv.org/abs/2305.10601) | Presenta búsqueda sobre estados intermedios como patrón de resolución, con evaluador y exploración. |
| [Ollama: API de chat](https://docs.ollama.com/api/chat) | Formato de petición, opciones de generación y métricas de prompt, caché y salida recogidas en la ejecución local. |

### 💡 Ideas clave del apartado

- Un prompt es la información que se presenta al modelo; el resultado necesita criterios de verificación.
- Tokens y ventana dependen del modelo y configuración, no de que haya o no un agente.
- Historial, recuperación y selección de archivos son funciones de gestión que una aplicación puede añadir.
- Compactación, prompt caching y KV cache ahorran cosas distintas y no son intercambiables.
- Los parámetros influyen en la generación; un formato estructurado aún necesita validación semántica.
- Imagen, audio y vídeo requieren soporte y preprocesamiento explícitos, y cambian el uso de recursos.
- Más cómputo en inferencia puede explorar o verificar soluciones, pero cuesta tiempo y no cambia los pesos.

---

## ➡️ Continuar

- [Construir el agente local](Codex-y-agente-local) — añadir arnés, herramientas y acceso gradual al ordenador.
- [Inicio de esta wiki](Home)
