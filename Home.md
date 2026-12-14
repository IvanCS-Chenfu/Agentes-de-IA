# 🤖 Agentes de IA

> Aprende desde cero cómo se usan los modelos LLM y SLM actuales y avanza hasta técnicas complejas de serving, inferencia, recuperación, routing y operación de agentes. En el tema 2 partirás de una consulta local directa, añadirás cada capa gradualmente y la compararás con Codex en VS Code.

Esta primera versión desarrolla los dos temas del repositorio. El tema **Uso de IA y agentes** comienza con modelo, runtime y contexto; después explica servicio y optimización de inferencia, razonamiento con cómputo adicional, RAG avanzado, routing entre modelos, herramientas, skills, MCP, delegación y operación observable. La ruta llega desde una consulta local sencilla hasta arquitecturas complejas actuales. Sus recursos prácticos se realizarán progresivamente después de revisar el texto. **Fundamentos y entrenamiento de modelos de IA** mantiene su explicación teórica y deja sus prácticas pendientes.

## 🎯 Qué encontrarás

| Bloque | Tema | Qué aprenderás | Nivel |
|---|---|---|---|
| 🧠 Modelos | [Fundamentos y entrenamiento de modelos de IA](Fundamentos-y-entrenamiento-de-modelos-de-IA) | Qué aprende un modelo, cómo funciona un LLM, cómo se entrena y evalúa, qué límites impone el hardware y en qué se diferencian familias de modelos. | Inicial → avanzado |
| 🛠️ Uso y agentes | [Uso de IA y agentes](Uso-de-IA-y-agentes) | Elegir y servir modelos locales; comprender generación, formatos estructurados, multimodalidad, memoria y cachés; estudiar serving avanzado, cómputo de inferencia, RAG avanzado, routing de modelos, herramientas y operación de agentes, comparándolos con Codex en VS Code. | Inicial → avanzado |

## 🧭 Mapa global de conocimiento

```mermaid
flowchart LR
    M["Modelo: pesos y generación"] --> R["Runtime: ejecutar el modelo"]
    R --> S["Servidor y API de inferencia"]
    S --> I["Optimización: batching, caché KV y paralelismo"]
    I --> C["Contexto y cómputo de inferencia"]
    C --> A["Arnés: contexto y ciclo de agente"]
    A --> G["RAG básico y recuperación avanzada"]
    G --> H["Herramientas y routing de modelos"]
    H --> O["Observabilidad y operación"]
    O --> E["Comparación, evaluación y controles"]
    click M "Fundamentos-y-entrenamiento-de-modelos-de-IA" "Abrir fundamentos y entrenamiento"
    click R "Uso-de-IA-y-agentes#12-qué-hace-un-modelo-y-qué-aporta-un-runtime" "Entender el runtime"
    click S "Uso-de-IA-y-agentes#15-servir-un-modelo-apis-streaming-y-rendimiento" "Servir el modelo"
    click I "Uso-de-IA-y-agentes#16-optimización-avanzada-de-inferencia-y-escalado" "Optimizar la inferencia"
    click C "Uso-de-IA-y-agentes#27-modelos-de-razonamiento-y-cómputo-en-inferencia" "Medir cómputo adicional"
    click A "Codex-y-agente-local#3-del-modelo-al-agente-arnés-herramientas-y-cambios" "Construir el arnés"
    click G "Codex-y-agente-local#36-rag-avanzado-consultas-índices-y-recuperación-en-varias-etapas" "Mejorar recuperación RAG"
    click H "Codex-y-agente-local#53-enrutamiento-y-cascadas-entre-modelos" "Enrutar entre modelos"
    click O "Evaluacion-y-automatizacion#74-observabilidad-fiabilidad-y-operación-en-producción" "Operar y observar el sistema"
    click E "Evaluacion-y-automatizacion#7-evaluación-límites-y-seguridad" "Evaluar y proteger"
```

El primer tema explica los modelos y sus límites. El segundo se puede leer de forma independiente: introduce dentro de su propia ruta las distinciones mínimas que necesita y enlaza al primero como ampliación, no como requisito.

