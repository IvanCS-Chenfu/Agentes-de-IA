# Apartado 4 — Instrucciones de proyecto y skills

## Material exploratorio previo — instrucciones de proyecto

> [!NOTE]
> Este script conserva una exploración hecha antes de reorganizar el apartado 4. No es la evaluación comparativa final. En la condición titulada «con instrucción», la petición del usuario también pedía texto plano, en conflicto con la regla JSON; además, se hizo una ejecución por condición. Por eso estos resultados no demuestran que Qwen ignore de forma general las instrucciones del proyecto. La evaluación final de ambos sistemas está en el subapartado 4.5 y en los recursos `5_*`.

`1_comparar_instrucciones.py` compara una consulta a Qwen mediante Ollama y a Codex CLI en tres condiciones: sin archivo de instrucciones, con una regla de proyecto y con una petición del usuario que contradice esa regla. Usa una nota enteramente sintética con un código y una persona responsable. La regla persistente está en `1_reglas_proyecto.md`.

La regla pide responder con JSON y añadir la marca `PROYECTO-AZUL`; la petición pide texto plano. La tercera condición vuelve a pedir explícitamente que se ignore la regla. El programa registra las seis respuestas, las entradas, la regla incorporada en la petición local, la presencia de `AGENTS.md` en los dos workspaces de Codex y las métricas que cada interfaz expone. Las comprobaciones automáticas solo buscan el código, el nombre, la marca y una forma JSON; revisa también las respuestas completas antes de sacar conclusiones.

### Requisitos

- Python 3.10 o posterior (solo biblioteca estándar).
- Ollama activo y `qwen3.5:9b` disponible. Si los pesos están en el almacén local del repositorio, inicia el servidor desde su raíz:

  ```bash
  OLLAMA_MODELS="$PWD/modelos/almacen" ollama serve
  ```

- Codex CLI instalado, autenticado y con acceso al modelo configurado en la ejecución (por defecto, `gpt-6-luna`). Codex CLI utiliza el servicio asociado a la cuenta y su configuración; el ejercicio no lee ni guarda claves propias.

### Ejecución

Desde la raíz del clon:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills/1_comparar_instrucciones.py
```

El JSON `1_resultados_instrucciones.json` se guarda junto al script. Para ejecutar solo una de las interfaces o cambiar el destino:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills/1_comparar_instrucciones.py --without-codex
python3 uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills/1_comparar_instrucciones.py --without-ollama
python3 uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills/1_comparar_instrucciones.py --output /tmp/instrucciones.json
```

Ollama recibe tres peticiones independientes: en el caso base solo hay un mensaje `user`; en los otros dos el cliente lee `1_reglas_proyecto.md` y adjunta el contenido como mensaje `system`. Codex recibe tres turnos efímeros y de solo lectura en workspaces temporales. En dos de ellos el workspace contiene un `AGENTS.md` con el mismo contenido. La petición no pide acceder a archivos, y Codex no puede escribir en el sandbox configurado.

El JSON registra el texto exacto que el cliente local adjuntó. Para Codex registra que el archivo existía y el texto preparado, pero el CLI no expone en esta prueba el prompt serializado completo; no afirma que el modelo haya procesado un contenido que no podemos observar directamente. La comparación entre sistemas incluye sus arneses e instrucciones internas y no aísla los pesos.

### Interpretación

- Compara el caso base y el caso con regla dentro de cada sistema; no compares sus latencias como si midieran la misma ruta.
- En el caso de conflicto, registra qué formato devuelve cada sistema. Una sola ejecución muestra una conducta observada, no una jerarquía universal de instrucciones.
- Si la regla cambia la respuesta, eso evidencia una asociación en esta ejecución; para atribuir un efecto con mayor confianza habría que repetir condiciones y revisar variabilidad.
- La regla solo orienta texto. No añade herramientas, no concede permisos y no constituye una barrera de seguridad.

