# Apartado 2 — Prompts, tokens y ventana de contexto

Recursos prácticos de los subapartados 2.1–2.3. El ejercicio de **2.1** compara dos formulaciones de una misma tarea ficticia en dos entornos: Qwen3.5 9B mediante la API local de Ollama y GPT-6 Luna mediante Codex CLI. Cada texto de prompt se reutiliza literalmente en ambos.

## 2.1 — Comparación de prompts

### Requisitos

- Python 3.10 o posterior (solo biblioteca estándar).
- Ollama activo y `qwen3.5:9b` disponible. Si los pesos están en el almacén del repositorio, inicia Ollama con:

  ```bash
  OLLAMA_MODELS="$PWD/modelos/almacen" ollama serve
  ```

  Ejecuta ese comando desde `repo/` si has clonado el repositorio de recursos. En otra instalación, inicia Ollama como indique su configuración.
- Codex CLI instalado, autenticado y con acceso al modelo `gpt-6-luna`.
- Conectividad al servicio de Codex. El script no solicita ni guarda una API key propia.

### Ejecución

Desde la carpeta raíz `repo/`:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/1_comparar_prompts.py
```

La prueba calienta Qwen fuera de la tabla y realiza cuatro ejecuciones: prompt inicial y mejorado en Ollama; después, ambos prompts en Codex. Guarda los textos, respuestas y metadatos en `1_resultados_comparacion.json`. Para elegir otro destino:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/1_comparar_prompts.py --output /tmp/resultados.json
```

El script no descarga modelos, no envía datos reales y no modifica archivos del proyecto. Ollama recibe en cada llamada un solo mensaje `user`, sin historial ni mensaje `system`. Codex recibe el texto completo por `stdin` como prompt de esa ejecución; trabaja desde una carpeta temporal con sandbox de solo lectura y sesión efímera. Se fija `reasoning_effort=none`.

### Rúbrica manual común

Puntúa cada respuesta con 0, 1 o 2 en factualidad, cobertura del acuerdo y sus datos, tratamiento de incertidumbre y trazabilidad a los IDs `[N1]`–`[N6]`. La puntuación no la produce el propio modelo. Conserva los cuatro textos para poder revisar y repetir el juicio.

### Límite de interpretación

El contraste entre prompt inicial y mejorado dentro de cada entorno muestra qué cambia en esta tarea concreta. La comparación entre Qwen directo y Codex no aísla solo el modelo: Codex añade un arnés e instrucciones propias y Ollama serializa los mensajes con la plantilla de Qwen. Las latencias tampoco son comparables entre ambos caminos.
