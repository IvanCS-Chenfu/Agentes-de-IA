# Guion de vídeo — 7.3

**Objetivo:** mostrar cómo una misma tarea de lectura se inicia manualmente y por un disparador programado, cómo el host recoge su resultado y cómo un hook detiene un commit con un artefacto inválido.

**Duración orientativa:** 2–3 minutos.

1. Mostrar el registro ficticio y las dos claves que se deben recuperar. No mostrar credenciales, `CODEX_HOME` ni datos personales.
2. Ejecutar `3_ejecutar_agente_automatizado.py --mode manual`; enseñar el JSON resultante, el código de salida, la traza JSONL y el workspace temporal inalterado.
3. Ejecutar `--mode scheduled --delay-seconds 1`; enseñar que el mismo runner se inicia por el evento programado y vuelve a validar el resultado.
4. Ejecutar `--self-check`; mostrar que el hook permite el artefacto correcto y aborta el commit del incorrecto.
5. Abrir la pipeline de GitHub Actions y señalar el disparador manual, permisos `contents: read`, perfil `:read-only`, timeout, concurrencia, secreto requerido y artefacto. No iniciar la ejecución remota durante la grabación si el secreto no está configurado.
6. Cerrar mostrando el punto de parada: Codex entrega un resultado para revisión; no hay una acción de despliegue.

**Criterio de aceptación:** se ve el resultado de ambas rutas locales, el workspace permanece intacto y el hook bloquea el artefacto inválido. El diagrama y la pipeline deben coincidir con lo mostrado.
