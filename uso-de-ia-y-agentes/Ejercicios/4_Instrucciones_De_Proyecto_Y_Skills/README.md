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
