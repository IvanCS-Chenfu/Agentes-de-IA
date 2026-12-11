# Base local: instalación y consulta de Qwen

Este material ofrece dos formas de usar Ollama con Qwen3.5 9B:

| Archivo | Uso |
|---|---|
| `3_hablar_con_qwen.sh` | Prepara el servidor local si hace falta y abre una conversación interactiva. |
| `3_cliente_minimo.py` | Envía un solo prompt a la API local y muestra la respuesta y las métricas disponibles. |

## Requisitos

- Linux con Bash, una terminal interactiva y Git.
- Ollama instalado. El script comprueba que exista el comando, pero no instala programas del sistema. Consulta la [guía de instalación de Ollama](https://ollama.com/download/linux).
- Internet y unos 6,6 GB libres para descargar Qwen3.5 9B la primera vez. El script pregunta antes de iniciar esa descarga.
- Para ejecutar el cliente Python, Python 3.8 o posterior; solo utiliza su biblioteca estándar.

Los datos de hardware, la elección de `qwen3.5:9b` en cuantización `Q4_K_M` y las limitaciones de rendimiento medidas en este equipo se explican en el apartado 1.3 de la wiki. El tamaño indicado es el del artefacto observado para esta etiqueta y puede variar si cambia su publicación.

## Equipo de referencia y elección del modelo

La prueba se hizo en un Ryzen 7 5700U con 13 GiB de RAM y gráficos AMD integrados. En esa sesión Ollama ejecutó el modelo en CPU; la aceleración de GPU no quedó habilitada. Se eligió `qwen3.5:9b` en cuantización `Q4_K_M`: el artefacto observado ocupa 6,6 GB. La variante 27B publicada ocupa aproximadamente 17–20 GB, por encima de la RAM física del equipo incluso antes de reservar memoria para el contexto y el runtime.

La elección permite probar una configuración que sí carga, pero no garantiza calidad ni velocidad. En la prueba local, la carga dejó 2,4 GiB disponibles y usó 2,9 GiB de swap; las respuestas fueron lentas en CPU. El detalle de las mediciones y sus límites está en la wiki y describe ese equipo concreto.

## Conversación interactiva

Clona el repositorio publicado y entra en su raíz:

```bash
git clone https://github.com/IvanCS-Chenfu/Agentes-de-IA.git
cd Agentes-de-IA
```

Después ejecuta:

```bash
./uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/3_hablar_con_qwen.sh
```

El script comprueba Ollama y la etiqueta del modelo. Si no hay servidor activo, inicia `ollama serve` y guarda los modelos nuevos en `modelos/almacen/`. Si Qwen no está descargado, pregunta antes de ejecutar `ollama pull qwen3.5:9b`. Después llama a `ollama run qwen3.5:9b`, que abre el prompt `>>>`; escribe mensajes y pulsa Enter. Escribe `/bye` para salir.

Si el script inició el servidor, lo cierra al salir de la conversación. Si ya había un servidor activo, lo reutiliza y no lo detiene; en ese caso, los modelos están en el almacén que configuró ese servidor, que podría no ser el del repositorio.

## Consulta de un solo mensaje

El cliente Python presupone que Ollama está instalado, el servidor está activo y Qwen ya está descargado. Para iniciar manualmente el servidor usando el almacén del repositorio, abre una terminal desde la raíz del clon:

```bash
OLLAMA_MODELS="$PWD/modelos/almacen" ollama serve
```

En otra terminal, ejecuta el cliente con un prompt obligatorio entre comillas:

```bash
python3 uso-de-ia-y-agentes/Ejercicios/1_Elegir_Instalar_Entorno_Local/3_cliente_minimo.py "Responde exactamente con: MODELO DISPONIBLE"
```

El programa hace una sola petición; no abre una sesión interactiva ni conserva el historial entre ejecuciones. Muestra el texto generado y, cuando Ollama los devuelve, los tokens y tiempos de carga, evaluación del prompt y generación. El cliente no descarga modelos ni inicia el servidor.

Para descargar el modelo manualmente en ese servidor, ejecuta en otra terminal:

```bash
OLLAMA_HOST=127.0.0.1:11434 ollama pull qwen3.5:9b
OLLAMA_HOST=127.0.0.1:11434 ollama show qwen3.5:9b
OLLAMA_HOST=127.0.0.1:11434 ollama list
```

El directorio `modelos/almacen/` contiene pesos descargados y está excluido de Git; cada persona los obtiene en su propio equipo. Para cerrar un servidor iniciado manualmente, vuelve a su terminal y pulsa `Ctrl+C`.

En el workspace educativo de este proyecto, los mismos recursos están bajo `repo/`; desde la raíz de ese workspace, añade ese prefijo a las rutas de ejecución y a `OLLAMA_MODELS`.
