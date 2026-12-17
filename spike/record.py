#!/usr/bin/env python3
import argparse
import csv
import re
import sys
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

PLAN_COLUMNS = (
    "palabra_objetivo",
    "produccion_real",
    "categoria",
    "fonema",
    "error_esperado",
)
MANIFEST_COLUMNS = (
    "speaker_id",
    "archivo",
    "palabra_objetivo",
    "produccion_real",
    "categoria",
    "fonema_objetivo",
    "error_esperado",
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


def validate_speaker_id(speaker_id: str) -> str:
    clean_id = speaker_id.strip()
    if not clean_id or not SPEAKER_ID_PATTERN.fullmatch(clean_id):
        raise ValueError(
            "ID de hablante no válido. Usa letras, números, guiones o guiones bajos (ej. S01)."
        )
    return clean_id


def load_plan(plan_path: Path = PLAN_PATH) -> list[PlanEntry]:
    with Path(plan_path).open("r", encoding="utf-8", newline="") as plan_file:
        reader = csv.DictReader(plan_file)
        if reader.fieldnames is None:
            raise ValueError("El plan de grabación está vacío o no tiene cabecera.")
        missing = [column for column in PLAN_COLUMNS if column not in reader.fieldnames]
        if missing:
            raise ValueError(f"Faltan columnas en el plan: {', '.join(missing)}.")

        entries: list[PlanEntry] = []
        seen: set[tuple[str, str]] = set()
        for line_number, row in enumerate(reader, start=2):
            values = {
                column: (row.get(column) or "").strip() for column in PLAN_COLUMNS
            }
            if not all(values.values()):
                raise ValueError(f"La fila {line_number} del plan está incompleta.")
            key = (values["palabra_objetivo"], values["produccion_real"])
            if key in seen:
                raise ValueError(
                    f"El plan repite la grabación {key[0]}_{key[1]} en la fila {line_number}."
                )
            seen.add(key)
            entries.append(PlanEntry(**values))

    if not entries:
        raise ValueError("El plan de grabación no contiene filas.")
    return entries


def audio_filename(entry: PlanEntry) -> str:
    return f"{entry.palabra_objetivo}_{entry.produccion_real}.wav"


def audio_relative_path(speaker_id: str, entry: PlanEntry) -> str:
    clean_id = validate_speaker_id(speaker_id)
    return f"audio/{clean_id}/{audio_filename(entry)}"


def audio_path(data_dir: Path, speaker_id: str, entry: PlanEntry) -> Path:
    clean_id = validate_speaker_id(speaker_id)
    return Path(data_dir) / "audio" / clean_id / audio_filename(entry)


def manifest_path_for(data_dir: Path) -> Path:
    return Path(data_dir) / MANIFEST_FILENAME


def build_manifest_row(speaker_id: str, entry: PlanEntry) -> dict[str, str]:
    return {
        "speaker_id": validate_speaker_id(speaker_id),
        "archivo": audio_relative_path(speaker_id, entry),
        "palabra_objetivo": entry.palabra_objetivo,
        "produccion_real": entry.produccion_real,
        "categoria": entry.categoria,
        "fonema_objetivo": entry.fonema,
        "error_esperado": entry.error_esperado,
    }


def load_manifest(manifest_path: Path) -> list[dict[str, str]]:
    manifest_path = Path(manifest_path)
    if not manifest_path.exists():
        return []

    with manifest_path.open("r", encoding="utf-8", newline="") as manifest_file:
        reader = csv.DictReader(manifest_file)
        if reader.fieldnames is None:
            return []
        missing = [
            column for column in MANIFEST_COLUMNS if column not in reader.fieldnames
        ]
        if missing:
            raise ValueError(f"Faltan columnas en el manifest: {', '.join(missing)}.")
        return [
            {column: row.get(column) or "" for column in MANIFEST_COLUMNS}
            for row in reader
        ]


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

    for entry in entries:
        if audio_path(data_dir, clean_id, entry).is_file():
            existing_entries.append(entry)
            existing_rows.append(build_manifest_row(clean_id, entry))

    all_rows = load_manifest(manifest_path)
    other_rows = [row for row in all_rows if row["speaker_id"] != clean_id]
    updated_rows = other_rows + existing_rows
    updated_rows.sort(key=lambda row: row["speaker_id"])

    if Path(manifest_path).exists() or updated_rows:
        write_manifest(manifest_path, updated_rows)
    return existing_entries


def require_consent(
    input_fn: InputFn = input,
    output_fn: OutputFn = print,
) -> bool:
    output_fn(CONSENT_NOTICE)
    answer = input_fn("¿Confirmas que el hablante dio su consentimiento? (s/n): ")
    return answer.strip().lower() in {"s", "si", "sí"}


def record_until_enter(input_fn: InputFn = input) -> Any:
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


def _ask_save_choice(input_fn: InputFn, output_fn: OutputFn) -> str:
    while True:
        choice = (
            input_fn("[Enter] guardar | [r] repetir | [s] saltar: ").strip().lower()
        )
        if choice in {"", "r", "s"}:
            return choice
        output_fn(
            "Opción no válida. Pulsa Enter para guardar, r para repetir o s para saltar."
        )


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
            choice = _ask_save_choice(input_fn, output_fn)
            if choice == "r":
                continue
            if choice == "s":
                output_fn("Grabación saltada.")
                return "skipped"

            temp_path.replace(target_path)
            upsert_manifest_rows(manifest_path, [build_manifest_row(clean_id, entry)])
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
    record_fn: RecordFn = record_until_enter,
    play_fn: PlayFn = play_audio,
    write_fn: WriteFn = write_wav,
) -> dict[str, int]:
    clean_id = validate_speaker_id(speaker_id)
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
    args = parser.parse_args(argv)
    raw_speaker_id = args.speaker_id or input("ID del hablante (ej. S01): ")

    try:
        speaker_id = validate_speaker_id(raw_speaker_id)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2

    if not require_consent():
        print(
            "No se grabó nada: es necesario aceptar el aviso de consentimiento.",
            file=sys.stderr,
        )
        return 1

    try:
        run_session(speaker_id)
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
