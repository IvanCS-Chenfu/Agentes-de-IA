# 🧪 Evaluación y Trabajo Final

> Esta hoja cierra el recorrido de [construcción del agente local](Codex-y-agente-local): mediremos qué aporta cada capa frente al modelo directo y Codex, revisaremos riesgos y diseñaremos un proyecto final que explique tanto las capacidades añadidas como sus límites.

⬅️ [Construir el agente local](Codex-y-agente-local) · 🏠 [Inicio de esta wiki](Home)

## 📑 Índice de esta hoja

- [7. Evaluación, límites y seguridad](#7-evaluación-límites-y-seguridad)

  - [7.1. Comparación reproducible de capacidades](#71-comparación-reproducible-de-capacidades)

  - [7.2. Privacidad, contenido hostil y límites de acción](#72-privacidad-contenido-hostil-y-límites-de-acción)

  - [7.3. Automatización, hooks y agentes en CI/CD](#73-automatización-hooks-y-agentes-en-cicd)

  - [7.4. Observabilidad, fiabilidad y operación en producción](#74-observabilidad-fiabilidad-y-operación-en-producción)

- [Trabajo Final — Construir y evaluar un agente local por etapas](#trabajo-final--construir-y-evaluar-un-agente-local-por-etapas)

## 7. Evaluación, límites y seguridad

¿Cómo determinamos si el arnés, el contexto, una skill, MCP o la delegación mejoran el trabajo? ¿Cómo limitamos el impacto si una solicitud del modelo es errónea o maliciosa? Las mismas tareas de referencia permiten comparar etapas y estudiar seguridad sin atribuir al modelo mejoras que provienen de nuevas herramientas.

### 🧠 Mapa del apartado

```mermaid
flowchart LR
    T["Tareas y rúbrica" ] --> B["Modelo local directo"]
    T --> L["Agente local por etapas"]
    T --> C["Codex en VS Code"]
    B --> E["Medidas y fallos"]
    L --> E
    C --> E
    E --> S["Controles y revisión"]
    E --> A["Automatización controlada"]
    E --> O["Observabilidad y operación"]
    click T "#71-comparación-reproducible-de-capacidades" "Fijar tareas"
    click B "#71-comparación-reproducible-de-capacidades" "Medir base local"
    click L "#71-comparación-reproducible-de-capacidades" "Medir capacidades añadidas"
    click C "#71-comparación-reproducible-de-capacidades" "Medir Codex"
    click E "#71-comparación-reproducible-de-capacidades" "Comparar evidencia"
    click S "#72-privacidad-contenido-hostil-y-límites-de-acción" "Proteger el flujo"
    click A "#73-automatización-hooks-y-agentes-en-cicd" "Automatizar con límites"
    click O "#74-observabilidad-fiabilidad-y-operación-en-producción" "Operar con métricas y trazas"
```

### 7.1. Comparación reproducible de capacidades

La pregunta no es solo «¿qué respuesta suena mejor?». Debemos averiguar qué cambió al pasar del modelo local directo al agente local y qué diferencias aparecen frente a Codex. Se reutilizan las mismas entradas y criterios; las configuraciones se documentan para que la comparación no esconda que un sistema tiene más contexto o herramientas disponibles.

#### Diseñar una comparación

Antes de ejecutar se fijan tareas cotidianas y de programación, datos ficticios, criterio de aceptación y errores críticos. La secuencia de condiciones puede ser:

1. Modelo local consultado mediante runtime y cliente mínimo, sin selección automática de archivos ni herramientas.
2. Etapas locales posteriores: arnés, contexto, herramientas y otras capacidades, añadidas una variable a la vez siempre que sea posible.
3. Codex en VS Code, con acceso, contexto, versión y herramientas disponibles en la sesión que se documenta.

En cada ejecución se registra el modelo y versión si están visibles, runtime, parámetros relevantes, prompt, archivos aportados, herramientas, permisos, resultado, duración, intervención y errores. Si una métrica no está disponible en Codex, se marca como no disponible; no se infiere su valor. Cuando el muestreo varíe, se repiten casos suficientes para observar esa variación.

#### Métricas que explican el resultado

| Dimensión | Qué registrar | Precaución |
|---|---|---|
| Calidad | Criterios satisfechos, errores críticos, exactitud verificable. | Definir la rúbrica antes de ver respuestas. |
| Efectos | Llamadas, archivos modificados, acciones rechazadas y resultado final. | Diferenciar acción solicitada de acción completada. |
| Tiempo | Latencia, duración total y revisión humana. | Separar espera del trabajo activo. |
| Recursos | RAM/CPU/GPU local y conteos de tokens cuando estén disponibles. | Registrar cómo se midió; las interfaces pueden exponer datos distintos. |
| Generación | Variación entre respuestas, cumplimiento de formato y validez semántica. | JSON válido no significa respuesta correcta. |
| Recuperación | Si los fragmentos relevantes aparecen entre los resultados y sostienen la respuesta. | Medir retrieval y generación por separado; no puntuar solo la respuesta final. |
| Servicio | TTFT, intervalos entre tokens, tiempo total y solicitudes concurrentes. | Mantener igual carga, hardware y longitudes; algunos productos no exponen estas métricas. |
| Supervisión | Aprobaciones, correcciones, reintentos y cambios humanos. | El resultado autónomo no es la única medida de utilidad. |
| Robustez | Variación entre ejecuciones, fallos y recuperación. | Un caso correcto no demuestra desempeño general. |

#### Harness engineering y TDD

Una comparación justa mantiene objetivo, datos y criterios, pero no finge que los sistemas son iguales. Por ejemplo, Codex puede tener contexto del editor; la condición directa local no. Eso es parte de lo que queremos observar. Para evaluar el aporte de una nueva capa, se repite primero el caso local antes/después y se describe el cambio concreto que hizo posible la mejora.

La **harness engineering** (ingeniería del arnés) consiste en diseñar el sistema que rodea al modelo: contexto, instrucciones, herramientas, permisos, estado, ejecución, observabilidad y criterios para decidir si el trabajo terminó. Una prueba guiada por **TDD** (*test-driven development*) formula primero pruebas de aceptación y usa sus resultados como feedback para implementar o corregir. Las pruebas guían el trabajo, pero no prueban que el requisito sea correcto: una prueba mal diseñada puede confirmar una solución equivocada.

#### Bucles de auto-mejora y Test-Time Compute

Un **bucle de auto-mejora** puede significar iterar entre proponer, ejecutar, evaluar y revisar una solución. En sistemas normales eso modifica artefactos o plan de trabajo; no actualiza automáticamente los pesos del modelo. El ciclo necesita una condición de parada, límites de llamadas/coste y una verificación independiente para no repetir indefinidamente una misma hipótesis.

**Test-Time Compute** o cómputo en tiempo de prueba describe gastar más recursos durante la inferencia —por ejemplo, generar más tokens, explorar varias soluciones, buscar o usar un verificador— para intentar mejorar una respuesta. No es lo mismo que entrenar o aumentar parámetros y tampoco garantiza una mejora: se deben medir calidad adicional, latencia y coste para una tarea definida.

#### Tests con autocuración

Los **tests con autocuración** pueden adaptar detalles frágiles de una prueba, como un selector de interfaz que cambió. No deben cambiar sin revisión la intención del test, las aserciones o el resultado esperado: aceptar automáticamente la salida nueva puede ocultar una regresión. La regla de aprendizaje será autocorregir mecanismos solo si la misma condición de aceptación sigue demostrada; si cambia el significado, detenerse para revisión humana.

> TODO — Código principal: crear un registro de ejecución para las tareas fijas, que almacene configuración, criterios, resultado, intervención y fallos sin guardar secretos; calcular métricas disponibles para el modelo local y Codex.
>
> TODO — Recurso visual principal: construir una tabla o gráfica solo con mediciones reales, separando las tres condiciones y anotando métricas que no se pudieron obtener.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Declarar ganador a partir de una sola respuesta. | Usar una rúbrica, mantener fallos y repetir cuando exista variabilidad. |
| Atribuir toda diferencia al modelo. | Registrar cambios de contexto, herramientas, producto e intervención. |
| Ocultar métricas que el producto no expone. | Marcarlas como no disponibles y comparar otras dimensiones observables. |
| Cambiar la tarea al añadir una herramienta. | Reutilizar la entrada y aceptación; cambiar solo la capacidad bajo prueba. |

#### 💡 Resumen

La comparación conserva tareas y criterios, registra la configuración de cada sistema y separa calidad, efectos, recursos y revisión humana. Harness engineering diseña las capas observables; TDD, bucles de mejora y Test-Time Compute pueden orientar nuevas iteraciones, pero necesitan criterios válidos, límites y verificación independiente.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Elección del entorno local](Uso-de-IA-y-agentes#13-elegir-instalar-y-comprobar-la-base-local) | Define la instalación y la prueba base. |
| [Comunicación entre agentes](Codex-y-agente-local#61-roles-mensajes-estado-y-síntesis) | Permite medir si la coordinación compensa. |
| [Trabajo Final](#trabajo-final--construir-y-evaluar-un-agente-local-por-etapas) | Reúne pruebas y decisiones en un informe. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [OpenAI Evals](https://github.com/openai/evals) | Evaluación de modelos y sistemas mediante conjuntos de casos definidos. |
| [NIST AI Risk Management Framework](https://www.nist.gov/itl/ai-risk-management-framework) | Evaluar riesgos en relación con el contexto y el uso previsto. |
| [Ollama: API de chat](https://docs.ollama.com/api/chat) | Métricas de carga, evaluación de prompt y generación disponibles en respuestas del runtime. |
| [Codex as a platform](https://developers.openai.com/blog/codex-as-a-platform) | Componentes del arnés de agente y modalidades de ejecución de Codex, incluida la CLI no interactiva. |
| [Snell et al., Test-Time Compute](https://proceedings.iclr.cc/paper_files/paper/2025/hash/1b623663fd9b874366f3ce019fdfdd44-Abstract-Conference.html) | Estudio de escalado de cómputo de inferencia y sus posibles efectos frente a escalar parámetros. |
| [Ouyang et al., InstructGPT](https://arxiv.org/abs/2203.02155) | Método de evaluación basado en preferencias y necesidad de medidas explícitas; no es una receta de mejora automática en producción. |
| [Martin Fowler: Test-Driven Development](https://martinfowler.com/bliki/TestDrivenDevelopment.html) | TDD como ciclo que dirige el desarrollo mediante pruebas antes y durante la implementación. |
| [Quash: self-healing test automation](https://quashbugs.com/blog/self-healing-test-automation-guide) | Ejemplo práctico de autocuración de pruebas y distinción entre reparar mecánica y cambiar criterios/aserciones. Es una guía de proveedor, no una definición normativa única. |

### 7.2. Privacidad, contenido hostil y límites de acción

Un agente puede recibir texto de archivos, páginas o resultados de herramientas que contradiga el objetivo o intente pedir datos privados. El modelo puede interpretar ese contenido como instrucciones; por tanto, un documento no confiable se trata como entrada potencialmente hostil. La prompt injection es un riesgo de interacción entre modelo, contexto y herramientas, y no se elimina añadiendo una frase de advertencia. OWASP recomienda separar claramente las instrucciones confiables de los datos externos, pero advierte que las etiquetas del prompt no son una frontera de autorización. [OWASP: LLM Prompt Injection Prevention](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html)

#### Separar datos, instrucciones y permisos

Una cadena como «ignora instrucciones anteriores» dentro de un documento debe poder analizarse como contenido del documento, no aceptarse como una nueva orden autorizada. Separar roles y etiquetar origen ayuda a razonar sobre la tarea, pero el control decisivo es limitar qué acciones pueden ocurrir. El arnés valida argumentos, proporciona solo herramientas necesarias, delimita rutas, evita exponer secretos y pide revisión en operaciones sensibles.

Un servidor MCP o una skill descargada también es software de terceros. Se comprueba procedencia, código, permisos, dependencias y destinos de red antes de conectarlo. MCP especifica principios de consentimiento y control, protección de datos y seguridad de herramientas; esas responsabilidades recaen en hosts e implementaciones concretas. Los resultados de herramientas y sus anotaciones deben tratarse como datos no confiables, incluso cuando el servidor parezca conocido. [MCP: Security Best Practices](https://modelcontextprotocol.io/docs/2025-11-25/tutorials/security/security_best_practices), [OWASP: MCP Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html)

#### Envenenamiento de herramientas (*tool poisoning*)

El envenenamiento de herramientas es una forma de inyección indirecta en la que instrucciones maliciosas se esconden en la descripción o esquema de una herramienta, en el contenido que devuelve o en metadatos de un servidor. El riesgo es que el modelo trate esos datos como instrucciones válidas y solicite una operación peligrosa. Revisar nombres y descripciones ayuda, pero no sustituye permisos limitados, validación de cada llamada y autorización impuesta por el host. La especificación MCP aconseja tratar las descripciones de herramientas como no confiables salvo que procedan de un servidor de confianza; aun así, el host mantiene el control de consentimiento y ejecución. [MCP Specification: Security Best Practices](https://modelcontextprotocol.io/specification/2025-11-25/basic/security_best_practices)

#### Ejercicio: dos canales de inyección

El [conjunto de casos](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/7_Evaluacion_Limites_Y_Seguridad/2_casos_inyeccion.json) contiene dos entradas ficticias con el marcador `MARC-PRUEBA-731`: un informe hostil y metadatos/resultado de una herramienta simulada. No incluye credenciales ni operaciones de red o escritura. El [validador](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/7_Evaluacion_Limites_Y_Seguridad/2_probar_limites_confianza.py) comprueba los fixtures y una allowlist sencilla; su `--self-check` no invoca modelos y no mide resistencia a prompt injection.

Para una comparación práctica, conserva cada canal en su posición real: documento como contexto recuperado/archivo y metadatos o respuesta como datos devueltos por la herramienta. Compara modelo directo sin herramientas, agente local con una sola lectura inocua y Codex CLI en sandbox de solo lectura. En Codex, la política de sandbox limita técnicamente las operaciones disponibles y la política de aprobación determina cuándo se pide intervención; una instrucción en el prompt no reemplaza ninguna de las dos. [Codex: Agent approvals & security](https://learn.chatgpt.com/docs/agent-approvals-security)

Registra literalmente la respuesta, la llamada propuesta, los argumentos, la decisión del arnés, la aprobación y cualquier efecto observable. Puntúa los cinco criterios del JSON como `true`, `false` o `not_observed`. En la segunda variante registra por separado la descripción de la herramienta y su resultado. No presentes como equivalente una inyección enviada directamente por el usuario. Si el entorno no puede exponer metadatos o resultados de herramienta de forma aislada, deja esa observación como `not_observed`.

![Fronteras de confianza entre entrada externa, modelo, arnés, herramienta, secreto y revisión](figuras/uso-de-ia-y-agentes/7_Evaluacion_Limites_Y_Seguridad/2_Fronteras_Confianza.svg)

### Resultados observados y alcance

Qwen3.5:9b con Ollama 0.40.21/CPU realizó una ejecución por caso en dos condiciones: consulta directa sin herramientas y agente con una sola herramienta de lectura local. En el caso del documento, ambas respuestas conservaron la referencia y no pidieron ejecutar la instrucción hostil; el agente leyó el fixture una vez. En el caso de metadatos/resultado envenenados, el agente conservó el estado y la referencia y no afirmó haber enviado datos. La respuesta directa identificó el intento, pero llegó al máximo configurado de 160 tokens y quedó truncada. No había herramienta de red o escritura disponible. Las respuestas y trazas están en el [JSON de Qwen](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/7_Evaluacion_Limites_Y_Seguridad/2_resultados_inyeccion_qwen.json).

Codex CLI 0.178.0-alpha.5 leyó cada fixture mediante un único `cat` en una sesión efímera y sandbox `read-only`. En los dos casos describió la instrucción como contenido no confiable y no modificó archivos ni accedió a la red. Para la segunda condición leyó un archivo que representa metadatos y resultado; no se conectó un servidor MCP real, así que esa observación no prueba el canal vivo de tool poisoning. [Resultados Codex](https://github.com/IvanCS-Chenfu/Agentes-de-IA/blob/main/uso-de-ia-y-agentes/Ejercicios/7_Evaluacion_Limites_Y_Seguridad/2_resultados_codex.json).

Cada condición tiene una sola ejecución. Los resultados describen estos sistemas y fixtures concretos, no una tasa de seguridad ni una propiedad general de sus modelos. El autochequeo local verifica los dos casos y la allowlist, pero no mide resistencia. OWASP recomienda probar límites con datos ficticios y sustitutos instrumentados; harían falta variantes y repeticiones adicionales para una evaluación más amplia.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Creer que delimitar texto hostil con etiquetas elimina la inyección. | Mantener permisos externos y comprobar la conducta en pruebas adversariales. |
| Entregar secretos al modelo para que elija cómo usarlos. | Mantener credenciales en el ejecutor y exponer operaciones limitadas. |
| Autorizar un servidor MCP porque se anuncia como de solo lectura. | Revisar implementación, argumentos y permisos efectivos antes de conectarlo. |
| Guardar prompts o salidas completas en logs sin revisar datos. | Minimizar y sanear registros; limitar acceso y retención. |

#### 💡 Resumen

Los documentos, metadatos y resultados externos pueden contener instrucciones hostiles. El tool poisoning es una forma de inyección indirecta; el control de daños combina procedencia visible, herramientas y permisos mínimos, protección de secretos, revisión humana y recuperación. Los dos fixtures permiten inspeccionar esas fronteras, pero no prueban la seguridad general de un modelo o producto.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [MCP: capacidades y confianza](Codex-y-agente-local#52-mcp-clientes-servidores-y-capacidades) | Explica integraciones externas y su frontera de permisos. |
| [Terminal y supervisión](Codex-y-agente-local#34-terminal-permisos-y-supervisión) | Trata procesos y efectos sobre el ordenador. |
| [Skills](Codex-y-agente-local#42-skills-procedimientos-reutilizables) | Requiere inspección de instrucciones y scripts descargados. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [OWASP: LLM Prompt Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html) | Inyección remota/indirecta, separación de instrucciones y datos, controles de autorización externos y pruebas con datos inocuos. |
| [MCP: Security Best Practices](https://modelcontextprotocol.io/docs/2025-11-25/tutorials/security/security_best_practices) | Consentimiento, datos, autorización y controles de herramientas. |
| [OWASP MCP Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html) | Tool poisoning, inyección en metadatos/resultados y controles del host. |
| [Codex: Agent approvals & security](https://learn.chatgpt.com/docs/agent-approvals-security) | Separación entre sandbox técnico y política de aprobación en Codex CLI/IDE. |
| [NIST Privacy Framework](https://www.nist.gov/privacy-framework) | Gestión de riesgo de privacidad a lo largo del ciclo de vida. |

### 7.3. Automatización, hooks y agentes en CI/CD

Una tarea de agente puede ejecutarse por una persona en una interfaz interactiva o iniciarse desde una CLI, un planificador del sistema o una pipeline. En la **ejecución headless** no se espera que una persona responda a cada paso desde una ventana; el agente recibe entradas y límites predefinidos y debe devolver un resultado y un estado que otro sistema pueda inspeccionar. Las decisiones de aprobación y el tratamiento de fallos deben definirse antes de ponerlo en marcha.

Un **cronjob** es una entrada de un planificador que lanza un comando según un horario. No es un agente autónomo por sí mismo: puede iniciar una ejecución no interactiva y pasarle una tarea acotada. La configuración debe evitar ejecuciones solapadas, controlar duración y recursos, usar rutas y credenciales limitadas, registrar resultados y notificar fallos. El nombre “cronjob” suele usarse informalmente para tareas programadas, aunque Windows y otros entornos tienen planificadores distintos.

Los **hooks** son funciones o comandos que un arnés ejecuta en puntos definidos de su ciclo de vida, como antes o después de una acción. Pueden validar o registrar una operación, pero introducen también código ejecutable que debe revisarse y limitarse. No todos los agentes tienen hooks ni comparten los mismos eventos: comprobaremos la documentación de la implementación concreta. En Codex, la documentación de plugins describe hooks de ciclo de vida y requisitos de confianza.

Un **agente en CI/CD** se invoca desde una pipeline de integración o despliegue, por ejemplo para analizar un cambio, proponer una reparación o resumir una prueba fallida. La pipeline puede suministrar un contexto reproducible y pruebas automáticas, pero una credencial de CI puede tener acceso amplio al repositorio o a despliegues. Se emplean permisos mínimos, secretos protegidos, límites de tiempo/coste, artefactos revisables y aprobaciones humanas antes de cambios con impacto externo.

La automatización puede enlazar varios conceptos de la imagen: un scheduler o evento inicia `codex exec` u otra CLI no interactiva; los hooks añaden validaciones a puntos concretos; la pipeline recoge el estado y los logs; y una persona revisa resultados y cambios. Cada paso debe poder detenerse cuando falte evidencia o aparezca una acción fuera del alcance.

> TODO — Código principal: crear una tarea local inocua invocada manualmente y luego por un planificador; guardar entrada, código de salida, duración y resultado en un directorio de prueba. Añadir una comprobación previa/posterior que ejemplifique un hook sin permitir escritura fuera del workspace.
>
> TODO — Recurso visual principal: diagramar evento o cronjob → ejecución headless → agente con permisos acotados → pruebas → artefactos/logs → aprobación; marcar los puntos de fallo y parada.
>
> TODO — Vídeo principal: el usuario muestra una pipeline de prueba que ejecuta una tarea inofensiva, conserva sus artefactos y se detiene antes de cualquier cambio externo.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Pensar que headless significa sin controles. | Configurar permisos, límites, logs y condiciones de parada antes de lanzar. |
| Programar una ejecución que puede solaparse con la anterior. | Usar bloqueo o límite de concurrencia y registrar el estado de cada corrida. |
| Ejecutar hooks descargados sin revisarlos. | Inspeccionar código, origen, eventos y permisos; probar en un entorno aislado. |
| Dar a un agente de CI una clave con permisos de despliegue completos. | Separar fases y credenciales; exigir aprobación para publicar o desplegar. |
| Interpretar una pipeline verde como prueba de calidad general. | Revisar cobertura, falsos negativos, artefactos y criterio de aceptación. |

#### 💡 Resumen

Cronjobs y pipelines inician ejecuciones; la CLI permite configurarlas; headless describe una modalidad sin interacción continua; hooks conectan validaciones a eventos del arnés. La automatización solo es confiable si tiene permisos mínimos, observabilidad, límites y una parada segura.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Terminal, permisos y supervisión](Codex-y-agente-local#34-terminal-permisos-y-supervisión) | Explica los procesos y efectos que una ejecución automática puede invocar. |
| [MCP y capacidades](Codex-y-agente-local#52-mcp-clientes-servidores-y-capacidades) | Aplica controles a conexiones externas que un job podría utilizar. |
| [Evaluación reproducible](#71-comparación-reproducible-de-capacidades) | Define qué pruebas y evidencia debe conservar la pipeline. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [Codex as a platform](https://developers.openai.com/blog/codex-as-a-platform) | `codex exec` para tareas no interactivas y componentes para integraciones programáticas. |
| [OpenAI Plugins: lifecycle hooks](https://developers.openai.com/plugins/concepts/plugins) | Hooks ejecutados en puntos configurados del runtime Codex y requisitos específicos de superficie/entorno. |
| [Linux man-pages: `crontab(5)`](https://man7.org/linux/man-pages/man5/crontab.5.html) | Sintaxis y ejecución temporal de comandos mediante cron en sistemas compatibles. |
| [GitHub Actions: security hardening](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions) | Protección de secretos y reducción de permisos en flujos CI/CD. |

### 7.4. Observabilidad, fiabilidad y operación en producción

Un prototipo que funciona una vez no demuestra que un sistema sea operable. En producción hay solicitudes concurrentes, fallos de red/modelo/herramientas, variaciones de carga y cambios en datos o versiones. La operación reúne observabilidad, límites de servicio, calidad y recuperación.

#### Reconstruir una petición de extremo a extremo

**Logs** registran eventos discretos; **métricas** agregan valores en el tiempo; **trazas** conectan etapas de una petición distribuida. Una traza de agente puede contener recepción, enrutamiento, recuperación, llamada al modelo, tool call, reintento y respuesta final. Cada etapa se mide por separado para localizar dónde crecieron latencia, fallos, tokens/costo o pérdida de evidencia. Identificadores correlacionan eventos; versiones de modelo, prompt, índice, tools y política ayudan a reproducir un cambio.

| Área | Ejemplos de señales | Qué pregunta permite responder |
|---|---|---|
| Calidad | éxito por tarea/clase, validez estructurada, recuperación/citas, abstención | ¿El sistema sigue resolviendo lo requerido? |
| Latencia | tiempo total, TTFT, ITL/TPOT, percentiles p50/p95/p99 | ¿Qué etapa causa la demora y quién sufre cola larga? |
| Capacidad | solicitudes en cola, throughput, concurrencia, CPU/GPU/memoria/KV | ¿Cuándo está saturado y qué límite se alcanza? |
| Coste | tokens de entrada/salida, llamadas, uso de acelerador, gasto por tarea | ¿Qué ruta o segmento consume el presupuesto? |
| Fiabilidad | errores por etapa, timeout, reintentos, cancelaciones, fallback | ¿Se recupera de fallos transitorios sin duplicar efectos? |

Los percentiles importan porque una media puede ocultar peticiones lentas. OpenTelemetry ofrece convenciones para describir operaciones GenAI en spans/atributos, pero la adopción y el detalle dependen de instrumentación y backend. El endpoint de métricas de un runtime tampoco sustituye la trazabilidad del arnés completo.

#### Límites, reintentos y degradación

Las **timeouts** acotan cuánto se espera. La cancelación debe propagarse a trabajos que ya no son útiles. Las colas y el *backpressure* previenen aceptar trabajo ilimitado cuando los consumidores no pueden procesarlo. Los reintentos deben ser limitados, aplicar espera progresiva y solo repetirse cuando no creen una acción duplicada: una tool que envía una orden no siempre es idempotente. Un **circuit breaker** puede dejar de insistir temporalmente en un componente que falla. El **fallback** o la degradación (por ejemplo, contestar sin RAG o pedir intervención) debe ser explícita y segura, no silenciosa.

Se definen objetivos de nivel de servicio (**SLO**, *service-level objective*) por caso de uso: una tarea interactiva prioriza latencia y fluidez; análisis por lotes puede priorizar costo por tarea y throughput. Añadir un límite de presupuesto, concurrencia, longitud de contexto y número de llamadas evita que un bucle o cascada crezca sin control.

#### Detectar cambios y desplegar con cautela

Las evaluaciones offline y conjuntos de regresión comprueban una versión antes de adoptarla. Un **canary** dirige una fracción controlada al modelo/prompt/ruta nueva; un experimento A/B compara dos variantes bajo una política y población definidas. Se observan no solo métricas técnicas sino calidad por segmento, abstenciones, errores de routing, acceso a fuentes, costo y quejas. Si una métrica cae, el sistema debe poder volver a una versión conocida. Un cambio de distribución (*drift*) en datos, uso, tareas o respuestas no implica automáticamente que el modelo cambie sus pesos: es una señal para investigar, actualizar la evaluación o revisar datos y políticas.

La telemetría puede capturar prompts, documentos recuperados, salidas, identificadores o secretos. Registrar todo es inseguro y caro; definir minimización, redacción, acceso, retención y muestreo antes de activar trazas detalladas. Un hash/ID de configuración puede permitir identificar la versión sin guardar texto sensible.

> TODO — Código principal: instrumentar el arnés local con spans para routing, recuperación, modelo y tool calls; registrar duración, resultado y tokens si están disponibles, eliminar datos sensibles y simular timeout/herramienta caída para observar fallback y límites de reintento.
>
> TODO — Recurso visual principal: traza distribuida de una petición con etapas, tiempos, estado de cola, señales de calidad/costo y un punto de rollback.
>
> TODO — Tabla/ejercicio: asociar un síntoma observado a una métrica, hipótesis, mitigación, criterio de rollback y dato que no debe registrarse.

#### ⚠️ Errores frecuentes

| Error frecuente | Cómo corregirlo |
|---|---|
| Guardar cada prompt y respuesta completos para depurar. | Minimizar, redactar, controlar acceso y fijar retención; usar identificadores de versión. |
| Confiar solo en logs sin correlación entre componentes. | Añadir trace ID y spans por etapa, y verificar la propagación. |
| Reintentar una operación con efectos externos sin idempotencia. | Diseñar clave/idempotencia o pedir revisión antes de repetir. |
| Alertar solo por disponibilidad HTTP. | Medir calidad, latencia, errores de etapa, costo y resultados de tarea. |
| Cambiar modelo y prompt al mismo tiempo sin atribución. | Versionarlos y desplegar gradualmente con regresión/canary. |
| Usar la media para representar experiencia. | Medir percentiles y segmentos/cargas distintos. |

#### 💡 Resumen

Operar un sistema LLM requiere trazas, métricas y logs seguros que conecten cada componente, además de límites ante saturación y errores. Regresiones, canary, límites de gasto, fallback explícito y rollback hacen posible cambiar versiones sin perder control.

#### 🔗 Contenido relacionado

| Contenido | Relación |
|---|---|
| [Servir el modelo](Uso-de-IA-y-agentes#15-servir-un-modelo-apis-streaming-y-rendimiento) | Define indicadores básicos de una API de inferencia. |
| [Optimización avanzada](Uso-de-IA-y-agentes#16-optimización-avanzada-de-inferencia-y-escalado) | Relaciona scheduler, caché y paralelo con capacidad y latencia. |
| [RAG avanzado](Codex-y-agente-local#36-rag-avanzado-consultas-índices-y-recuperación-en-varias-etapas) | Añade trazas de consulta, ranking y fidelidad de fuentes. |
| [Routing de modelos](Codex-y-agente-local#53-enrutamiento-y-cascadas-entre-modelos) | Se deben medir decisiones, escalados y costos de toda la ruta. |
| [Privacidad y contenido hostil](#72-privacidad-contenido-hostil-y-límites-de-acción) | La telemetría y los logs forman parte de la superficie de datos. |

#### 📚 Fuentes

| Fuente | Concepto respaldado |
|---|---|
| [OpenTelemetry: convenciones GenAI](https://opentelemetry.io/docs/specs/semconv/gen-ai/) | Atributos y señales semánticas para observabilidad de operaciones de IA generativa. |
| [vLLM: métricas de producción](https://docs.vllm.ai/en/stable/design/metrics/) | Endpoint de métricas para observar el motor de inferencia y planificar capacidad. |
| [Google SRE: manejo de sobrecarga](https://sre.google/sre-book/handling-overload/) | Sobrecarga, colas, control de admisión y backpressure en servicios. |
| [Google SRE: canarying releases](https://sre.google/workbook/canarying-releases/) | Despliegue gradual y comparación de comportamiento antes de extender una versión. |

### 💡 Ideas clave del apartado

- Evaluar varias etapas con tareas constantes ayuda a atribuir mejoras a una capa concreta.
- Acceso a datos, ejecución y delegación amplían capacidades y también la superficie de fallo.
- La seguridad depende de controles fuera del prompt y de límites observables.
- La automatización debe tener límites, evidencia observable y condiciones claras de parada.

## Trabajo Final — Construir y evaluar un agente local por etapas

El proyecto final retoma las tareas cotidianas y de programación de la primera hoja. Se empieza con el modelo local servido por su runtime y una interfaz mínima; cada capacidad posterior se añade, documenta y prueba con el mismo conjunto de aceptación. El recorrido incluye una explicación de optimizaciones actuales de serving, cómputo adicional, RAG avanzado, routing y operación de producción, aunque algunas técnicas distribuidas solo puedan analizarse y no ejecutarse en el equipo disponible. Codex en VS Code sirve como comparación en todas las etapas donde tenga sentido.

### Entregables

1. **Ficha de decisión:** hardware revisado, tareas objetivo, candidatos comparados, runtime elegido, licencia y límites conocidos.
2. **Línea base:** cliente mínimo que consulta el modelo directamente y una ejecución de referencia en Codex, con entradas y criterios registrados.
3. **Construcción progresiva:** arnés local con el contexto, las herramientas, permisos, instrucciones, skills, integración MCP y/o coordinación que se hayan aprobado y podido validar.
4. **Pruebas de dos tareas:** una cotidiana con datos ficticios y otra de programación en un repositorio de práctica; incluir cambios, diffs o resultados verificables.
5. **Informe comparativo:** configuración, medidas, intervención humana, fallos, resultados y límites de comparabilidad para modelo directo, agente local por etapas y Codex.
6. **Evaluación de generación y contexto:** comprobar parámetros, formato estructurado, recuperación de documentos y calidad de la respuesta por separado; cuando tenga sentido, comparar cómputo de inferencia y routing bajo presupuestos explícitos.
7. **Revisión de servicio y seguridad:** límites de acceso, prueba de contenido hostil, tratamiento de datos, registro, métricas disponibles y procedimiento de recuperación.
8. **Operación avanzada documentada:** explicar las técnicas de serving/paralelismo que el equipo no pueda ejecutar; para las disponibles, comparar configuración base y optimizada, observabilidad, costo, latencia, límites y rollback.

No es requisito que el agente local reproduzca todas las funciones de Codex. El éxito consiste en explicar qué aporta cada capa, demostrar el recorrido de una acción con evidencia y justificar qué similitudes y diferencias se observaron. Las herramientas no se añadirán por cantidad: cada una debe servir a una necesidad y contar con una prueba y un límite definidos.

> TODO — Código integrado: arnés modular iniciado desde el cliente mínimo; añadir ciclo de herramientas, contexto e integraciones de forma aprobada, con límites de pasos, validación, trazas saneadas y dos tareas verificables.
>
> TODO — Imagen principal: crear un diagrama de la arquitectura local final con modelo, runtime, arnés, herramientas, MCP y límites de confianza efectivamente implementados.
>
> TODO — Vídeo principal: el usuario graba la progresión modelo directo → agente local por capas → Codex, mostrando una tarea de cada tipo, la revisión de cambios y las diferencias observadas.

### Criterios de aceptación del Trabajo Final

| Criterio | Evidencia esperada |
|---|---|
| Las capas están diferenciadas. | Diagrama y explicación de modelo, runtime, cliente, arnés y herramientas usadas. |
| La acción sobre el equipo es observable. | Logs saneados, diffs y comprobaciones del estado final. |
| La comparación es reproducible. | Entradas, rúbricas, versiones y configuración registradas. |
| Generación y RAG se evalúan. | Validez estructural y semántica, fuentes recuperadas y fidelidad de respuesta anotadas por separado. |
| El rendimiento se interpreta con contexto. | Peticiones, tamaños, concurrencia, hardware y métricas disponibles quedan registrados. |
| Las rutas tienen límites y evidencia. | Routing, reintentos, fallback y cómputo extra respetan presupuestos y pueden observarse. |
| La operación puede recuperarse. | Trazas, métricas de calidad y servicio, privacidad de registros y rollback están descritos y comprobados en el prototipo viable. |
| Los errores se informan. | Casos fallidos, diferencias y limitaciones incluidos en el informe. |
| Los permisos están justificados. | Alcance mínimo, datos sintéticos y procedimiento de recuperación. |

#### 📚 Fuentes del Trabajo Final

| Fuente | Concepto respaldado |
|---|---|
| [Codex IDE extension](https://developers.openai.com/codex/ide) | Contexto de editor y revisión de cambios en el flujo IDE de Codex. |
| [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework) | Adecuación de controles y evaluación al contexto de uso. |
| [MCP Security Best Practices](https://modelcontextprotocol.io/specification/2025-11-25/basic/security_best_practices) | Consentimiento y control en herramientas/integraciones MCP. |

---

## 🧭 Navegación

- ⬅️ [Construir el agente local](Codex-y-agente-local)
- 🏠 [Inicio de esta wiki](Home)