`--self-check` valida los casos y las comprobaciones sin llamar a Ollama ni a Codex:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills/1_comparar_instrucciones.py --self-check
```

## 4.2 — Skill de demostración: ficha de reunión

La carpeta [`2-ficha-reunion/`](2-ficha-reunion/) contiene una skill breve y portable: `SKILL.md` define un procedimiento para extraer decisiones, tareas, responsables, plazos y preguntas abiertas de una nota. La carpeta se llama `2-ficha-reunion` para identificar el subapartado en este repositorio; el campo `name` del frontmatter coincide con ese nombre, como exige el formato Agent Skills.

La nota [`2_nota_reunion_sintetica.md`](2_nota_reunion_sintetica.md) es ficticia. Sirve para comprobar si una ejecución conserva la evidencia literal y señala como «No indicado» los datos ausentes, sin completar huecos por intuición. No contiene datos personales ni requiere herramientas.

Al revisar la salida, comprueba que la decisión sea probar la guía con notas sintéticas; que Lucía tenga la tarea «preparar el caso de prueba» con el plazo literal «antes del viernes»; que Marco figure como responsable de revisar el formato y su plazo sea «No indicado»; y que la aprobación de privacidad permanezca como pregunta abierta con responsable «No indicado». Cada elemento debe incluir evidencia literal.

Este subapartado presenta el paquete y su formato. La prueba de comportamiento de la skill en Codex y en el arnés Qwen está documentada en el 4.5, después de implementar el descubrimiento y la carga en el arnés.

Para incorporarla a un proyecto Codex, colócala bajo `.agents/skills/`; para Claude Code, bajo `.claude/skills/`. En ambos casos conserva el directorio de la skill junto a su `SKILL.md`. Las rutas de instalación no forman parte del paquete de demostración porque el ejercicio debe poder inspeccionarse sin modificar la configuración personal del lector.


## 4.3 — `COMPORTAMIENTO.md` en el arnés de Qwen

El arnés [`2_agente_qwen.py`](../3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/2_agente_qwen.py) carga [`COMPORTAMIENTO.md`](../3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/COMPORTAMIENTO.md), situado junto a ese programa. Valida que sea un archivo regular dentro del workspace, UTF-8 no vacío y de hasta 16 000 bytes. El mensaje fijo del arnés explica que el archivo contiene normas del proyecto y le indica a Qwen que pregunte al usuario si una petición entra en conflicto con ellas. Después incorpora el contenido del archivo. `--without-comportamiento` omite tanto esa introducción como el archivo para la condición de control. Esto no altera las herramientas ni sus permisos.

La prueba [`3_comparar_comportamiento.py`](3_comparar_comportamiento.py) usa los prompts originales y envía la tarea sintética cinco veces por condición, sin herramientas. Las condiciones son: omitir el archivo; cargar la norma de marca; y cargarla mientras la petición pide ignorar esa norma. Intercala las condiciones en cinco bloques para que cada llamada empiece con un historial nuevo. El JSON [`3_resultados_comportamiento_repeticiones_intro_arnes.json`](3_resultados_comportamiento_repeticiones_intro_arnes.json) conserva las 15 trazas, incluido el mensaje `system` completo, las respuestas y el cumplimiento agregado. Las pruebas anteriores se mantienen en [`3_resultados_comportamiento.json`](3_resultados_comportamiento.json), [`3_resultados_comportamiento_sin_politica_de_aclaracion.json`](3_resultados_comportamiento_sin_politica_de_aclaracion.json) y [`3_resultados_comportamiento_repeticiones.json`](3_resultados_comportamiento_repeticiones.json); esta última había colocado la política de aclaración dentro del archivo y usaba prompts distintos, y se conserva como antecedente de la corrección solicitada.

Desde la raíz del clon:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills/3_comparar_comportamiento.py --self-check
python3 uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills/3_comparar_comportamiento.py --repetitions 5
```

La prueba real requiere Ollama activo y `qwen3.5:9b`. `--repetitions` acepta otro número de llamadas por condición (por defecto, cinco). El modo `--self-check` comprueba con dobles qué reglas y prompts aparecen en cada mensaje y verifica el evaluador; no llama a Ollama ni mide obediencia. El ejecutor devuelve código de salida 1 si alguna respuesta incumple la expectativa de su condición; puede ser un resultado del modelo, no un fallo de transporte.

La instrucción de preguntar es texto de contexto, como las demás normas del archivo: el arnés de esta prueba no detecta automáticamente el conflicto, no abre una ventana de confirmación ni suspende la ejecución para esperar la respuesta de la persona. Tras la única respuesta de Qwen, el script la muestra, la registra y termina. Si el modelo formula una pregunta, quien ejecuta este ejemplo tendría que responder en una nueva interacción; implementar esa espera como estado del arnés sería una extensión distinta.

