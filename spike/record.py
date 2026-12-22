import argparse
import csv
import math
import re
import sys
import unicodedata
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
PLAN_PATH = BASE_DIR / "plan_grabacion.csv"
DATA_DIR = BASE_DIR / "data"
MANIFEST_FILENAME = "manifest.csv"

SAMPLE_RATE = 16000
CHANNELS = 1
CONSENT_NOTICE = (
    "Las grabaciones son datos personales; se guardan solo en este equipo; "
    "el hablante dio su consentimiento"
)

SILENCE_PEAK_THRESHOLD = 0.02
SATURATION_PEAK_THRESHOLD = 0.99
MIN_DURATION_S = 0.3
MAX_DURATION_S = 6.0
SILENCE_MESSAGE = "Audio casi silencioso: revisa el micrófono"

PLAN_COLUMNS = (
    "palabra_objetivo",
    "produccion_real",
    "categoria",
    "fonema",
    "error_esperado",
    "lexicalidad",
)
VALID_LEXICALIDADES = frozenset({"-", "palabra", "pseudopalabra"})
LEXICALIDAD_BY_KEY = {
    ("rata", "lata"): "palabra",
    ("rata", "data"): "palabra",
    ("rata", "ata"): "palabra",
    ("perro", "pero"): "palabra",
    ("perro", "pelo"): "palabra",
    ("carro", "calo"): "palabra",
    ("luna", "runa"): "palabra",
    ("luna", "una"): "palabra",
    ("lobo", "robo"): "palabra",
    ("ferrocarril", "fecocaril"): "pseudopalabra",
    ("sol", "ol"): "pseudopalabra",
    ("sapo", "apo"): "pseudopalabra",
    ("mesa", "mea"): "pseudopalabra",
    ("estrella", "etrella"): "pseudopalabra",
    ("caracol", "caraco"): "pseudopalabra",
    ("libro", "libo"): "pseudopalabra",
    ("gracias", "gacias"): "pseudopalabra",
    ("dragón", "dagón"): "pseudopalabra",
    ("cuaderno", "cuadeno"): "pseudopalabra",
    ("regalo", "legalo"): "pseudopalabra",
    ("ropa", "lopa"): "pseudopalabra",
    ("pirata", "pilata"): "pseudopalabra",
    ("papel", "pape"): "pseudopalabra",
    ("globo", "grobo"): "pseudopalabra",
    ("lápiz", "rápiz"): "pseudopalabra",
    ("pelota", "pedota"): "pseudopalabra",
    ("escuela", "ecuela"): "pseudopalabra",
    ("isla", "ila"): "pseudopalabra",
    ("zapato", "tapato"): "pseudopalabra",
    ("sandía", "tandía"): "pseudopalabra",
}
LEGACY_MANIFEST_COLUMNS = (
    "speaker_id",
    "archivo",
    "palabra_objetivo",
    "produccion_real",
    "categoria",
    "fonema_objetivo",
    "error_esperado",
)
MANIFEST_COLUMNS = (
    *LEGACY_MANIFEST_COLUMNS[:6],
    "error_esperado",
    "lexicalidad",
    "duracion_s",
    "pico_dbfs",
)
SPEAKER_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]+$")

InputFn = Callable[[str], str]
OutputFn = Callable[[str], None]
RecordFn = Callable[[InputFn], Any]
PlayFn = Callable[[Path], None]
WriteFn = Callable[[Path, Any], None]


@dataclass(frozen=True)
class PlanEntry:
    palabra_objetivo: str
    produccion_real: str
    categoria: str
    fonema: str
    error_esperado: str
    lexicalidad: str = "-"


@dataclass(frozen=True)
class AudioMetrics:
    duration_s: float
    peak: float
    peak_dbfs: float


@dataclass(frozen=True)
class AudioAssessment:
    metrics: AudioMetrics
    blocked: bool
    messages: tuple[str, ...]


@dataclass(frozen=True)
class InputDevice:
    index: int
    name: str
    max_input_channels: int


def validate_speaker_id(speaker_id: str) -> str:
    clean_id = speaker_id.strip()
    if not clean_id or not SPEAKER_ID_PATTERN.fullmatch(clean_id):
        raise ValueError(
            "ID de hablante no válido. Usa letras, números, guiones o guiones bajos (ej. S01)."
        )
    return clean_id


