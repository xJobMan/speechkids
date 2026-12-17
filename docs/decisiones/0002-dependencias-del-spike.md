# ADR-0002: Dependencias aisladas para el spike de grabación

- **Fecha:** 2026-12-16
- **Estado:** aceptada
- **Responsable:** Equipo SpeechKids AI

## Contexto

Antes de fijar el motor de reconocimiento de voz se realizará un experimento comparativo con grabaciones etiquetadas de adultos que simulan errores de pronunciación. Las grabaciones son datos personales y deben permanecer solo en local. La herramienta de grabación no forma parte de la aplicación backend/frontend y no debe contaminar sus dependencias de ejecución.

## Decisión

- El spike vive aislado en `spike/`, sin modificar `backend/` ni `frontend/`.
- `spike/requirements.txt` contiene únicamente las dependencias necesarias para grabar, con versiones fijadas: `sounddevice==0.5.6`, `soundfile==0.14.0` y `numpy==2.5.5`.
- Las dependencias de calidad (`pytest`, `ruff`, `pip-audit`) no se duplican en el spike: la CI reutiliza `backend/requirements-dev.txt` para ejecutar lint, formato, pruebas y auditoría sobre `spike/`.
- `record.py` importa `sounddevice`, `soundfile` y `numpy` de forma diferida dentro de las funciones de audio, de modo que las pruebas unitarias de lógica no necesiten micrófono ni esas dependencias.
- Las grabaciones y el manifest generado se guardan en `spike/data/`, que está ignorado por Git y nunca se versiona.

## Alternativas consideradas

- Añadir las librerías de grabación a `backend/requirements.txt`: mezcla herramientas de experimentación con el entorno de ejecución de la aplicación.
- Usar un grabador web: el experimento necesita control preciso de nombres, reanudación y plan por consola, y un script local aislado es más sencillo de reproducir.
- Incluir el motor de reconocimiento en esta fase: todavía no se ha decidido el motor; se añadirá cuando el experimento lo justifique.

## Consecuencias

- El entorno del spike se instala por separado y solo requiere tres dependencias fijadas.
- En Linux, `sounddevice` necesita la librería del sistema PortAudio para grabar; se documenta en `spike/README.md`.
- Los datos personales quedan fuera del repositorio y no se pueden recuperar desde Git.

## Dudas abiertas

Ninguna.
