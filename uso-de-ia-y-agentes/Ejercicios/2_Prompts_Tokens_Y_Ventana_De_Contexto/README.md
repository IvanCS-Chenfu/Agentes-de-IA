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

## 2.2 — Tokens y tokenización

### Requisitos

- Python 3.10 o posterior.
- `tokenizers==0.23.3` (incluido en `2_requirements.txt`).
- Ollama activo y `qwen3.5:9b` disponible.
- Para contar la entrada directa de GPT-6 Luna: una variable `OPENAI_API_KEY` válida. El endpoint de conteo no genera respuesta y OpenAI indica que es gratuito y no consume cuota de inferencia.
- Codex CLI es opcional; solo se ejecuta si se añade `--with-codex`.
- Acceso a Hugging Face la primera vez para descargar `tokenizer.json` (unos 13 MB); el script verifica su SHA-256 y lo guarda en la caché del usuario.

### Preparación y ejecución

Desde la carpeta raíz `repo/`, crea un entorno e instala la dependencia:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/2_requirements.txt
```

Con Ollama disponible, ejecuta:

```bash
python uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/2_visualizar_tokens.py
```

El script calienta Ollama antes de medir, pero excluye ese calentamiento de los cinco ejemplos. Guarda el texto, las piezas e IDs de Qwen, métricas de la API de Ollama y, si se activan, los conteos de la API directa de OpenAI y el uso de Codex en `2_resultados_tokenizacion.json`. Para comparar las entradas directas de ambas APIs o añadir la referencia auxiliar de Codex:

```bash
python uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/2_visualizar_tokens.py --with-openai-count
python uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/2_visualizar_tokens.py --with-codex
python uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/2_visualizar_tokens.py --output /tmp/tokens.json
```

`--with-openai-count` envía los cinco textos al endpoint `POST /v1/responses/input_tokens` de forma directa, sin instrucciones, herramientas, historial ni generación de respuestas. Requiere `OPENAI_API_KEY`; el script nunca guarda ni imprime su valor. Para que `OPENAI_API_KEY` llegue al proceso, expórtala en la terminal que ejecutará Python. La documentación de OpenAI indica que el conteo es gratuito y no consume cuota normal de inferencia.

`--with-codex` es una medición auxiliar distinta: ejecuta cinco turnos y usa la cuota o facturación aplicable, además de incluir el arnés de Codex. No hace falta para comparar los conteos de las dos APIs. Los ejemplos son sintéticos. Las peticiones locales de Ollama usan temperatura 0, semilla 42, `num_ctx=4096` y una salida de un token; no se evalúa calidad de respuestas.

### Qué mide cada número

- **Tokenizer Qwen:** piezas del texto literal aislado, sin añadir tokens especiales (`add_special_tokens=False`). El tokenizer JSON oficial queda fijado por SHA-256.
- **Ollama `prompt_eval_count`:** tokens de la petición completa procesada por el modelo; incluye el formato de chat y los marcadores que intervengan en esa petición. No es el conteo del texto literal aislado.
- **API GPT-6 Luna `input_tokens`:** conteo directo de la entrada de la Responses API, incluido su formato de mensaje. El cuerpo contiene solo el texto de muestra, sin instrucciones, herramientas ni historial. Se usa el endpoint gratuito de conteo; no se llama a generación.
- **Codex `input_tokens`:** dato opcional de contexto, no parte de la comparación principal. Cuenta el turno completo de Codex, con su arnés e instrucciones; `cached_input_tokens` detalla la parte en caché según la métrica del turno.

El script registra tiempos de pared y métricas de Ollama para inspección, pero una sola pasada en este equipo no constituye un benchmark. Para una repetición más controlada, conserva versión, modelo, hardware, contexto y configuración junto al JSON.