def ascii_slug(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^A-Za-z0-9_-]+", "_", ascii_text).strip("_")
    if not slug:
        raise ValueError(
            f"No se pudo generar un nombre de archivo seguro para '{text}'."
        )
    return slug


def audio_filename(entry: PlanEntry) -> str:
    return (
        f"{ascii_slug(entry.palabra_objetivo)}_{ascii_slug(entry.produccion_real)}.wav"
    )


def _plan_row_values(row: dict[str, str]) -> dict[str, str]:
    values = {
        column: (row.get(column) or "").strip()
        for column in PLAN_COLUMNS
        if column != "fonema"
    }
    fonema = (row.get("fonema") or row.get("fonema_objetivo") or "").strip()
    values["fonema"] = fonema
    return values


def _validate_lexicalidad(lexicalidad: str, line_number: int | None = None) -> str:
    if lexicalidad not in VALID_LEXICALIDADES:
        location = f" en la fila {line_number}" if line_number is not None else ""
        raise ValueError(
            f"Lexicalidad no válida '{lexicalidad}'{location}; "
            "usa '-', 'palabra' o 'pseudopalabra'."
        )
    return lexicalidad


def infer_lexicalidad(
    palabra_objetivo: str,
    produccion_real: str,
    categoria: str = "",
) -> str:
    if categoria == "correcto" or palabra_objetivo == produccion_real:
        return "-"
    key = (palabra_objetivo, produccion_real)
    if key in LEXICALIDAD_BY_KEY:
        return LEXICALIDAD_BY_KEY[key]
    raise ValueError(
        "No se puede inferir la lexicalidad de "
        f"({palabra_objetivo!r}, {produccion_real!r}); añade la columna lexicalidad."
    )


def load_plan(plan_path: Path = PLAN_PATH) -> list[PlanEntry]:
    with Path(plan_path).open("r", encoding="utf-8", newline="") as plan_file:
        reader = csv.DictReader(plan_file)
        if reader.fieldnames is None:
            raise ValueError("El plan de grabación está vacío o no tiene cabecera.")
        missing = [
            column
            for column in PLAN_COLUMNS
            if column not in reader.fieldnames and column != "fonema"
        ]
        if (
            "fonema" not in reader.fieldnames
            and "fonema_objetivo" not in reader.fieldnames
        ):
            missing.append("fonema")
        if missing:
            raise ValueError(f"Faltan columnas en el plan: {', '.join(missing)}.")

        entries: list[PlanEntry] = []
        seen: set[tuple[str, str]] = set()
        seen_filenames: set[str] = set()
        for line_number, row in enumerate(reader, start=2):
            values = _plan_row_values(row)
            if not all(values.values()):
                raise ValueError(f"La fila {line_number} del plan está incompleta.")
            _validate_lexicalidad(values["lexicalidad"], line_number)
            key = (values["palabra_objetivo"], values["produccion_real"])
            if key in seen:
                raise ValueError(
                    f"El plan repite la grabación {key[0]}_{key[1]} en la fila {line_number}."
                )
            entry = PlanEntry(
                palabra_objetivo=values["palabra_objetivo"],
                produccion_real=values["produccion_real"],
                categoria=values["categoria"],
                fonema=values["fonema"],
                error_esperado=values["error_esperado"],
                lexicalidad=values["lexicalidad"],
            )
            filename_key = audio_filename(entry).casefold()
            if filename_key in seen_filenames:
                raise ValueError(
                    "El plan produce un nombre de archivo duplicado: "
                    f"{audio_filename(entry)} en la fila {line_number}."
                )
            seen.add(key)
            seen_filenames.add(filename_key)
            entries.append(entry)

    if not entries:
        raise ValueError("El plan de grabación no contiene filas.")
    return entries


def audio_relative_path(speaker_id: str, entry: PlanEntry) -> str:
    clean_id = validate_speaker_id(speaker_id)
    return f"audio/{clean_id}/{audio_filename(entry)}"


