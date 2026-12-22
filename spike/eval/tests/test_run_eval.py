import csv
from pathlib import Path

import pytest

from eval.engines.base import ASREngine, EngineOutput
from eval.run_eval import (
    CSV_COLUMNS,
    parse_engines,
    prepare_dataset,
    run_evaluation,
    write_results_csv,
)


class FakeEngine(ASREngine):
    def __init__(self, name: str, outputs: dict[str, str]) -> None:
        self.name = name
        self.outputs = outputs
        self.loaded = False
        self.calls: list[tuple[Path, str]] = []

    def load(self) -> None:
        self.loaded = True

    def transcribe(self, audio_path: Path, palabra_objetivo: str) -> EngineOutput:
        self.calls.append((audio_path, palabra_objetivo))
        return EngineOutput(
            text=self.outputs[audio_path.name],
            avg_logprob=-0.5,
            no_speech_prob=0.02,
        )


def _write_dataset(data_dir: Path, speaker_rows: int = 2) -> Path:
    manifest = data_dir / "manifest.csv"
    lines = [
        (
            "speaker_id,archivo,palabra_objetivo,produccion_real,categoria,"
            "fonema_objetivo,error_esperado,lexicalidad,duracion_s,pico_dbfs"
        ),
        "S00,audio/S00/rata_rata.wav,rata,rata,correcto,R,-,-,1.0,-10.0",
    ]
    audio_names = ["mama_mama.wav", "rata_lata.wav"]
    expected_rows = [
        ("mamá", "mamá", "correcto", "Neutro", "-", "-"),
        ("rata", "lata", "sustitucion", "R", "r->l", "palabra"),
    ]
    for index in range(speaker_rows):
        palabra, produccion, categoria, fonema, error, lexicalidad = expected_rows[
            index
        ]
        name = audio_names[index]
        lines.append(
            f"S01,audio/S01/{name},{palabra},{produccion},{categoria},"
            f"{fonema},{error},{lexicalidad},1.0,-10.0"
        )
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    for name in audio_names[:speaker_rows]:
        audio_path = data_dir / "audio/S01" / name
        audio_path.parent.mkdir(parents=True, exist_ok=True)
        audio_path.write_bytes(b"fake")
    return manifest


def test_parse_engines_validates_names() -> None:
    assert parse_engines("fw-base, fw-small") == ["fw-base", "fw-small"]

    with pytest.raises(ValueError, match="al menos un motor"):
        parse_engines(" , ")
    with pytest.raises(ValueError, match="desconocidos"):
        parse_engines("fw-base,no-existe")


def test_prepare_dataset_requires_allow_incomplete(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    _write_dataset(data_dir, speaker_rows=2)

    assert prepare_dataset(data_dir, allow_incomplete=False) is None

    prepared = prepare_dataset(data_dir, allow_incomplete=True)

    assert prepared is not None
    recordings, notes = prepared
    assert len(recordings) == 2
    assert any("menos de 58" in note and "unión de planes" in note for note in notes)


def test_prepare_dataset_ignores_missing_audio_with_note(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    manifest = _write_dataset(data_dir, speaker_rows=2)
    with manifest.open("a", encoding="utf-8") as manifest_file:
        manifest_file.write(
            "S02,audio/S02/perro_perro.wav,perro,perro,correcto,R,-,-,1.0,-10.0\n"
        )

    prepared = prepare_dataset(data_dir, allow_incomplete=True)

    assert prepared is not None
    recordings, notes = prepared
    assert [recording.speaker_id for recording in recordings] == ["S01", "S01"]
    assert any("sin audio local" in note for note in notes)
    assert any("S02: 0" in note for note in notes)


def test_run_evaluation_with_fake_engine_writes_csv_and_summary(
    tmp_path: Path,
) -> None:
    data_dir = tmp_path / "data"
    _write_dataset(data_dir, speaker_rows=2)
    prepared = prepare_dataset(data_dir, allow_incomplete=True)
    assert prepared is not None
    recordings, notes = prepared
    engine = FakeEngine(
        "fake",
        {"mama_mama.wav": "Mamá.", "rata_lata.wav": "Rata."},
    )
    status_messages: list[str] = []
    out_dir = tmp_path / "out"

    results = run_evaluation(
        recordings,
        [engine],
        out_dir,
        notes=notes,
        status_fn=status_messages.append,
    )

    assert engine.loaded is True
    assert len(engine.calls) == 2
    assert [call[1] for call in engine.calls] == ["mamá", "rata"]
    rows = results["fake"]
    assert [row.decision for row in rows] == ["acierto", "acierto"]
    assert rows[1].texto_normalizado == "rata"
    assert rows[1].es_correcto is False

    csv_path = out_dir / "fake.csv"
    assert csv_path.is_file()
    with csv_path.open("r", encoding="utf-8", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        assert tuple(reader.fieldnames or ()) == CSV_COLUMNS
        csv_rows = list(reader)
    assert len(csv_rows) == 2
    assert csv_rows[0]["texto_reconocido"] == "Mamá."
    assert csv_rows[0]["lexicalidad"] == "-"
    assert csv_rows[1]["lexicalidad"] == "palabra"
    assert csv_rows[0]["avg_logprob"] == "-0.500000"
    assert csv_rows[1]["decision"] == "acierto"

    summary = (out_dir / "summary.md").read_text(encoding="utf-8")
    assert "## Tabla principal" in summary
    assert "FAR (IC 95 %)" in summary
    assert "Ítems de error aceptados" in summary
    assert "Grabaciones de error aceptadas" in summary
    assert "| fake |" in summary
    assert "### Por lexicalidad" in summary
    assert "| fake | palabra |" in summary
    assert "## Ejemplos reveladores" in summary
    assert "autocorregido" in summary
    assert any("Cargando motor fake" in message for message in status_messages)


def test_write_results_csv_round_trip_with_empty_optional_fields(
    tmp_path: Path,
) -> None:
    data_dir = tmp_path / "data"
    _write_dataset(data_dir, speaker_rows=2)
    prepared = prepare_dataset(data_dir, allow_incomplete=True)
    assert prepared is not None
    recordings, _notes = prepared
    engine = FakeEngine("fake", {"mama_mama.wav": "", "rata_lata.wav": "lata"})
    results = run_evaluation(recordings, [engine], tmp_path / "run")

    path = tmp_path / "manual.csv"
    write_results_csv(path, results["fake"])

    with path.open("r", encoding="utf-8", newline="") as csv_file:
        rows = list(csv.DictReader(csv_file))
    assert rows[0]["texto_normalizado"] == ""
    assert rows[0]["cer"] == "1.000000"
    assert rows[0]["decision"] == "error"