## 📚 Ruta de lectura

1. [Qué aprende una IA](Fundamentos-y-entrenamiento-de-modelos-de-IA#1-qué-aprende-una-ia) → sigue datos, objetivos y parámetros.
2. [Anatomía de un LLM](Fundamentos-y-entrenamiento-de-modelos-de-IA#3-anatomía-de-un-llm) → conecta texto, representaciones y generación.
3. [Elegir e instalar el entorno local](Uso-de-IA-y-agentes#1-elegir-e-instalar-el-entorno-local) → parte del hardware y las tareas.
4. [Prompts, tokens y contexto](Uso-de-IA-y-agentes#2-prompts-tokens-y-ventana-de-contexto) → sigue los mensajes hasta la generación, conoce parámetros, formatos estructurados, multimodalidad, cachés y cómputo de inferencia.
5. Sigue por [Construir el agente local](Codex-y-agente-local) y [Evaluación y Trabajo Final](Evaluacion-y-automatizacion), que también cubre automatización y CI/CD.

## 🗂️ Hojas disponibles

| Hoja | Contenido | Nivel |
|---|---|---|
| [Fundamentos y entrenamiento de modelos de IA](Fundamentos-y-entrenamiento-de-modelos-de-IA) | Apartados 1–4: aprendizaje, matemáticas, LLM y entrenamiento. | Inicial → avanzado |
| [Hardware y familias de modelos](Hardware-y-familias-de-modelos) | Apartados 5–7 y Trabajo Final: recursos locales, modelos especializados, límites y lectura crítica. | Intermedio → avanzado |
| [Uso de IA y agentes](Uso-de-IA-y-agentes) | Apartados 1–2: instalación, memoria, servicio, optimización de inferencia y serving de adaptadores; contexto, generación, multimodalidad y cómputo de razonamiento. | Inicial → avanzado |
| [Construir el agente local](Codex-y-agente-local) | Apartados 3–6: arnés, RAG básico y avanzado, archivos/terminal, Projects, skills, herramientas, API keys, MCP, routing entre modelos y comunicación multiagente. | Inicial → avanzado |
| [Evaluación y Trabajo Final](Evaluacion-y-automatizacion) | Apartado 7 y Trabajo Final: evaluación de modelos/RAG/serving, seguridad, automatización, observabilidad, fiabilidad y operación en producción. | Intermedio → avanzado |

## 🧪 Prácticas y recursos

La primera versión de **Uso de IA y agentes** ya está aceptada. Sus ejercicios, códigos y figuras se desarrollan subapartado por subapartado; cada TODO indica qué recurso queda pendiente y qué idea ayudará a comprobar.

El itinerario práctico continúa por **Uso de IA y agentes**. El 1.3 ya cuenta con sus pruebas y guía; el 1.4 incorpora un programa para comparar Qwen3.5 9B con dos contextos y un diagrama de memoria de inferencia. La ejecución contra Ollama real queda pendiente porque no se pudo conectar desde la sesión de preparación. El tema de fundamentos está explicado en esta versión, pero sus recursos prácticos siguen pendientes mientras avanzamos por el tema 2.

## 🔗 Conexiones

- [Programación](https://github.com/IvanCS-Chenfu/Programacion/wiki) — se enlazarán los contenidos de Python, Git y pruebas cuando estén disponibles y validados.
- [Visión por Computador](https://github.com/IvanCS-Chenfu/Vision-por-Computador/wiki) — posible conexión con percepción visual y sistemas multimodales.
- [ROS 2](https://github.com/IvanCS-Chenfu/ROS2/wiki) y [Gazebo](https://github.com/IvanCS-Chenfu/Gazebo/wiki) — rutas de ampliación para agentes físicos y simulación.

## 🌐 Accesos

- 🏠 [Wiki principal](https://github.com/IvanCS-Chenfu/IvanCS-Chenfu/wiki)
- 💻 [Repositorio](https://github.com/IvanCS-Chenfu/Agentes-de-IA)
- 🧭 [Inicio de esta wiki](Home)
