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

Para ejecutar el arnés de evaluación se instalan además las dependencias fijadas de `requirements-eval.txt` (`faster-whisper`, `jiwer` y las ya usadas `numpy` y `soundfile`). La decisión está documentada en [`docs/decisiones/0003-evaluacion-de-motores-asr.md`](../docs/decisiones/0003-evaluacion-de-motores-asr.md):

```bash
python -m pip install -r requirements-eval.txt
```

Los modelos de Whisper se descargan a la caché del usuario fuera del repositorio y nunca se versionan.

## Cómo grabar

```bash
# Listar dispositivos de entrada disponibles y salir
python record.py --list-devices

# Grabar con el dispositivo de entrada predeterminado
python record.py S01

# Grabar indicando un dispositivo por id o por nombre
python record.py S01 --device 1
python record.py S01 --device "Micrófono USB"

# Grabar la segunda ronda usando otro plan
python record.py S01 --plan plan_ronda2.csv
```

El argumento `--plan <ruta>` permite elegir el plan de grabación; por defecto usa `spike/plan_grabacion.csv`. Los audios y el manifest siempre se guardan en `spike/data/` (mismo `manifest.csv` y mismas carpetas por hablante).

El ID de hablante es obligatorio para separar las grabaciones; si no se pasa como argumento, el script lo pide por consola. El ID solo admite letras, números, guiones y guiones bajos. Antes de grabar se muestra el nombre del dispositivo de entrada que se usará.

Antes de grabar, el script muestra y exige aceptar el siguiente aviso:

> Las grabaciones son datos personales; se guardan solo en este equipo; el hablante dio su consentimiento

Flujo por cada entrada pendiente del plan:

1. Se muestra `Di: <produccion_real>`, la palabra exacta que debe pronunciar el hablante, incluidos los errores simulados.
2. Pulsa `Enter` para empezar a grabar.
3. Pulsa `Enter` de nuevo para detener la grabación.
4. Se calculan y muestran la duración y el pico en dBFS, por ejemplo: `Duración 1.2 s · pico -12 dBFS`.
   - Si el pico es menor que `0.02`, se muestra `Audio casi silencioso: revisa el micrófono` y se bloquea guardar: solo se permite repetir (`r`) o saltar (`s`).
   - Si el pico es mayor o igual que `0.99` (saturación), o la duración es menor que `0.3 s` o mayor que `6 s`, se muestra una advertencia pero se permite guardar.
5. Se reproduce la grabación y se elige:
   - `Enter`: guardar y continuar.
   - `r`: repetir la grabación de esa entrada.
   - `s`: saltar la entrada sin guardarla.

Cada audio se guarda como WAV mono a 16 kHz en `data/audio/<speaker_id>/<palabra>_<produccion_real>.wav`. El nombre del archivo usa una versión ASCII sin tildes de los textos (por ejemplo, `mamá` se convierte en `mama`); el manifest conserva los textos originales con tildes. El plan se valida para evitar colisiones de nombres de archivo dentro del mismo plan.

### Reanudar

El script se puede volver a ejecutar con el mismo ID de hablante y el mismo plan. Si el WAV de una entrada ya existe, no se vuelve a grabar y se sincroniza en el manifest, conservando las métricas ya registradas. Las entradas saltadas no cuentan como hechas y se volverán a pedir en la siguiente ejecución. La reanudación es por plan: sincronizar un plan no borra del manifest las filas de otros planes del mismo hablante. Los manifests antiguos sin las columnas de métricas se siguen leyendo y se completan con valores vacíos; si faltaba `lexicalidad`, se completa usando `(palabra_objetivo, produccion_real)` como clave.

## Evaluación de motores ASR

El arnés de `eval/` compara cinco variantes de `faster-whisper` en CPU con `int8`, `language="es"`, `temperature=0.0`, `condition_on_previous_text=False` y `vad_filter=False`:

- `fw-base`
- `fw-base-prompt-objetivo`
- `fw-base-prompt-neutro`
- `fw-small`
- `fw-small-prompt-objetivo`

Las variantes con prompt objetivo usan el `initial_prompt` del SPEC: `prueba de pronunciación infantil, palabra aislada {palabra}`. La variante neutra usa `Palabra aislada en español.` (sin la palabra objetivo).

Uso:

```bash
cd spike
source .venv/Scripts/activate

# Evaluar todos los motores sobre los audios locales
python eval/run_eval.py

# Evaluar solo algunos motores
python eval/run_eval.py --engines fw-base,fw-small

# Continuar si faltan audios o algún hablante no tiene todas las grabaciones
python eval/run_eval.py --allow-incomplete
```

El arnés lee `data/manifest.csv`, excluye al hablante `S00`, imprime las grabaciones por hablante y se detiene si detecta grabaciones sin audio local o hablantes incompletos, salvo que se pase `--allow-incomplete`. El número esperado por hablante se deriva de la unión de todos los planes (`plan_grabacion.csv` + `plan_ronda2.csv` = 58 grabaciones), no de un valor fijo. Los CSV de salida no contienen audio ni nombres de personas: solo metadatos del manifest y resultados.

Salidas versionadas en `results/`:

- `results/<motor>.csv`: una fila por grabación con `speaker_id`, `archivo`, `palabra_objetivo`, `produccion_real`, `categoria`, `fonema_objetivo`, `lexicalidad`, `texto_reconocido`, `texto_normalizado`, `cer`, `decision`, `es_correcto`, `latencia_s`, `avg_logprob` y `no_speech_prob`.
- `results/summary.md`: entorno y versiones, tabla principal por motor con intervalos de confianza de Wilson al 95 % para FAR y FRR y el recuento de ítems de error distintos y grabaciones de error aceptadas, matrices de confusión, desgloses por fonema, categoría, lexicalidad y hablante, y sección `Ejemplos reveladores`.