def audio_path(data_dir: Path, speaker_id: str, entry: PlanEntry) -> Path:
    clean_id = validate_speaker_id(speaker_id)
    return Path(data_dir) / "audio" / clean_id / audio_filename(entry)


def manifest_path_for(data_dir: Path) -> Path:
    return Path(data_dir) / MANIFEST_FILENAME


def build_manifest_row(
    speaker_id: str,
    entry: PlanEntry,
    metrics: AudioMetrics | None = None,
) -> dict[str, str]:
    return {
        "speaker_id": validate_speaker_id(speaker_id),
        "archivo": audio_relative_path(speaker_id, entry),
        "palabra_objetivo": entry.palabra_objetivo,
        "produccion_real": entry.produccion_real,
        "categoria": entry.categoria,
        "fonema_objetivo": entry.fonema,
        "error_esperado": entry.error_esperado,
        "lexicalidad": entry.lexicalidad,
        "duracion_s": f"{metrics.duration_s:.2f}" if metrics else "",
        "pico_dbfs": f"{metrics.peak_dbfs:.1f}" if metrics else "",
    }


def _manifest_row_from_csv(row: dict[str, str]) -> dict[str, str]:
    values = {
        column: (row.get(column) or "").strip() for column in LEGACY_MANIFEST_COLUMNS
    }
    for column in ("duracion_s", "pico_dbfs"):
        values[column] = (row.get(column) or "").strip()
    lexicalidad = (row.get("lexicalidad") or "").strip()
    if not lexicalidad:
        lexicalidad = infer_lexicalidad(
            values["palabra_objetivo"],
            values["produccion_real"],
            values["categoria"],
        )
    else:
        lexicalidad = _validate_lexicalidad(lexicalidad)
    values["lexicalidad"] = lexicalidad
    return {column: values[column] for column in MANIFEST_COLUMNS}


def load_manifest(manifest_path: Path) -> list[dict[str, str]]:
    manifest_path = Path(manifest_path)
    if not manifest_path.exists():
        return []

    with manifest_path.open("r", encoding="utf-8", newline="") as manifest_file:
        reader = csv.DictReader(manifest_file)
        if reader.fieldnames is None:
            return []
        missing = [
            column
            for column in LEGACY_MANIFEST_COLUMNS
            if column not in reader.fieldnames
        ]
        if missing:
            raise ValueError(f"Faltan columnas en el manifest: {', '.join(missing)}.")
        return [_manifest_row_from_csv(row) for row in reader]


def write_manifest(
    manifest_path: Path,
    rows: Sequence[dict[str, str]],
) -> None:
    manifest_path = Path(manifest_path)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = manifest_path.with_name(f"{manifest_path.name}.tmp")
    with temp_path.open("w", encoding="utf-8", newline="") as manifest_file:
        writer = csv.DictWriter(
            manifest_file,
            fieldnames=MANIFEST_COLUMNS,
            lineterminator="\n",
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {column: row.get(column, "") for column in MANIFEST_COLUMNS}
            )
    temp_path.replace(manifest_path)


def upsert_manifest_rows(
    manifest_path: Path,
    new_rows: Sequence[dict[str, str]],
) -> None:
    if not new_rows:
        return
    keys = {(row["speaker_id"], row["archivo"]) for row in new_rows}
    rows = [
        row
        for row in load_manifest(manifest_path)
        if (row["speaker_id"], row["archivo"]) not in keys
    ]
    rows.extend(new_rows)
    write_manifest(manifest_path, rows)


def sync_manifest_with_disk(
    data_dir: Path,
    manifest_path: Path,
    speaker_id: str,
    entries: Sequence[PlanEntry],
) -> list[PlanEntry]:
    clean_id = validate_speaker_id(speaker_id)
    existing_entries: list[PlanEntry] = []
    existing_rows: list[dict[str, str]] = []
    all_rows = load_manifest(manifest_path)
    existing_by_key = {(row["speaker_id"], row["archivo"]): row for row in all_rows}
    plan_keys = {(clean_id, audio_relative_path(clean_id, entry)) for entry in entries}

    for entry in entries:
        if audio_path(data_dir, clean_id, entry).is_file():
            existing_entries.append(entry)
            row = build_manifest_row(clean_id, entry)
            previous_row = existing_by_key.get((row["speaker_id"], row["archivo"]))
            if previous_row:
                row["duracion_s"] = previous_row["duracion_s"]
                row["pico_dbfs"] = previous_row["pico_dbfs"]
            existing_rows.append(row)

    other_rows = [
        row for row in all_rows if (row["speaker_id"], row["archivo"]) not in plan_keys
    ]
    updated_rows = other_rows + existing_rows
    updated_rows.sort(key=lambda row: row["speaker_id"])

    if Path(manifest_path).exists() or updated_rows:
        write_manifest(manifest_path, updated_rows)
    return existing_entries


