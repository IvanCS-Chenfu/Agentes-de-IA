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
- Para medir también Codex: Codex CLI instalado, autenticado y con acceso a `gpt-6-luna`. Se puede omitir con `--without-codex`.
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

El script calienta Ollama antes de medir, pero excluye ese calentamiento de los cinco ejemplos. Guarda el texto, las piezas e IDs de Qwen, métricas de la API de Ollama y, si está activado, el uso del turno Codex en `2_resultados_tokenizacion.json`. Para omitir Codex o elegir otro archivo de salida:

```bash
python uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/2_visualizar_tokens.py --without-codex
python uso-de-ia-y-agentes/Ejercicios/2_Prompts_Tokens_Y_Ventana_De_Contexto/2_visualizar_tokens.py --output /tmp/tokens.json
```

Los ejemplos son sintéticos. Las llamadas a Codex usan el modelo configurado y consumen su cuota o facturación aplicable; cada ejecución completa lanza cinco turnos. Las peticiones locales de Ollama usan temperatura 0, semilla 42, `num_ctx=4096` y una salida de un token para obtener métricas de entrada sin convertir la prueba en una comparación de calidad.

### Qué mide cada número

- **Tokenizer Qwen:** piezas del texto literal aislado, sin añadir tokens especiales (`add_special_tokens=False`). El tokenizer JSON oficial queda fijado por SHA-256.
- **Ollama `prompt_eval_count`:** tokens de la petición completa procesada por el modelo; incluye el formato de chat y los marcadores que intervengan en esa petición. No es el conteo del texto literal aislado.
- **Codex `input_tokens`:** uso de entrada de todo el turno de Codex, con su arnés, instrucciones y contexto. No es el conteo del texto de muestra. `cached_input_tokens` indica la parte contabilizada como entrada en caché, según la métrica del turno.

El script registra tiempos de pared y métricas de Ollama para inspección, pero una sola pasada en este equipo no constituye un benchmark. Para una repetición más controlada, conserva versión, modelo, hardware, contexto y configuración junto al JSON.
