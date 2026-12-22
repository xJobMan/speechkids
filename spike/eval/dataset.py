import csv
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

REQUIRED_COLUMNS = (
    "speaker_id",
    "archivo",
    "palabra_objetivo",
    "produccion_real",
    "categoria",
    "fonema_objetivo",
    "error_esperado",
)
EXCLUDED_SPEAKERS = frozenset({"S00"})
EXPECTED_RECORDINGS_PER_SPEAKER = 28


@dataclass(frozen=True)
class Recording:
    speaker_id: str
    archivo: str
    palabra_objetivo: str
    produccion_real: str
    categoria: str
    fonema_objetivo: str
    error_esperado: str
    audio_path: Path

    @property
    def es_correcto(self) -> bool:
        return self.categoria == "correcto"


def load_manifest(
    manifest_path: Path,
    data_dir: Path | None = None,
    exclude_speakers: frozenset[str] = EXCLUDED_SPEAKERS,
) -> list[Recording]:
    manifest_path = Path(manifest_path)
    base_dir = Path(data_dir) if data_dir is not None else manifest_path.parent
    with manifest_path.open("r", encoding="utf-8", newline="") as manifest_file:
        reader = csv.DictReader(manifest_file)
        if reader.fieldnames is None:
            raise ValueError("El manifest está vacío o no tiene cabecera.")
        missing = [
            column for column in REQUIRED_COLUMNS if column not in reader.fieldnames
        ]
        if missing:
            raise ValueError(f"Faltan columnas en el manifest: {', '.join(missing)}.")

        recordings: list[Recording] = []
        for line_number, row in enumerate(reader, start=2):
            speaker_id = (row.get("speaker_id") or "").strip()
            if speaker_id in exclude_speakers:
                continue
            values = {
                column: (row.get(column) or "").strip() for column in REQUIRED_COLUMNS
            }
            missing_values = [column for column, value in values.items() if not value]
            if missing_values:
                raise ValueError(
                    f"La fila {line_number} del manifest está incompleta: "
                    f"{', '.join(missing_values)}."
                )
            archivo = values["archivo"]
            recordings.append(
                Recording(
                    speaker_id=values["speaker_id"],
                    archivo=archivo,
                    palabra_objetivo=values["palabra_objetivo"],
                    produccion_real=values["produccion_real"],
                    categoria=values["categoria"],
                    fonema_objetivo=values["fonema_objetivo"],
                    error_esperado=values["error_esperado"],
                    audio_path=base_dir / archivo,
                )
            )
    return recordings


def count_by_speaker(recordings: list[Recording]) -> dict[str, int]:
    counts = Counter(recording.speaker_id for recording in recordings)
    return dict(sorted(counts.items()))


def missing_audio(recordings: list[Recording]) -> list[Recording]:
    return [recording for recording in recordings if not recording.audio_path.is_file()]


def incomplete_speakers(
    counts: dict[str, int],
    expected: int = EXPECTED_RECORDINGS_PER_SPEAKER,
) -> dict[str, int]:
    return {
        speaker_id: count
        for speaker_id, count in sorted(counts.items())
        if count < expected
    }