def analyze_audio(audio: Any, sample_rate: int = SAMPLE_RATE) -> AudioMetrics:
    sample_count = len(audio)
    peak = 0.0
    for sample in audio:
        value = abs(float(sample))
        if value > peak:
            peak = min(value, 1.0)
    if sample_count == 0 or sample_rate <= 0:
        duration_s = 0.0
    else:
        duration_s = sample_count / sample_rate
    peak_dbfs = 20.0 * math.log10(peak) if peak > 0 else float("-inf")
    return AudioMetrics(duration_s=duration_s, peak=peak, peak_dbfs=peak_dbfs)


def format_metrics_line(metrics: AudioMetrics) -> str:
    return f"Duración {metrics.duration_s:.1f} s · pico {metrics.peak_dbfs:.0f} dBFS"


def assess_audio(metrics: AudioMetrics) -> AudioAssessment:
    blocked = metrics.peak < SILENCE_PEAK_THRESHOLD
    messages: list[str] = []
    if blocked:
        messages.append(SILENCE_MESSAGE)
    if metrics.peak >= SATURATION_PEAK_THRESHOLD:
        messages.append("Advertencia: audio saturado (pico >= 0.99).")
    if metrics.duration_s < MIN_DURATION_S:
        messages.append("Advertencia: duración menor que 0.3 s.")
    if metrics.duration_s > MAX_DURATION_S:
        messages.append("Advertencia: duración mayor que 6 s.")
    return AudioAssessment(metrics=metrics, blocked=blocked, messages=tuple(messages))


def list_input_devices() -> list[InputDevice]:
    import sounddevice as sd

    devices: list[InputDevice] = []
    for index, info in enumerate(sd.query_devices()):
        channels = int(info["max_input_channels"])
        if channels > 0:
            devices.append(
                InputDevice(
                    index=index,
                    name=str(info["name"]),
                    max_input_channels=channels,
                )
            )
    return devices


def format_input_devices(devices: Sequence[InputDevice]) -> str:
    if not devices:
        return "No hay dispositivos de entrada disponibles."
    return "\n".join(
        f"{device.index}: {device.name} ({device.max_input_channels} canal(es))"
        for device in devices
    )


def resolve_input_device(selector: str | int | None = None) -> InputDevice:
    import sounddevice as sd

    devices = list_input_devices()
    if not devices:
        raise ValueError("No hay dispositivos de entrada disponibles.")

    if selector is None:
        default_device = sd.default.device
        default_input = (
            default_device[0]
            if isinstance(default_device, (list, tuple))
            or hasattr(default_device, "__getitem__")
            else default_device
        )
        if default_input is not None:
            for device in devices:
                if device.index == int(default_input):
                    return device
        raise ValueError(
            "No hay dispositivo de entrada predeterminado; usa --device o --list-devices."
        )

    selector_text = str(selector).strip()
    if not selector_text:
        raise ValueError("El dispositivo de entrada no puede estar vacío.")
    if isinstance(selector, int) or selector_text.isdigit():
        device_id = int(selector_text)
        for device in devices:
            if device.index == device_id:
                return device
        raise ValueError(f"No existe un dispositivo de entrada con id {device_id}.")

    query = selector_text.casefold()
    exact = [device for device in devices if device.name.casefold() == query]
    if exact:
        return exact[0]
    partial = [device for device in devices if query in device.name.casefold()]
    if len(partial) == 1:
        return partial[0]
    if not partial:
        raise ValueError(
            f"No se encontró ningún dispositivo de entrada que coincida con '{selector_text}'."
        )
    raise ValueError(
        f"El nombre '{selector_text}' es ambiguo; usa --list-devices y el id."
    )