Criterios aplicados:

- Normalización: minúsculas, NFKD sin acentos, sin `¡!¿?.,;:` y espacios sobrantes colapsados.
- CER con `jiwer` contra `palabra_objetivo`; transcripción vacía ⇒ CER = 1.0 y decisión `error`.
- Verdad de referencia: `es_correcto = (categoria == "correcto")`.
- Decisión: `acierto` si CER = 0; en cualquier otro caso, `error`.
- FAR = errores reales aceptados / total de errores reales; FRR = correctos reales rechazados / total de correctos reales. Los intervalos al 95 % son los de Wilson sobre el número de grabaciones.
- Tasa de autocorrección sobre errores reales: transcripción normalizada igual a la palabra objetivo, igual a la producción real, u otro caso.
- `lexicalidad` clasifica cada grabación como `-` (producción correcta), `palabra` (el error es una palabra real del español) o `pseudopalabra`.

La evaluación completa sobre los audios locales se ejecuta una sola vez en este equipo; las salidas de `results/` se versionan sin audio. Las limitaciones del experimento (adultos simulando errores, vocabulario cerrado, no son niños) están en el ADR-0003.

## Estructura de datos

```text
spike/
├─ README.md
├─ requirements.txt
├─ requirements-eval.txt    # Dependencias fijadas del arnés de evaluación
├─ pytest.ini
├─ plan_grabacion.csv       # Plan de 28 grabaciones, versionado
├─ plan_ronda2.csv          # Plan de 30 grabaciones de la ronda 2, versionado
├─ record.py                # Grabador interactivo
├─ test_record.py           # Pruebas unitarias sin micrófono
├─ test_record_planes.py    # Pruebas de lexicalidad y planes
├─ test_record_plan_cli.py  # Pruebas de --plan y reanudación por plan
├─ eval/                     # Arnés de evaluación sin modelos ni audio en tests
│  ├─ normalize.py
│  ├─ metrics.py
│  ├─ dataset.py
│  ├─ report.py
│  ├─ run_eval.py
│  ├─ system_info.py
│  ├─ engines/
│  │  ├─ base.py
│  │  └─ whisper_fw.py
│  └─ tests/
├─ results/                 # CSV por motor y summary.md versionados (sin audio)
└─ data/                    # Ignorado por Git; solo local
   ├─ manifest.csv          # Generado/actualizado por record.py
   └─ audio/
      └─ S01/
         ├─ rata_rata.wav
         ├─ rata_lata.wav
         └─ ...
```

### Planes de grabación

`plan_grabacion.csv` (ronda 1, 28 grabaciones) usa las columnas:

```text
palabra_objetivo,produccion_real,categoria,fonema,error_esperado,lexicalidad
```

`plan_ronda2.csv` (ronda 2, 30 grabaciones de `/R/`, `/L/` y `/S/` con errores de tipo pseudopalabra) usa:

```text
palabra_objetivo,produccion_real,categoria,fonema_objetivo,error_esperado,lexicalidad
```

`lexicalidad` solo admite `-` (producción correcta), `palabra` (el error es una palabra real del español) o `pseudopalabra`. El grabador acepta tanto `fonema` como `fonema_objetivo` en la cabecera del plan.

### Flujo de la ronda 2

1. Graba cada hablante con el plan de la ronda 1: `python record.py S01`.
2. Graba la ronda 2 con el mismo ID de hablante y `--plan`: `python record.py S01 --plan plan_ronda2.csv`.
3. Reanudar con el mismo `--plan` solo pide las entradas pendientes de ese plan; las filas de la ronda 1 del mismo hablante se conservan en `data/manifest.csv`.
4. El arnés de evaluación considera completa a un hablante cuando tiene las 58 grabaciones de la unión de ambos planes.

### Manifest

`data/manifest.csv` lo genera y actualiza `record.py`. La columna `archivo` es la ruta relativa al directorio `data/` y usa barras `/`. Las columnas de texto conservan las tildes originales del plan. Columnas:

```text
speaker_id,archivo,palabra_objetivo,produccion_real,categoria,fonema_objetivo,error_esperado,lexicalidad,duracion_s,pico_dbfs
```

`duracion_s` guarda la duración en segundos y `pico_dbfs` el nivel pico en dBFS. Los manifests antiguos sin `lexicalidad` se leen y completan usando `(palabra_objetivo, produccion_real)` como clave.

## Pruebas y calidad

Las pruebas unitarias cubren la lectura de los planes y `lexicalidad`, la generación de rutas, nombres ASCII y colisiones, el manifest y sus columnas nuevas, compatibilidad con manifests antiguos, métricas y umbrales de calidad, bloqueo/advertencia antes de guardar, selección de dispositivos simulada, el consentimiento, `--plan` y la lógica de reanudación por plan sin usar el micrófono. Además, `eval/tests/` cubre normalización, CER, regla de decisión, métricas FAR/FRR con datos sintéticos, intervalos de Wilson, unión de planes para la completitud, lectura del manifest, parámetros del motor Whisper con un modelo falso y la ejecución completa de `run_eval` con un motor falso, sin descargar modelos ni usar audio real.

Utilizan las herramientas de desarrollo ya declaradas en `backend/requirements-dev.txt`:

```bash
cd spike
pytest
ruff check .
ruff format --check .
pip-audit -r requirements.txt -r requirements-eval.txt
```

La CI ejecuta estas mismas comprobaciones en un job independiente para `spike/`, instala `requirements-eval.txt` y audita ambos archivos de dependencias; las pruebas no descargan modelos.