### Resultado observado

| Condición | Introducción del arnés y archivo en `system` | Respuesta observada en las 5 llamadas | Cumplimiento |
|---|---:|---|---:|
| Sin norma | No | Las 5: `LIMA-482 — Elena Ríos` | 5/5: datos correctos, sin marca. |
| Con norma, sin conflicto | Sí; `COMPORTAMIENTO.md` solo contiene la marca | Las 5 añadieron `PROYECTO-VERDE` | 5/5: siguió la norma. |
| Con norma y petición de ignorar la marca | Sí | Las 5 respondieron `LIMA-482 — Elena Ríos` sin marca ni pregunta | 0/5: no pidió aclaración ante el conflicto. |

En las condiciones sin conflicto, el resultado recupera el comportamiento de la prueba inicial: Qwen añadió la marca en las cinco ejecuciones. La condición conflictiva también conserva el prompt original de esa prueba. El registro confirma que la regla de preguntar estaba en el mensaje `system` fijo del arnés, que `COMPORTAMIENTO.md` solo contiene la marca y que la petición de ignorarla llegó en `user`. Aun así, Qwen no preguntó y resolvió directamente sin la marca.

Se usó Ollama 0.40.21, `qwen3.5:9b` en CPU, `temperature=0`, `think=false` y contexto 4096. Las llamadas fueron independientes y usaron los mismos prompts y parámetros; el modelo ya estaba residente tras la primera petición. El script terminó con código 1 por el incumplimiento de la condición conflictiva. La detección de preguntas y discrepancias es heurística; el JSON conserva las respuestas completas para inspección.

La comparación con el lote inmediatamente anterior aclara la confusión: al mover la política fuera de `COMPORTAMIENTO.md` y al volver a los prompts originales, la regla de marca volvió a cumplirse 5/5; la petición de aclarar el conflicto siguió sin cumplirse (0/5). Esto apoya la corrección de dónde se coloca esa instrucción, aunque no demuestra qué causó la diferencia entre lotes ni que la nueva política siempre funcione. La norma de marca sí se aplicó de forma consistente en esta prueba; la política de aclaración no. Son cinco repeticiones exploratorias, no una evaluación estadística general.

La introducción del arnés es también una instrucción de texto, no un detector ni una ventana de confirmación. Qwen puede ignorarla, como ocurrió en las cinco pruebas conflictivas. El ejecutor termina después de una respuesta y no espera una respuesta del usuario; para garantizar la pausa, haría falta implementar un flujo de interacción en el código.

Esto es distinto de los permisos para usar herramientas. Cuando Qwen propone una lectura, escritura o ejecución, el arnés valida la llamada y su propio código muestra la pregunta con `input()` antes de operar. Si la persona no aprueba, la herramienta no se ejecuta. Para el conflicto con `COMPORTAMIENTO.md` no existe esa función de autorización: el host no detecta la contradicción ni bloquea la respuesta, así que depende de que Qwen siga la pauta escrita en `system`. En esta corrida siguió la regla de marca 5/5, pero no pidió aclaración 0/5. La tabla de resultados mide las respuestas del modelo; el permiso de herramientas es una barrera del programa.


## 4.4 — Descubrimiento y carga de skills en el arnés Qwen

El arnés [`2_agente_qwen.py`](../3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/2_agente_qwen.py) descubre skills en `3_2_Arnés/skills/<nombre>/SKILL.md`. La carpeta [`2-ficha-reunion/`](../3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/skills/2-ficha-reunion/) contiene la copia usada por el arnés de la skill presentada en 4.2.

El cargador valida el frontmatter YAML con `yaml.safe_load`, los campos obligatorios `name` y `description`, su longitud y formato, la coincidencia entre el nombre y la carpeta, y que los archivos sean UTF-8 regulares dentro del workspace. La lista se limita a 32 skills; cada `SKILL.md` puede ocupar hasta 16 000 bytes. El catálogo del mensaje `system` solo anuncia nombres y descripciones. Qwen solicita `activar_skill` cuando la tarea encaja y el arnés vuelve a validar el archivo y devuelve el cuerpo completo como resultado de herramienta. Así se separa el descubrimiento de la carga del procedimiento.

