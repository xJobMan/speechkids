import argparse
import csv
import sys
import time
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.dataset import (
    Recording,
    count_by_speaker,
    expected_recordings_per_speaker,
    incomplete_speakers,
    load_manifest,
    missing_audio,
)
from eval.engines.base import ASREngine
from eval.engines.whisper_fw import ENGINE_NAMES, create_engine
from eval.metrics import EvaluationRow
from eval.normalize import evaluate_transcription
from eval.report import render_summary
from eval.system_info import (
    collect_system_info,
    peak_process_ram_bytes,
)

BASE_DIR = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = BASE_DIR / "data"
DEFAULT_OUT_DIR = BASE_DIR / "results"

CSV_COLUMNS = (
    "speaker_id",
    "archivo",
    "palabra_objetivo",
    "produccion_real",
    "categoria",
    "fonema_objetivo",
    "lexicalidad",
    "texto_reconocido",
    "texto_normalizado",
    "cer",
    "decision",
    "es_correcto",
    "latencia_s",
    "avg_logprob",
    "no_speech_prob",
)


def parse_engines(raw_value: str) -> list[str]:
    names = [part.strip() for part in raw_value.split(",") if part.strip()]
    if not names:
        raise ValueError("Debes indicar al menos un motor en --engines.")
    unknown = [name for name in names if name not in ENGINE_NAMES]
    if unknown:
        available = ", ".join(ENGINE_NAMES)
        raise ValueError(
            f"Motores desconocidos: {', '.join(unknown)}. Disponibles: {available}."
        )
    return names


def _optional_float(value: float | None) -> str:
    if value is None:
        return ""
    return f"{value:.6f}"


def write_results_csv(path: Path, rows: Sequence[EvaluationRow]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(f"{path.name}.tmp")
    with temp_path.open("w", encoding="utf-8", newline="") as csv_file:
        writer = csv.DictWriter(
            csv_file,
            fieldnames=CSV_COLUMNS,
            lineterminator="\n",
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "speaker_id": row.speaker_id,
                    "archivo": row.archivo,
                    "palabra_objetivo": row.palabra_objetivo,
                    "produccion_real": row.produccion_real,
                    "categoria": row.categoria,
                    "fonema_objetivo": row.fonema_objetivo,
                    "lexicalidad": row.lexicalidad,
                    "texto_reconocido": row.texto_reconocido,
                    "texto_normalizado": row.texto_normalizado,
                    "cer": f"{row.cer:.6f}",
                    "decision": row.decision,
                    "es_correcto": "true" if row.es_correcto else "false",
                    "latencia_s": f"{row.latencia_s:.6f}",
                    "avg_logprob": _optional_float(row.avg_logprob),
                    "no_speech_prob": _optional_float(row.no_speech_prob),
                }
            )
    temp_path.replace(path)


def prepare_dataset(
    data_dir: Path,
    allow_incomplete: bool,
) -> tuple[list[Recording], list[str]] | None:
    data_dir = Path(data_dir)
    manifest_path = data_dir / "manifest.csv"
    if not manifest_path.is_file():
        print(f"Error: no existe el manifest: {manifest_path}", file=sys.stderr)
        return None

    recordings = load_manifest(manifest_path, data_dir)
    missing = missing_audio(recordings)
    available = [
        recording for recording in recordings if recording.audio_path.is_file()
    ]
    manifest_counts = count_by_speaker(recordings)
    available_counts = count_by_speaker(available)
    counts = {
        speaker_id: available_counts.get(speaker_id, 0)
        for speaker_id in manifest_counts
    }

    print("Grabaciones por hablante (manifest, sin S00):")
    for speaker_id, count in manifest_counts.items():
        print(f"  {speaker_id}: {count}")
    print("Grabaciones por hablante (audios locales):")
    for speaker_id, count in counts.items():
        print(f"  {speaker_id}: {count}")

    notes: list[str] = []
    if missing:
        missing_counts = count_by_speaker(missing)
        details = ", ".join(
            f"{speaker_id}: {count}" for speaker_id, count in missing_counts.items()
        )
        note = (
            f"Entradas del manifest sin audio local ignoradas: "
            f"{len(missing)} ({details})."
        )
        print(f"Aviso: {note}")
        notes.append(note)

    expected = expected_recordings_per_speaker()
    incomplete = incomplete_speakers(counts, expected=expected)
    if incomplete:
        details = ", ".join(
            f"{speaker_id}: {count}" for speaker_id, count in incomplete.items()
        )
        note = (
            f"Hablantes con menos de {expected} grabaciones "
            f"(unión de planes): {details}."
        )
        print(f"Aviso: {note}")
        notes.append(note)

    if (missing or incomplete) and not allow_incomplete:
        print(
            "Error: el conjunto está incompleto; repite con --allow-incomplete "
            "para continuar.",
            file=sys.stderr,
        )
        return None

    if not available:
        print(
            "Error: no hay grabaciones con audio local para evaluar.",
            file=sys.stderr,
        )
        return None
    return available, notes


