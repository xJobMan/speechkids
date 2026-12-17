# Spike de grabación

## Objetivo

Grabar un conjunto local de audios etiquetados de hablantes adultos que simulan errores de pronunciación en `/R/`, `/S/` y `/L/`. Estas grabaciones permitirán comparar motores de reconocimiento de voz antes de fijar el motor de SpeechKids AI.

Las grabaciones son **datos personales**: se guardan exclusivamente en este equipo, nunca se commitean y no deben compartirse fuera del entorno local del experimento.

## Instalación

Requisitos:

- Python 3.13 (o compatible con las versiones fijadas)
- Un micrófono y, para escuchar la reproducción, una salida de audio
- En Linux, la librería del sistema PortAudio: `sudo apt-get install libportaudio2`

Crear el entorno e instalar solo las dependencias del spike:

```bash
cd spike

# Linux / macOS
python -m venv .venv
source .venv/bin/activate

# Windows (Git Bash)
py -3.13 -m venv .venv
source .venv/Scripts/activate

python -m pip install -r requirements.txt
```

Versiones fijadas: `sounddevice`, `soundfile` y `numpy`. La decisión está documentada en [`docs/decisiones/0002-dependencias-del-spike.md`](../docs/decisiones/0002-dependencias-del-spike.md).

## Cómo grabar

```bash
python record.py S01
```

El ID de hablante es obligatorio para separar las grabaciones; si no se pasa como argumento, el script lo pide por consola. El ID solo admite letras, números, guiones y guiones bajos.

Antes de grabar, el script muestra y exige aceptar el siguiente aviso:

> Las grabaciones son datos personales; se guardan solo en este equipo; el hablante dio su consentimiento

Flujo por cada entrada pendiente del plan:

1. Se muestra `Di: <produccion_real>`, la palabra exacta que debe pronunciar el hablante, incluidos los errores simulados.
2. Pulsa `Enter` para empezar a grabar.
3. Pulsa `Enter` de nuevo para detener la grabación.
4. Se reproduce la grabación y se elige:
   - `Enter`: guardar y continuar.
   - `r`: repetir la grabación de esa entrada.
   - `s`: saltar la entrada sin guardarla.

Cada audio se guarda como WAV mono a 16 kHz en `data/audio/<speaker_id>/<palabra>_<produccion_real>.wav`.

### Reanudar

El script se puede volver a ejecutar con el mismo ID de hablante. Si el WAV de una entrada ya existe, no se vuelve a grabar y se sincroniza en el manifest. Las entradas saltadas no cuentan como hechas y se volverán a pedir en la siguiente ejecución.

## Estructura de datos

```text
spike/
├─ README.md
├─ requirements.txt
├─ plan_grabacion.csv       # Plan de 28 grabaciones, versionado
├─ record.py                # Grabador interactivo
├─ test_record.py           # Pruebas unitarias sin micrófono
└─ data/                    # Ignorado por Git; solo local
   ├─ manifest.csv          # Generado/actualizado por record.py
   └─ audio/
      └─ S01/
         ├─ rata_rata.wav
         ├─ rata_lata.wav
         └─ ...
```

### Plan de grabación

`plan_grabacion.csv` contiene una fila por grabación con las columnas:

```text
palabra_objetivo,produccion_real,categoria,fonema,error_esperado
```

### Manifest

`data/manifest.csv` lo genera y actualiza `record.py`. La columna `archivo` es la ruta relativa al directorio `data/` y usa barras `/`. Columnas:

```text
speaker_id,archivo,palabra_objetivo,produccion_real,categoria,fonema_objetivo,error_esperado
```

## Pruebas y calidad

Las pruebas unitarias cubren la lectura del plan, la generación de rutas, el manifest, el consentimiento y la lógica de reanudación sin usar el micrófono. Utilizan las herramientas de desarrollo ya declaradas en `backend/requirements-dev.txt`:

```bash
cd spike
pytest
ruff check .
ruff format --check .
```

La CI ejecuta estas mismas comprobaciones en un job independiente para `spike/`.