def require_consent(
    input_fn: InputFn = input,
    output_fn: OutputFn = print,
) -> bool:
    output_fn(CONSENT_NOTICE)
    answer = input_fn("¿Confirmas que el hablante dio su consentimiento? (s/n): ")
    return answer.strip().lower() in {"s", "si", "sí"}


def record_until_enter(input_fn: InputFn = input, device: int | None = None) -> Any:
    import numpy as np
    import sounddevice as sd

    chunks: list[Any] = []

    def callback(
        indata: Any,
        _frames: int,
        _time_info: Any,
        status: Any,
    ) -> None:
        if status:
            print(f"Aviso de audio: {status}", file=sys.stderr)
        chunks.append(indata.copy())

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=CHANNELS,
        dtype="float32",
        callback=callback,
        device=device,
    ):
        input_fn("Grabando... pulsa Enter para detener. ")

    if not chunks:
        return np.empty(0, dtype=np.float32)
    return np.concatenate(chunks, axis=0)[:, 0]


def write_wav(path: Path, audio: Any) -> None:
    import soundfile as sf

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(path, audio, SAMPLE_RATE, subtype="PCM_16")


def play_audio(path: Path) -> None:
    import sounddevice as sd
    import soundfile as sf

    audio, samplerate = sf.read(path, dtype="float32")
    sd.play(audio, samplerate)
    sd.wait()


def _ask_save_choice(
    input_fn: InputFn,
    output_fn: OutputFn,
    *,
    allow_save: bool = True,
) -> str:
    allowed = {"", "r", "s"} if allow_save else {"r", "s"}
    prompt = (
        "[Enter] guardar | [r] repetir | [s] saltar: "
        if allow_save
        else "[r] repetir | [s] saltar: "
    )
    while True:
        choice = input_fn(prompt).strip().lower()
        if choice in allowed:
            return choice
        if allow_save:
            output_fn(
                "Opción no válida. Pulsa Enter para guardar, r para repetir o s para saltar."
            )
        else:
            output_fn("Opción no válida. Pulsa r para repetir o s para saltar.")


def process_entry(
    data_dir: Path,
    manifest_path: Path,
    speaker_id: str,
    entry: PlanEntry,
    *,
    input_fn: InputFn = input,
    output_fn: OutputFn = print,
    record_fn: RecordFn = record_until_enter,
    play_fn: PlayFn = play_audio,
    write_fn: WriteFn = write_wav,
) -> str:
    clean_id = validate_speaker_id(speaker_id)
    target_path = audio_path(data_dir, clean_id, entry)
    temp_path = target_path.with_name(f"{target_path.stem}.tmp.wav")

    while True:
        input_fn("Pulsa Enter para empezar a grabar... ")
        try:
            audio = record_fn(input_fn)
        except Exception as exc:  # noqa: BLE001
            output_fn(f"No se pudo grabar el audio: {exc}")
            return "error"
        if len(audio) == 0:
            output_fn("No se capturó audio; no se guardó la grabación.")
            return "error"

        metrics = analyze_audio(audio)
        assessment = assess_audio(metrics)
        output_fn(format_metrics_line(metrics))
        for message in assessment.messages:
            output_fn(message)

        try:
            write_fn(temp_path, audio)
        except Exception as exc:  # noqa: BLE001
            temp_path.unlink(missing_ok=True)
            output_fn(f"No se pudo guardar el audio temporal: {exc}")
            return "error"

        try:
            play_fn(temp_path)
        except Exception as exc:  # noqa: BLE001
            output_fn(f"No se pudo reproducir la grabación: {exc}")

        try:
            choice = _ask_save_choice(
                input_fn,
                output_fn,
                allow_save=not assessment.blocked,
            )
            if choice == "r":
                continue
            if choice == "s":
                output_fn("Grabación saltada.")
                return "skipped"

            temp_path.replace(target_path)
            upsert_manifest_rows(
                manifest_path,
                [build_manifest_row(clean_id, entry, metrics)],
            )
            output_fn(f"Guardado: {audio_relative_path(clean_id, entry)}")
            return "saved"
        finally:
            temp_path.unlink(missing_ok=True)


