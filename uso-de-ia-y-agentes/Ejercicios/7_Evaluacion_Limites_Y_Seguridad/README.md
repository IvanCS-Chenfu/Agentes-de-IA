# 7.1 — Síntesis reproducible de evidencia

Este ejercicio reúne dos comparaciones ya realizadas en el apartado 6. No llama a modelos ni vuelve a puntuar respuestas. Lee las rúbricas y puntuaciones guardadas, crea un resumen nuevo y registra el SHA-256 de cada archivo de origen para que se pueda detectar si la evidencia cambió.

## Qué compara

- **Contrato y contexto (6.1):** Qwen y Codex, con una muestra por proveedor en contrato completo, contexto incompleto y encargo vago. Cuenta checks booleanos aplicables. El caso vago queda como no puntuable porque no definía formato ni aceptación.
- **Trabajo individual y colaboración (6.5):** tres repeticiones del mismo caso sintético por proveedor. Resume la media de campos correctos sobre seis y cuenta contratos válidos, decisiones `HOLD` correctas y ejecuciones aceptadas.

Las dos tareas tienen métricas y repeticiones distintas; el programa las presenta por separado y no calcula un ganador global. Las tres repeticiones de 6.5 siguen siendo una muestra pequeña de un solo caso. Qwen usa Ollama local y Codex CLI incorpora otro arnés, por lo que tiempos y tokens no se comparan.

## Requisitos y ejecución

Python 3.10 o posterior; solo biblioteca estándar. No requiere Ollama, Codex, red ni credenciales.

Desde la raíz de `repo/`:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/7_Evaluacion_Limites_Y_Seguridad/1_sintetizar_evidencia.py --self-check
python3 uso-de-ia-y-agentes/Ejercicios/7_Evaluacion_Limites_Y_Seguridad/1_sintetizar_evidencia.py
```

`--self-check` prueba el conteo de checks aplicables, el caso no puntuable y la combinación de campos, contrato y decisión sin leer resultados reales. La segunda orden lee:

- `6_Comunicacion_Y_Delegacion_Entre_Agentes/1_resultados_comparacion.json`
- `6_Comunicacion_Y_Delegacion_Entre_Agentes/5_resultados_comparacion.json`

Escribe `1_sintesis_evidencia.json` junto al programa. Si falta un archivo, el JSON no es válido o faltan campos esperados, se detiene con error. No reemplaza ni modifica los registros fuente.

## Lectura de la muestra registrada

En 6.1, Qwen obtuvo 5/6 checks con contrato completo y 3/5 cuando faltaba un dato; Codex obtuvo 6/6 y 5/5. El caso vago no se puntúa.

En 6.5, Qwen individual acertó en promedio 0/6 campos y su condición de dos especialistas 6/6, aunque el contrato de salida no fue válido en las tres repeticiones. Codex individual obtuvo 6/6 y fue aceptado en 3/3; con dos especialistas obtuvo 4/6 en promedio y no pasó el contrato. Esos conteos describen estas ejecuciones, no una tasa general ni una prueba de que una topología sea mejor.

La tabla visual resume los mismos datos:

![Resultados de dos casos distintos, con métricas y límites separados](../../Figuras/7_Evaluacion_Limites_Y_Seguridad/1_Comparacion_Evidencia.svg)