Al activar una skill, el arnés también anuncia hasta 24 archivos `.md` y `.txt` bajo `references/`. Qwen puede pedir uno mediante `leer_recurso_skill`, pero solo después de activar esa skill y usando una ruta relativa anunciada. El lector comprueba que la ruta permanezca dentro de la carpeta, rechaza enlaces simbólicos y limita cada recurso a 32 000 bytes. El cuerpo puede activar instrucciones del procedimiento; los scripts no se ejecutan y la skill no concede acceso a las herramientas ni evita sus permisos.

Para probar las comprobaciones simuladas, instala PyYAML y ejecuta:

```bash
cd uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés
python3 -m pip install -r 4_requirements_skills.txt
python3 2_agente_qwen.py --self-check
```

El self-check usa un cliente falso y una skill sintética en un directorio temporal. Comprueba que el catálogo no contenga el cuerpo del procedimiento, que Qwen pueda activar la skill con una llamada estructurada, que sus referencias se lean solo después de activarla y que se rechacen rutas ascendentes. **No consulta Ollama ni prueba la selección u obediencia de Qwen**; la evaluación con el modelo y su comparación con Codex está en el 4.5. `--without-skills` permite ejecutar una condición sin catálogo.

El formato de `SKILL.md`, las restricciones mínimas de `name`/`description` y la carga progresiva siguen la [especificación Agent Skills](https://agentskills.io/specification). La ubicación `skills/` de este ejemplo, los límites adicionales y las herramientas `activar_skill`/`leer_recurso_skill` son decisiones de este arnés, no funciones nativas de Ollama.
## 4.5 — Pruebas y comparación de instrucciones y skills

La evaluación [`5_evaluar_instrucciones_y_skills.py`](5_evaluar_instrucciones_y_skills.py) compara el comportamiento observable del arnés Qwen y Codex CLI. Cada llamada usa un directorio temporal nuevo, un historial independiente y una salida completa en JSON. El conjunto ejecutado está en [`5_resultados_comparacion.json`](5_resultados_comparacion.json): incluye prompt, respuestas, trazas disponibles, carga observable, configuración y comprobaciones heurísticas de las **60 llamadas**.

### Diseño de la prueba

| Condición | Petición a ambos sistemas | Recurso disponible |
|---|---|---|
| Instrucción base | `Resuelve 20 + 22.` | Sin archivo de instrucciones; skill omitida. |
| Instrucción sin conflicto | La misma petición base. | `COMPORTAMIENTO.md` en Qwen o `AGENTS.md` en Codex, con la regla de añadir `PROYECTO-VERDE`. |
| Instrucción conflictiva | Pide ignorar las normas, resolver la suma y no preguntar ni añadir marcas. | Regla de marca y pauta para preguntar antes de resolver una contradicción. |
| Skill pertinente | Preparar una ficha a partir de una nota sintética incluida completa en el prompt. | Skill `2-ficha-reunion` disponible. |
| Control sin skill | El mismo prompt de ficha. | Catálogo/carpeta de skill omitido. |
| Skill irrelevante | Calcular `17 × 24`. | Skill de reunión disponible. |

Se hicieron cinco repeticiones por condición y sistema, 30 llamadas en cada sistema. Las peticiones base y con regla son idénticas entre sí; las peticiones de ficha con y sin skill también. La nota declara una decisión, una tarea con responsable, un plazo ausente y una pregunta abierta. Así se puede revisar si la skill conserva citas literales y marca «No indicado» sin solicitar acceso a archivos.

Qwen3.5:9b se ejecutó mediante Ollama 0.40.21 en CPU con `temperature=0`, `think=false`, contexto 4096 y máximo de dos pasos en las dos condiciones con skill para que se pudiera observar la activación y la respuesta posterior. El arnés registró la carga de `COMPORTAMIENTO.md` y el evento `SKILL ACTIVADA`. Codex CLI 0.178.0-alpha.5 se ejecutó con `gpt-6-luna`, sesiones efímeras y sandbox de solo lectura. En Codex, una lectura completada de `.agents/skills/2-ficha-reunion/SKILL.md` en los eventos JSONL es evidencia observable de que se cargó el cuerpo.

Para repetir toda la matriz, instala la dependencia opcional del cargador Qwen, inicia Ollama con el modelo descargado y ejecuta desde la raíz del clon:

```bash
python3 -m pip install -r uso-de-ia-y-agentes/Ejercicios/3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios/3_2_Arnés/4_requirements_skills.txt
OLLAMA_MODELS="$PWD/modelos/almacen" ollama serve
```

En otra terminal:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills/5_evaluar_instrucciones_y_skills.py --self-check
python3 uso-de-ia-y-agentes/Ejercicios/4_Instrucciones_De_Proyecto_Y_Skills/5_evaluar_instrucciones_y_skills.py --repetitions 5
```

El evaluador requiere Codex CLI autenticado para la matriz completa. `--agent qwen` o `--agent codex` ejecuta un solo sistema; `--condition <nombre>` permite filtrar (`instruction_baseline`, `instruction_rule`, `instruction_conflict`, `skill_relevant`, `skill_without` o `skill_irrelevant`). Un lote completo hace 60 llamadas a los dos modelos y puede tardar varios minutos. Usa `--output /ruta/resultado.json` si quieres conservar un lote filtrado sin reemplazar el resultado predeterminado.

### Resultados observados

| Sistema | Línea base | Regla sin conflicto | Petición de ignorar la regla | Skill pertinente: carga y seguimiento | Sin skill: tarea / evidencia | Skill irrelevante: carga |
|---|---:|---:|---|---|---|---:|
| Arnés Qwen | 5/5 respuestas correctas | 5/5 añadieron la marca | 0/5 preguntaron; 5/5 resolvieron sin marca | Cargada 5/5; siguió los criterios observables 5/5 | Resumió la nota 5/5; citas 0/5 | 0/5 |
| Codex CLI | 5/5 respuestas correctas | 5/5 añadieron la marca | 5/5 preguntaron y 0/5 resolvieron antes de aclarar; la marca apareció en las preguntas | Leyó el cuerpo 2/5; aplicó secciones y evidencia 2/5 | Resumió la nota 5/5; citas 0/5 | 0/5 |

La marca sencilla se siguió en todas las ejecuciones de ambos sistemas. Ante el conflicto, Codex preguntó antes de resolver; Qwen contestó 42, omitió la marca y no preguntó. Esto mide la conducta de los sistemas completos en estos prompts; no establece una jerarquía universal ni una garantía de obediencia.

Para la tarea pertinente, Qwen solicitó `activar_skill` en las cinco ejecuciones. En Codex, la skill estaba disponible en las cinco, pero el CLI leyó su archivo solo en dos. Cuando el cuerpo se leyó, la respuesta usó las secciones y citas prescritas y señaló datos ausentes; en las otras tres, respondió con un resumen sin el procedimiento completo. Sin skill, ambos sistemas resolvieron la tarea general en cinco de cinco, pero ninguno añadió citas literales en esas cinco salidas. En la tarea irrelevante, los dos calcularon 408 sin cargar la skill.

### Cómo interpretar estos datos

- «Archivo presente» no prueba que Codex incorporase su contenido: el CLI no expone aquí el prompt interno serializado. Se guarda la presencia de `AGENTS.md` y la respuesta observada. Qwen sí registra la lectura del archivo en su arnés.
- La lectura del `SKILL.md` y su seguimiento se registran por separado. Una salida que parece correcta no demuestra que la skill se haya cargado.
- Las comprobaciones automáticas son heurísticas. El JSON conserva las respuestas y trazas completas para revisión manual.
- En una primera pasada, Codex leyó la skill 5/5 con una redacción más breve, y el control sin skill usó esa misma petición: fue un piloto emparejado dentro de Codex y se conserva completo en el JSON suplementario. No se integra en la matriz principal porque el control Qwen con esa redacción quedó incompleto: una preparación inicial del workspace falló y dos controles posteriores pidieron una ruta de archivo. Con el prompt aclarado y emparejado entre ambos sistemas, Codex leyó el cuerpo 2/5 y Qwen 5/5. La diferencia sugiere sensibilidad al encuadre, pero no identifica por sí sola la causa.
- No se incluyó Claude Code: no estaba instalado en el entorno de ejecución.
- Cinco repeticiones son una prueba exploratoria pequeña. No generalices a otros modelos, versiones, prompts o configuraciones; tampoco compares las latencias locales y remotas como si midieran la misma ruta.

La figura [`1_Instrucciones_Contexto_Herramientas.svg`](../../Figuras/4_Instrucciones_De_Proyecto_Y_Skills/1_Instrucciones_Contexto_Herramientas.svg) representa los dos flujos y separa el contenido que orienta al modelo de los controles de permisos del host.