def run_session(
    speaker_id: str,
    *,
    plan_path: Path = PLAN_PATH,
    data_dir: Path = DATA_DIR,
    input_fn: InputFn = input,
    output_fn: OutputFn = print,
    record_fn: RecordFn | None = None,
    play_fn: PlayFn = play_audio,
    write_fn: WriteFn = write_wav,
    device: int | None = None,
) -> dict[str, int]:
    clean_id = validate_speaker_id(speaker_id)
    if record_fn is None:

        def record_fn(prompt: str) -> Any:
            return record_until_enter(prompt, device=device)

    entries = load_plan(plan_path)
    manifest_path = manifest_path_for(data_dir)
    completed = sync_manifest_with_disk(data_dir, manifest_path, clean_id, entries)
    completed_paths = {audio_path(data_dir, clean_id, entry) for entry in completed}
    pending = [
        entry
        for entry in entries
        if audio_path(data_dir, clean_id, entry) not in completed_paths
    ]
    counts = {
        "saved": 0,
        "skipped": 0,
        "errors": 0,
        "already_done": len(completed),
    }

    if completed:
        output_fn(
            f"Reanudando: {len(completed)} grabación(es) ya existen y no se regrabarán."
        )
    if not pending:
        output_fn(f"No hay grabaciones pendientes para {clean_id}.")
        return counts

    for index, entry in enumerate(entries, start=1):
        path = audio_path(data_dir, clean_id, entry)
        if path in completed_paths:
            continue
        output_fn(f"\n[{index}/{len(entries)}] Di: {entry.produccion_real}")
        outcome = process_entry(
            data_dir,
            manifest_path,
            clean_id,
            entry,
            input_fn=input_fn,
            output_fn=output_fn,
            record_fn=record_fn,
            play_fn=play_fn,
            write_fn=write_fn,
        )
        if outcome == "saved":
            counts["saved"] += 1
        elif outcome == "skipped":
            counts["skipped"] += 1
        else:
            counts["errors"] += 1

    output_fn(
        f"\nResumen: {counts['saved']} guardada(s), {counts['skipped']} saltada(s), "
        f"{counts['errors']} con error, {counts['already_done']} ya existente(s)."
    )
    return counts


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Graba el plan del experimento comparativo de SpeechKids AI."
    )
    parser.add_argument(
        "speaker_id",
        nargs="?",
        help="ID del hablante (ej. S01).",
    )
    parser.add_argument(
        "--list-devices",
        action="store_true",
        help="Lista los dispositivos de entrada disponibles y sale.",
    )
    parser.add_argument(
        "--device",
        help="ID o nombre del dispositivo de entrada que se usará para grabar.",
    )
    parser.add_argument(
        "--plan",
        type=Path,
        default=PLAN_PATH,
        help="Ruta del plan de grabación (por defecto spike/plan_grabacion.csv).",
    )
    args = parser.parse_args(argv)

    if args.list_devices:
        try:
            print(format_input_devices(list_input_devices()))
        except Exception as exc:  # noqa: BLE001
            print(f"Error al listar dispositivos: {exc}", file=sys.stderr)
            return 2
        return 0

    raw_speaker_id = args.speaker_id or input("ID del hablante (ej. S01): ")

    try:
        speaker_id = validate_speaker_id(raw_speaker_id)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2

    try:
        device = resolve_input_device(args.device)
    except (ImportError, OSError, RuntimeError, ValueError) as exc:
        print(f"Error al seleccionar el micrófono: {exc}", file=sys.stderr)
        return 2
    print(f"Dispositivo de entrada: {device.name} (id {device.index})")

    if not require_consent():
        print(
            "No se grabó nada: es necesario aceptar el aviso de consentimiento.",
            file=sys.stderr,
        )
        return 1

    try:
        run_session(speaker_id, plan_path=args.plan, device=device.index)
    except (EOFError, KeyboardInterrupt):
        print(
            "\nSesión interrumpida; las grabaciones guardadas se conservan.",
            file=sys.stderr,
        )
        return 130
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
