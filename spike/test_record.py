from collections.abc import Callable
from pathlib import Path

import pytest

import record

PLAN_PATH = Path(__file__).parent / "plan_grabacion.csv"


def _write_small_plan(plan_path: Path) -> None:
    plan_path.write_text(
        "palabra_objetivo,produccion_real,categoria,fonema,error_esperado\n"
        "rata,rata,correcto,R,-\n"
        "perro,perro,correcto,R,-\n",
        encoding="utf-8",
    )


def test_load_plan_reads_all_rows_and_fields() -> None:
    entries = record.load_plan(PLAN_PATH)

    assert len(entries) == 28
    assert entries[0] == record.PlanEntry("rata", "rata", "correcto", "R", "-")
    assert entries[1] == record.PlanEntry("rata", "lata", "sustitucion", "R", "r->l")
    assert entries[-1] == record.PlanEntry("gato", "gato", "correcto", "Neutro", "-")
    counts = {
        fonema: sum(1 for entry in entries if entry.fonema == fonema)
        for fonema in ("R", "S", "L", "Neutro")
    }
    assert counts == {"R": 11, "S": 8, "L": 7, "Neutro": 2}


def test_audio_paths_follow_expected_structure(tmp_path: Path) -> None:
    entry = record.PlanEntry("rata", "lata", "sustitucion", "R", "r->l")

    assert record.audio_filename(entry) == "rata_lata.wav"
    assert record.audio_relative_path("S01", entry) == "audio/S01/rata_lata.wav"
    assert record.audio_path(tmp_path, "S01", entry) == (
        tmp_path / "audio" / "S01" / "rata_lata.wav"
    )


def test_audio_filename_preserves_accents() -> None:
    entry = record.PlanEntry("mamá", "mamá", "correcto", "Neutro", "-")

    assert record.audio_filename(entry) == "mamá_mamá.wav"


@pytest.mark.parametrize("speaker_id", ["", "  ", "../S01", "S 01", "S/01"])
def test_invalid_speaker_id_is_rejected(speaker_id: str) -> None:
    with pytest.raises(ValueError):
        record.validate_speaker_id(speaker_id)


def test_manifest_row_has_expected_columns_and_values() -> None:
    entry = record.PlanEntry("rata", "lata", "sustitucion", "R", "r->l")

    row = record.build_manifest_row("S01", entry)

    assert list(row.keys()) == list(record.MANIFEST_COLUMNS)
    assert row == {
        "speaker_id": "S01",
        "archivo": "audio/S01/rata_lata.wav",
        "palabra_objetivo": "rata",
        "produccion_real": "lata",
        "categoria": "sustitucion",
        "fonema_objetivo": "R",
        "error_esperado": "r->l",
    }


def test_consent_notice_requires_explicit_acceptance() -> None:
    messages: list[str] = []

    accepted = record.require_consent(
        input_fn=lambda _prompt: "s",
        output_fn=messages.append,
    )

    assert accepted is True
    assert messages == [record.CONSENT_NOTICE]
    assert (
        record.require_consent(
            input_fn=lambda _prompt: "n",
            output_fn=lambda _message: None,
        )
        is False
    )


def test_sync_manifest_skips_existing_audio_and_updates_manifest(
    tmp_path: Path,
) -> None:
    entries = [
        record.PlanEntry("rata", "rata", "correcto", "R", "-"),
        record.PlanEntry("perro", "perro", "correcto", "R", "-"),
    ]
    data_dir = tmp_path / "data"
    manifest_path = record.manifest_path_for(data_dir)
    existing_path = record.audio_path(data_dir, "S01", entries[0])
    existing_path.parent.mkdir(parents=True)
    existing_path.write_bytes(b"audio")
    record.write_manifest(
        manifest_path,
        [record.build_manifest_row("S02", entries[1])],
    )

    completed = record.sync_manifest_with_disk(
        data_dir,
        manifest_path,
        "S01",
        entries,
    )

    assert completed == [entries[0]]
    rows = record.load_manifest(manifest_path)
    assert {row["speaker_id"] for row in rows} == {"S01", "S02"}
    s01_rows = [row for row in rows if row["speaker_id"] == "S01"]
    assert len(s01_rows) == 1
    assert s01_rows[0]["archivo"] == "audio/S01/rata_rata.wav"
    assert s01_rows[0]["fonema_objetivo"] == "R"

    assert record.sync_manifest_with_disk(data_dir, manifest_path, "S01", entries) == [
        entries[0]
    ]
    assert len(record.load_manifest(manifest_path)) == 2


def test_run_session_resumes_without_rerecording(tmp_path: Path) -> None:
    plan_path = tmp_path / "plan.csv"
    _write_small_plan(plan_path)
    data_dir = tmp_path / "data"
    entries = record.load_plan(plan_path)
    done_path = record.audio_path(data_dir, "S01", entries[0])
    done_path.parent.mkdir(parents=True)
    done_path.write_bytes(b"existing")
    inputs = iter(["", "", ""])
    messages: list[str] = []
    recorded: list[str] = []

    def fake_record(input_fn: Callable[[str], str]) -> list[float]:
        recorded.append(input_fn("Grabando..."))
        return [0.1]

    def fake_write(path: Path, _audio: object) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"new-audio")

    counts = record.run_session(
        "S01",
        plan_path=plan_path,
        data_dir=data_dir,
        input_fn=lambda _prompt: next(inputs),
        output_fn=messages.append,
        record_fn=fake_record,
        play_fn=lambda _path: None,
        write_fn=fake_write,
    )

    assert counts == {"saved": 1, "skipped": 0, "errors": 0, "already_done": 1}
    assert len(recorded) == 1
    assert not any("Di: rata" in message for message in messages)
    assert any("Di: perro" in message for message in messages)
    assert len(record.load_manifest(record.manifest_path_for(data_dir))) == 2


def test_skip_does_not_mark_entry_as_done(tmp_path: Path) -> None:
    plan_path = tmp_path / "plan.csv"
    plan_path.write_text(
        "palabra_objetivo,produccion_real,categoria,fonema,error_esperado\n"
        "rata,rata,correcto,R,-\n",
        encoding="utf-8",
    )
    data_dir = tmp_path / "data"
    entries = record.load_plan(plan_path)
    inputs = iter(["", "", "s"])

    def fake_record(input_fn: Callable[[str], str]) -> list[float]:
        input_fn("Grabando...")
        return [0.1]

    def fake_write(path: Path, _audio: object) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"new-audio")

    counts = record.run_session(
        "S01",
        plan_path=plan_path,
        data_dir=data_dir,
        input_fn=lambda _prompt: next(inputs),
        output_fn=lambda _message: None,
        record_fn=fake_record,
        play_fn=lambda _path: None,
        write_fn=fake_write,
    )

    assert counts == {"saved": 0, "skipped": 1, "errors": 0, "already_done": 0}
    assert not record.audio_path(data_dir, "S01", entries[0]).exists()
    manifest_path = record.manifest_path_for(data_dir)
    assert not manifest_path.exists() or not record.load_manifest(manifest_path)
