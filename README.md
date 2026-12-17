# Agentes de IA — materiales prácticos

Este repositorio reúne los recursos prácticos de los dos temas de la [wiki](https://github.com/IvanCS-Chenfu/Agentes-de-IA/wiki). En la primera versión, las explicaciones teóricas están en la wiki; los ejercicios, figuras y vídeos completos se añadirán después de aceptar su texto, subapartado por subapartado.

## Estructura

- `fundamentos-y-entrenamiento-de-modelos-de-ia/`: carpetas por apartado para ejercicios y figuras del tema 1. El desarrollo práctico de este tema queda pendiente mientras se empieza por el tema 2.
- `uso-de-ia-y-agentes/`: carpetas por apartado para los arneses de programación, tareas cotidianas, pruebas y figuras del tema 2.
- `modelos/`: documentación y almacén local compartido. Los arneses invocarán el modelo aprobado por la API del runtime local.

Dentro de `Ejercicios/` y `Figuras/` hay una carpeta numerada por apartado, con el formato `<número>_<Nombre_Del_Apartado>`. Los archivos vinculados a un subapartado empiezan por su número final; por ejemplo, los dos recursos del 1.3 se llaman `3_cliente_minimo.py` y `3_hablar_con_qwen.sh`.

El apartado 1.5 incluye `5_cliente_api_ollama.py`, que consulta la API nativa de Ollama y compara respuesta completa, streaming y dos clientes simultáneos. Su guía de uso está en la carpeta de ejercicios del apartado 1.

El apartado 1.6 incluye `6_comparar_paralelismo.py`, que compara peticiones secuenciales y concurrentes con el límite `OLLAMA_NUM_PARALLEL` configurado en 1 o 2. La guía registra latencia, rendimiento agregado, memoria y límites de la medición.

El apartado 2.1 incluye `1_comparar_prompts.py`: reutiliza dos prompts en Qwen vía Ollama y GPT-6 Luna vía Codex CLI, guarda las cuatro respuestas y documenta el canal de entrada y los límites de la comparación.

El apartado 2.2 incluye `2_visualizar_tokens.py`: visualiza piezas e IDs del tokenizer oficial de Qwen3.5 y compara esos datos con el conteo directo de entrada de GPT-6 Luna y `prompt_eval_count` de Ollama; Codex queda como referencia separada por su arnés.

El apartado 2.3 incluye `3_comparar_contexto.py` y un documento sintético: compara Qwen con y sin el texto de un archivo y Codex leyendo ese archivo desde un workspace temporal; registra respuestas, tokens y evidencia de lectura.

Los pesos del modelo no se guardan en Git. Consulta [modelos locales](modelos/README.md) para el candidato y la configuración pendiente.

## Flujo previsto

1. Revisa y acepta la primera versión de la wiki.
2. Empieza por los recursos de **Uso de IA y agentes** y decide el diseño de cada código antes de implementarlo.
3. Usa el mismo modelo local en los arneses pertinentes; añade herramientas a cada uno solo cuando el apartado las necesite.
4. Valida código y recursos antes de integrarlos y publicarlos.

El apartado 2.4 incluye `4_medicion_compactacion_cache.py`: compara un historial creciente, el efecto de posición, una repetición con caché observable y una compactación generada por el modelo.

El apartado 2.5 incluye `5_comparar_generacion_json.py`: contrasta JSON pedido en el prompt, formato JSON y esquema restringido, y valida la sintaxis, estructura y significado de cada respuesta.

El apartado 2.6 incluye `6_comparar_vision.py`: envía la misma imagen sintética y pregunta a Qwen mediante la API de Ollama y a GPT-6 Luna mediante Codex CLI. Conserva respuestas, hashes, tiempos y evaluación manual en JSON; la guía explica la ruta de entrada de cada cliente y los límites de comparación.

El apartado 2.7 incluye `7_comparar_compute.py`, un conjunto fijo de ocho problemas y sus resultados. Compara una respuesta con la mayoría estricta de tres candidatas, por separado en Ollama y Codex CLI; registra aciertos, llamadas, tokens y latencia sin usar la clave para seleccionar respuestas.

El subapartado 3.3 amplía `2_agente_qwen.py` con `--enable-write`: Qwen propone archivos, el arnés muestra el diff y solicita permisos separados para inspeccionar y guardar. Se compara `3_suma.py` con una propuesta equivalente de GPT-6 Luna en `3_suma_codex.py`; ambos quedan sin ejecutar hasta el 3.4.
El subapartado 3.2 añade `2_agente_qwen.py`: un bucle Qwen/Ollama que valida tool calls y pide aprobación antes de leer archivos confinados a su carpeta. La guía y `2_resultados_agente_qwen.json` documentan el self-check simulado y una ejecución real autorizada.

El subapartado 4.1 incluye `1_comparar_instrucciones.py`: compara una regla de proyecto en Qwen/Ollama y Codex CLI, con y sin archivo de instrucciones y ante una petición en conflicto. La carpeta del ejercicio conserva la guía y respuestas/métricas sintéticas; la carpeta de figuras incluye un diagrama que separa instrucciones, contexto, herramientas y permisos.

El apartado 4.2 incluye la skill de demostración `2-ficha-reunion/SKILL.md` y una nota sintética para ilustrar un procedimiento reutilizable y verificable. El 4.5 compara su selección y seguimiento por Codex y por el arnés Qwen, con la misma tarea y un control sin skill.


El apartado 4.3 amplía el arnés Qwen para que su mensaje fijo explique cómo interpretar `COMPORTAMIENTO.md` y pida aclarar las contradicciones. El archivo de ejemplo mantiene solo la norma de la marca. `3_comparar_comportamiento.py` repite las tres condiciones cinco veces y guarda las 15 trazas en `3_resultados_comportamiento_repeticiones_intro_arnes.json`: Qwen añadió la marca 5/5, pero no preguntó ante el conflicto (0/5). Se conservan aparte las pruebas anteriores, con prompts y ubicación de instrucciones distintos.

El apartado 4.4 amplía `2_agente_qwen.py` con descubrimiento progresivo de skills en `3_2_Arnés/skills/`: anuncia metadatos, carga `SKILL.md` solo mediante `activar_skill` y permite leer referencias de texto mediante una herramienta limitada. `--self-check` prueba el flujo con dobles y archivos temporales; el 4.5 mide además cuándo Qwen real activa la skill y qué instrucciones sigue.

El apartado 4.5 incluye `5_evaluar_instrucciones_y_skills.py` y `5_resultados_comparacion.json`: una matriz de 60 llamadas independientes, cinco repeticiones por condición y agente, con respuestas y trazas. La Wiki describe los resultados y sus límites; la figura del apartado 4 muestra juntos el flujo de instrucciones persistentes y la carga progresiva de una skill.

El apartado 5.1 incluye `1_probar_herramienta_api_local.py`, datos sintéticos y una ejecución guardada: compara Qwen directo con Qwen que solicita una función Python; esa función valida permiso y argumento y hace un `GET` autenticado a una API local. El token de demostración se genera en memoria y no se conserva. La Wiki y el README del ejercicio distinguen explícitamente solicitud del modelo, ejecución del arnés y llamada HTTP.

El apartado 5.2 incluye `2_servidor_mcp_articulos.py` y `2_comparar_mcp.py`: el primero publica una herramienta MCP de solo lectura y el segundo conecta un cliente propio a Qwen mediante STDIO, convierte el esquema descubierto al formato de Ollama y registra llamada y resultado. `2_resultados_mcp.json` conserva la comparación Qwen directo/con MCP y una ejecución separada de Codex CLI con el mismo servidor. La figura 2 representa los roles, los mensajes, el resultado y la frontera de permisos.

El apartado 6.1 incluye `1_probar_contrato.py`, tres encargos sintéticos y sus trazas: contrato y contexto completos, un campo ausente y una petición deliberadamente vaga. La guía y la figura explican qué transmite el coordinador y qué valida al recibir la respuesta. El 6.2 añade `2_simular_topologias.py` y trazas deterministas para coordinador-especialista, *handoff* y revisión entre pares; el programa registra mensajes, propietario del control, autor final y desacuerdos sin llamar a un modelo. El 6.3 compara espera secuencial, trabajo local mientras B sigue en segundo plano y dos peticiones concurrentes a Ollama; `3_resultados_ejecucion.json` conserva tiempos, estados, respuestas y el solapamiento observado. El 6.4 contrasta cuatro variantes de arnés y canal: dentro del mismo proceso o por HTTP local, pasando JSON o una referencia a artefacto. `4_resultados_canales.json` muestra las respuestas equivalentes, los errores rechazados y qué estado sobrevive al reinicio del trabajador.
