# ADR-0001: Herramientas de calidad y separación de dependencias del backend

- **Fecha:** 2026-12-16
- **Estado:** aceptada
- **Responsable:** Equipo SpeechKids AI

## Contexto

La auditoría de la Fase 0 pidió añadir lint, comprobación de formato y auditoría de dependencias al backend, además de separar las dependencias de ejecución de las de desarrollo. Las reglas del proyecto exigen documentar cualquier dependencia nueva en `docs/decisiones/`.

## Decisión

- `backend/requirements.txt` contiene solo dependencias de ejecución: FastAPI, Uvicorn y pydantic-settings.
- `backend/requirements-dev.txt` incluye `-r requirements.txt` y las dependencias de desarrollo y pruebas: `pytest`, `httpx2`, `ruff` y `pip-audit`, todas con versión fijada.
- La CI instala `requirements-dev.txt` y ejecuta `ruff check`, `ruff format --check`, `pytest` y `pip-audit`.
- `pip-audit` audita el entorno instalado, de modo que cubre tanto las dependencias de ejecución como las de desarrollo.
- La CI actualiza `pip` antes de instalar las dependencias para que la auditoría se realice con una versión parcheada del gestor de paquetes.

## Alternativas consideradas

- Mantener todas las dependencias en `requirements.txt`: mezcla herramientas de desarrollo con el entorno de ejecución y amplía la superficie de ataque en producción.
- Usar otras herramientas de lint, formato o auditoría: `ruff` cubre lint y formato con una sola dependencia y `pip-audit` audita específicamente paquetes de Python.

## Consecuencias

- El entorno de desarrollo se instala con `requirements-dev.txt`; el de ejecución, con `requirements.txt`.
- Las nuevas herramientas quedan fijadas y verificadas en cada `push` y `pull_request`.
- `pip-audit` requiere acceso a la fuente de avisos de vulnerabilidades durante la CI.

## Dudas abiertas

Ninguna.
