# SpeechKids AI

Aplicación web de apoyo a la terapia del habla infantil. Este repositorio contiene los cimientos del proyecto (Fase 0): backend FastAPI con `GET /health`, frontend React + Vite con una pantalla inicial y configuración de calidad continua.

Consulta la especificación funcional en [`docs/SPEC.md`](docs/SPEC.md).

## Estructura

```text
speechkids/
├─ backend/          # FastAPI, configuración y pruebas
├─ frontend/         # React + Vite, ESLint
├─ docs/             # Especificación y notas de decisión
├─ .github/          # Integración continua
└─ README.md, AGENTS.md, .gitignore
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

python -m pip install -r requirements.txt
cp .env.example .env             # Windows CMD: copy .env.example .env
```

Variables de entorno del backend (archivo `backend/.env`):

| Variable | Descripción | Ejemplo |
|---|---|---|
| `APP_NAME` | Nombre mostrado por la API | `SpeechKids AI` |
| `APP_ENV` | Entorno de ejecución | `development` |
| `CORS_ORIGINS` | Orígenes permitidos, en formato de lista JSON | `["http://localhost:5173"]` |

Ejecutar el servidor:

```bash
uvicorn app.main:app --reload
```

Comprobar el endpoint de salud:

```bash
curl http://localhost:8000/health
# {"status":"ok"}
```

Ejecutar las pruebas:

```bash
pytest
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

Ejecutar ESLint y comprobar la compilación:

```bash
npm run lint
npm run build
```

## Integración continua

El flujo de GitHub Actions (`.github/workflows/ci.yml`) se ejecuta en cada `push`:

- Backend: instala `backend/requirements.txt` y ejecuta `pytest`.
- Frontend: instala con `npm ci` y ejecuta `npm run lint`.

## Decisiones

Las notas de decisión se guardan en [`docs/decisiones/`](docs/decisiones/) usando la plantilla [`plantilla.md`](docs/decisiones/plantilla.md).
