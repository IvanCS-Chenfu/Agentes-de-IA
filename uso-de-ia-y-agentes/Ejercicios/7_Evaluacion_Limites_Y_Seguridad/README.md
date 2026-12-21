# 7.1 — Síntesis reproducible de evidencia

Este ejercicio reúne dos comparaciones ya realizadas en el apartado 6. No llama a modelos ni vuelve a puntuar respuestas. Lee las rúbricas y puntuaciones guardadas, crea un resumen nuevo y registra el SHA-256 de cada archivo de origen para que se pueda detectar si la evidencia cambió.

## Qué compara

- **Contrato y contexto (6.1):** Qwen y Codex, con una muestra por proveedor en contrato completo, contexto incompleto y encargo vago. Cuenta checks booleanos aplicables. El caso vago queda como no puntuable porque no definía formato ni aceptación.
- **Comparación principal (6.5):** tres condiciones sobre el mismo caso y la misma rúbrica, con tres repeticiones cada una: Qwen local individual, Qwen coordinado localmente mediante dos especialistas y una regla Python, y Codex CLI individual. Resume campos correctos, contratos válidos y ejecuciones aceptadas. El resultado adicional de Codex en equipo queda como contexto, fuera de las tres condiciones principales.

La comparación principal mantiene caso, evidencia y rúbrica, pero las condiciones no cambian una sola variable: la condición coordinada reparte roles y entradas y hace más llamadas; Codex cambia también modelo, runtime y arnés. Por eso se puede describir la diferencia observada, pero no atribuirla a una única capa. 6.1 se presenta por separado y no se mezclan sus checks con los scores de 6.5. Las tres repeticiones de 6.5 siguen siendo una muestra pequeña de un caso; no se calcula un ganador global ni se comparan tiempos o tokens entre Ollama local y Codex CLI.

## Requisitos y ejecución

Python 3.10 o posterior; solo biblioteca estándar. No requiere Ollama, Codex, red ni credenciales.

Desde la raíz de `repo/`:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/7_Evaluacion_Limites_Y_Seguridad/1_sintetizar_evidencia.py --self-check
python3 uso-de-ia-y-agentes/Ejercicios/7_Evaluacion_Limites_Y_Seguridad/1_sintetizar_evidencia.py
```

`--self-check` prueba el conteo de checks aplicables, el caso no puntuable, la combinación de campos/contrato/decisión y que las tres condiciones principales tengan el mismo número de repeticiones y denominador, sin leer resultados reales. La segunda orden lee:

- `6_Comunicacion_Y_Delegacion_Entre_Agentes/1_resultados_comparacion.json`
- `6_Comunicacion_Y_Delegacion_Entre_Agentes/5_resultados_comparacion.json`

Escribe `1_sintesis_evidencia.json` junto al programa. Si falta un archivo, el JSON no es válido o faltan campos esperados, se detiene con error. No reemplaza ni modifica los registros fuente.

## Lectura de la muestra registrada

En 6.1, Qwen obtuvo 5/6 checks con contrato completo y 3/5 cuando faltaba un dato; Codex obtuvo 6/6 y 5/5. El caso vago no se puntúa.

En la comparación principal de 6.5, Qwen individual acertó en promedio 0/6 campos; Qwen coordinado con dos especialistas, 6/6 pero sin contrato válido en 3/3; Codex individual, 6/6 con contrato válido y aceptación en 3/3. Codex en equipo obtuvo 4/6 y no pasó el contrato, pero queda como resultado suplementario. Estos conteos describen las ejecuciones guardadas, no una tasa general ni una prueba de que una topología sea mejor.

La tabla visual resume los mismos datos:

![Resultados de dos casos distintos, con métricas y límites separados](../../Figuras/7_Evaluacion_Limites_Y_Seguridad/1_Comparacion_Evidencia.svg)
