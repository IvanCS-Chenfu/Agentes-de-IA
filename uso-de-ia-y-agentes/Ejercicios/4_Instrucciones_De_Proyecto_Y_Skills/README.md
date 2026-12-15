# Apartado 4 — Instrucciones de proyecto y skills

## Material exploratorio previo — instrucciones de proyecto

> [!NOTE]
> Este script conserva una exploración hecha antes de reorganizar el apartado 4. No es la evaluación comparativa final. En la condición titulada «con instrucción», la petición del usuario también pedía texto plano, en conflicto con la regla JSON; además, se hizo una ejecución por condición. Por eso estos resultados no demuestran que Qwen ignore de forma general las instrucciones del proyecto. La evaluación nueva se diseñará y documentará en el subapartado 4.5.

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

Este subapartado presenta el paquete y su formato. La prueba de comportamiento de la skill en Codex y en el arnés de Qwen se reserva para el 4.5, después de que este último implemente el descubrimiento y la carga de skills en el 4.4.

Para incorporarla a un proyecto Codex, colócala bajo `.agents/skills/`; para Claude Code, bajo `.claude/skills/`. En ambos casos conserva el directorio de la skill junto a su `SKILL.md`. Las rutas de instalación no forman parte del paquete de demostración porque el ejercicio debe poder inspeccionarse sin modificar la configuración personal del lector.
