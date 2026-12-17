# SpeechKids AI

Aplicación web de apoyo a la terapia del habla infantil. Este repositorio contiene los cimientos del proyecto: backend FastAPI con `GET /health`, frontend React + Vite con una pantalla inicial y configuración de calidad continua.

Consulta la especificación funcional en [`docs/SPEC.md`](docs/SPEC.md).

## Estructura

```text
speechkids/
├─ backend/          # FastAPI, configuración y pruebas
├─ frontend/         # React + Vite, ESLint
├─ docs/             # Especificación y notas de decisión
├─ .github/          # Integración continua
└─ README.md, AGENTS.md, .gitignore, .gitattributes
```

## Requisitos

- Python 3.13 (o compatible con las versiones fijadas en `backend/requirements.txt`)
- Node.js `^20.19.0` o `>=22.12.0`
- npm

## Backend

```bash
cd backend

# Linux / macOS
python -m venv .venv
source .venv/bin/activate

# Windows (Git Bash)
py -3.13 -m venv .venv
source .venv/Scripts/activate

# Windows (PowerShell)
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1

python -m pip install -r requirements-dev.txt
cp .env.example .env             # Windows CMD: copy .env.example .env
```

`requirements.txt` contiene solo las dependencias de ejecución (FastAPI, Uvicorn y pydantic-settings). Para desarrollo, pruebas, lint y auditoría se usa `requirements-dev.txt`, que incluye las dependencias de ejecución más `pytest`, `httpx2`, `ruff` y `pip-audit`.

Variables de entorno del backend (archivo `backend/.env`):

| Variable | Descripción | Ejemplo |
|---|---|---|
| `APP_NAME` | Nombre mostrado por la API | `SpeechKids AI` |
| `APP_ENV` | Entorno de ejecución | `development` |
| `CORS_ORIGINS` | Orígenes permitidos: lista JSON o valores separados por comas | `["http://localhost:5173"]` o `http://localhost:5173,http://localhost:3000` |

`CORS_ORIGINS` admite ambos formatos. Los únicos métodos permitidos son `GET`, `POST`, `DELETE` y `OPTIONS`, y las únicas cabeceras permitidas son `Authorization` y `Content-Type`. No se admite el comodín `*`.

Ejecutar el servidor:

```bash
uvicorn app.main:app --reload
```

Comprobar el endpoint de salud:

```bash
curl http://localhost:8000/health
# {"status":"ok"}
```

Ejecutar pruebas, lint, formato y auditoría de dependencias:

```bash
pytest
ruff check
ruff format --check
pip-audit
```

## Frontend

```bash
cd frontend
npm ci
cp .env.example .env             # Windows CMD: copy .env.example .env
```

Variable de entorno del frontend (archivo `frontend/.env`):

| Variable | Descripción | Ejemplo |
|---|---|---|
| `VITE_API_URL` | URL base del backend, leída por Vite | `http://localhost:8000` |

Ejecutar en desarrollo:

```bash
npm run dev
```

La pantalla inicial muestra únicamente el título «SpeechKids AI».

Ejecutar ESLint, compilar y auditar dependencias:

```bash
npm run lint
npm run build
npm audit --audit-level=high
```

`VITE_API_URL` es obligatoria: `npm run build` falla con un mensaje claro si no está definida en el entorno o en `frontend/.env`. La aplicación también valida la variable en tiempo de ejecución.

## Integración continua

El flujo de GitHub Actions (`.github/workflows/ci.yml`) se ejecuta en cada `push` y `pull_request`:

- Backend: instala `backend/requirements-dev.txt` y ejecuta `ruff check`, `ruff format --check`, `pytest` y `pip-audit`.
- Frontend: instala con `npm ci`, ejecuta `npm run lint`, compila con `VITE_API_URL` de ejemplo y ejecuta `npm audit --audit-level=high`.

## Decisiones

Las notas de decisión se guardan en [`docs/decisiones/`](docs/decisiones/) usando la plantilla [`plantilla.md`](docs/decisiones/plantilla.md). Las herramientas y dependencias añadidas se documentan en [`docs/decisiones/0001-herramientas-de-calidad-backend.md`](docs/decisiones/0001-herramientas-de-calidad-backend.md).
