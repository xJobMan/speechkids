# Reglas para el desarrollo de SpeechKids AI

## Flujo de trabajo

- Haz commits pequeños y con mensajes convencionales (`feat:`, `fix:`, `docs:`, `test:`, `chore:`, `ci:`, etc.).
- Trabaja con una rama por fase; no desarrolles fases distintas en la misma rama.
- No hardcodees secretos, URLs, credenciales ni configuración: usa variables de entorno y archivos de ejemplo.
- No inventes funcionalidades fuera de `docs/SPEC.md`.
- Ante una ambigüedad, escribe la pregunta en el informe en lugar de asumir una decisión.
- Nunca commitees audios, datos personales ni datos de menores.
- No añadas dependencias sin una nota en `docs/decisiones/`.
- Ejecuta lint y tests antes de reportar.

## Definición de «hecho»

Una tarea está hecha cuando:

- La CI está en verde (pruebas, lint, build y auditorías aplicables).
- Se entrega el informe completo con el formato indicado.

## Formato de informe

- Qué hiciste por tarea.
- Archivos modificados.
- Comandos exactos para verificar.
- Salida pegada de pruebas, lint, build y auditorías.
- Decisiones y dudas abiertas.
- Qué NO hiciste y por qué.
