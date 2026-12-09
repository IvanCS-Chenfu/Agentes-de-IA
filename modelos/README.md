# Modelos locales

Esta carpeta documenta los modelos usados por las prácticas. El diseño acordado usa **una copia local compartida**: cada arnés de `../uso-de-ia-y-agentes/Ejercicios/` puede llamar al mismo modelo mediante la API local del runtime. Los ejercicios no llevan copias de los pesos.

## Almacén local de pesos

`almacen/` es el destino previsto para el almacén de modelos de Ollama. Los pesos se descargarán cuando se apruebe el diseño práctico del subapartado de instalación del agente local. No se incluyen en Git: ocupan varios gigabytes, dependen de la versión elegida y deben descargarse desde el origen del modelo.

Ollama permite seleccionar otra ruta de almacén mediante `OLLAMA_MODELS`. En Linux, el usuario del servicio necesita permisos de lectura y escritura sobre esa ruta. Antes de configurarla en este equipo se comprobarán el modo de instalación y la propiedad efectiva del directorio.

## Modelo candidato

La investigación inicial identificó **Qwen3.5 4B** como candidato para la práctica local por su tamaño publicado de aproximadamente 3,3–4,0 GB en la biblioteca de Ollama y por la documentación de uso con herramientas y agentes. La elección final, la etiqueta exacta, la cuantización, el runtime y el presupuesto de contexto se confirmarán en el apartado práctico correspondiente. En este portátil la ejecución por CPU debe contemplarse; la aceleración de la GPU integrada no se da por supuesta.

Fuentes iniciales: [biblioteca de Qwen3.5 en Ollama](https://ollama.com/library/qwen3.5), [ficha oficial de Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B), [almacenamiento de modelos de Ollama](https://github.com/ollama/ollama/blob/main/docs/faq.mdx#where-are-models-stored) y [API local](https://github.com/ollama/ollama/blob/main/docs/api/introduction.mdx).

> TODO — Práctica de instalación: configurar Ollama con `OLLAMA_MODELS` apuntando a `repo/modelos/almacen`, descargar la versión aprobada, comprobar su huella/identidad y medir memoria, velocidad y contexto efectivo. Documentar cómo repetir la instalación y cómo retirar el modelo.
