# Base local: instalación y consulta directa

Este material instala y comprueba una base local formada por Ollama, el modelo Qwen3.5 9B y un cliente mínimo. El cliente envía un único mensaje al servidor local y muestra la respuesta y las métricas de generación disponibles. No mantiene historial, no lee archivos ni ejecuta herramientas.

## Equipo y decisión

La consulta de hardware del apartado 1.1 registró 13 GiB de RAM utilizable y unos 8 GiB disponibles en ese momento, un Ryzen 7 5700U y gráficos AMD integrados cuya aceleración no se pudo confirmar desde la sesión. Ollama detectó una Radeon integrada mediante Vulkan, pero desactivó su uso por defecto; la ejecución comprobada quedó en CPU.

Se eligió `qwen3.5:9b` en cuantización `Q4_K_M`: su archivo publicado ocupa 6,6 GB y Ollama identifica 8,95 mil millones de parámetros. La variante 27B tiene un peso publicado de aproximadamente 17–20 GB, superior a los 13 GiB de RAM del equipo incluso antes de reservar memoria para contexto y runtime. La prueba confirmó que el 9B carga con un contexto solicitado de 4096 tokens. Bajo carga dejó alrededor de 2,4 GiB disponibles y utilizó 2,9 de los 4 GiB de swap; funciona, pero con poco margen, y el rendimiento fue de CPU.

El número de parámetros no basta para describir capacidad o calidad. Estos datos justifican una elección de tamaño que sí arranca en el equipo, pero no garantizan la calidad de sus respuestas. El registro de pesos queda bajo `repo/modelos/almacen/`, excluido de Git.

## Runtime y almacén

En Linux, instala Ollama según su [guía oficial](https://ollama.com/download/linux). En este equipo se dejó la versión `0.40.21` en el directorio de usuario: `~/.local/bin/ollama` enlaza a `~/.local/share/ollama-0.40.21/bin/ollama`. No se instaló un servicio del sistema; el servidor se inicia en una terminal y permanece activo mientras esa terminal siga abierta.

Desde la carpeta del proyecto, en una terminal:

```bash
RUTA_PROYECTO="$PWD"
OLLAMA_MODELS="$RUTA_PROYECTO/repo/modelos/almacen" ollama serve
```

Si Ollama ya está iniciado como servicio, detén ese servicio antes de arrancar la instancia manual para evitar que ambas compitan por el mismo puerto. En otra terminal, descarga y comprueba el modelo:

```bash
OLLAMA_HOST=127.0.0.1:11434 ollama pull qwen3.5:9b
OLLAMA_HOST=127.0.0.1:11434 ollama show qwen3.5:9b
OLLAMA_HOST=127.0.0.1:11434 ollama list
```

`ollama show` permite comprobar arquitectura, parámetros, contexto anunciado, cuantización y licencia; `ollama list` confirma la etiqueta y el espacio ocupado. El contexto anunciado por la ficha no es el que usamos necesariamente en cada petición: el cliente pide 4096 tokens para ajustar la primera comprobación al equipo.

## Cliente mínimo

Con el servidor activo, desde la raíz del proyecto:

```bash
python3 repo/uso-de-ia-y-agentes/Ejercicios/elegir-e-instalar-entorno-local/cliente_minimo.py "Responde exactamente con: MODELO DISPONIBLE"
```

El programa usa la biblioteca estándar de Python y la API local de chat. Imprime el texto de respuesta y, si el servidor los devuelve, los tokens de entrada/salida, tiempo de carga, duración de procesamiento y generación y velocidad de generación. La API puede cambiar las métricas disponibles según la versión.

Para cerrar el servidor manual, vuelve a su terminal y pulsa `Ctrl+C`. Los pesos y manifiestos de `repo/modelos/almacen/` no se versionan; el código y esta guía sí.