def run_evaluation(
    recordings: Sequence[Recording],
    engines: Sequence[ASREngine],
    out_dir: Path,
    *,
    notes: Sequence[str] = (),
    status_fn: Callable[[str], None] = print,
) -> dict[str, list[EvaluationRow]]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    results_by_engine: dict[str, list[EvaluationRow]] = {}

    for engine in engines:
        status_fn(f"Cargando motor {engine.name}...")
        engine.load()
        rows: list[EvaluationRow] = []
        total = len(recordings)
        for index, recording in enumerate(recordings, start=1):
            started_at = time.perf_counter()
            output = engine.transcribe(
                recording.audio_path,
                recording.palabra_objetivo,
            )
            latency_s = time.perf_counter() - started_at
            evaluated = evaluate_transcription(
                recording.palabra_objetivo,
                output.text,
            )
            rows.append(
                EvaluationRow(
                    speaker_id=recording.speaker_id,
                    archivo=recording.archivo,
                    palabra_objetivo=recording.palabra_objetivo,
                    produccion_real=recording.produccion_real,
                    categoria=recording.categoria,
                    fonema_objetivo=recording.fonema_objetivo,
                    lexicalidad=recording.lexicalidad,
                    texto_reconocido=output.text,
                    texto_normalizado=evaluated.texto_normalizado,
                    cer=evaluated.cer,
                    decision=evaluated.decision,
                    es_correcto=recording.es_correcto,
                    latencia_s=latency_s,
                    avg_logprob=output.avg_logprob,
                    no_speech_prob=output.no_speech_prob,
                )
            )
            if index == 1 or index == total or index % 20 == 0:
                status_fn(f"[{engine.name}] {index}/{total}")
        write_results_csv(out_dir / f"{engine.name}.csv", rows)
        results_by_engine[engine.name] = rows
        status_fn(f"[{engine.name}] completado")

    generated_at = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    summary = render_summary(
        results_by_engine,
        recordings=recordings,
        system_info=collect_system_info(),
        peak_ram_bytes=peak_process_ram_bytes(),
        generated_at=generated_at,
        notes=notes,
    )
    (out_dir / "summary.md").write_text(summary, encoding="utf-8")
    return results_by_engine


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Evalúa variantes de faster-whisper sobre las grabaciones locales "
            "del spike."
        )
    )
    parser.add_argument(
        "--engines",
        default=",".join(ENGINE_NAMES),
        help=f"Lista separada por comas. Disponibles: {', '.join(ENGINE_NAMES)}.",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help="Directorio con manifest.csv y los audios locales.",
    )
    parser.add_argument(
        "--allow-incomplete",
        action="store_true",
        help=(
            "Permite continuar si faltan audios o algún hablante no tiene todas "
            "las grabaciones de la unión de planes."
        ),
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help="Directorio de salida para CSV por motor y summary.md.",
    )
    args = parser.parse_args(argv)

    try:
        engine_names = parse_engines(args.engines)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    prepared = prepare_dataset(args.data_dir, args.allow_incomplete)
    if prepared is None:
        return 2
    recordings, notes = prepared
    engines: list[ASREngine] = [create_engine(name) for name in engine_names]

    try:
        run_evaluation(
            recordings,
            engines,
            args.out,
            notes=notes,
        )
    except KeyboardInterrupt:
        print("\nEvaluación interrumpida por el usuario.", file=sys.stderr)
        return 130
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"Error durante la evaluación: {exc}", file=sys.stderr)
        return 2
    print(f"Resultados escritos en {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
