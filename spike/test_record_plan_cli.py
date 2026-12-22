from pathlib import Path
from typing import Any

import record
from test_record import _fake_write, _install_fake_sounddevice


def _write_two_plans(tmp_path: Path) -> tuple[Path, Path]:
    plan1 = tmp_path / "plan1.csv"
    plan1.write_text(
        "palabra_objetivo,produccion_real,categoria,fonema,error_esperado,"
        "lexicalidad\n"
        "rata,rata,correcto,R,-,-\n",
        encoding="utf-8",
    )
    plan2 = tmp_path / "plan2.csv"
    plan2.write_text(
        "palabra_objetivo,produccion_real,categoria,fonema_objetivo,"
        "error_esperado,lexicalidad\n"
        "libro,libro,correcto,R,-,-\n"
        "libro,libo,omision,R,r omitida,pseudopalabra\n",
        encoding="utf-8",
    )
    return plan1, plan2


def test_sync_manifest_preserves_rows_from_other_plan_for_same_speaker(
    tmp_path: Path,
) -> None:
    plan1, plan2 = _write_two_plans(tmp_path)
    data_dir = tmp_path / "data"
    entries1 = record.load_plan(plan1)
    entries2 = record.load_plan(plan2)
    for entry in [entries1[0], *entries2]:
        path = record.audio_path(data_dir, "S01", entry)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"audio")
    record.sync_manifest_with_disk(
        data_dir, record.manifest_path_for(data_dir), "S01", entries1
    )

    completed = record.sync_manifest_with_disk(
        data_dir, record.manifest_path_for(data_dir), "S01", entries2
    )

    assert completed == entries2
    rows = record.load_manifest(record.manifest_path_for(data_dir))
    assert {row["archivo"] for row in rows} == {
        "audio/S01/rata_rata.wav",
        "audio/S01/libro_libro.wav",
        "audio/S01/libro_libo.wav",
    }
    libro_libo = next(row for row in rows if row["produccion_real"] == "libo")
    assert libro_libo["lexicalidad"] == "pseudopalabra"


def test_run_session_resumes_per_plan_without_touching_other_plan(
    tmp_path: Path,
) -> None:
    plan1, plan2 = _write_two_plans(tmp_path)
    data_dir = tmp_path / "data"
    entries1 = record.load_plan(plan1)
    entries2 = record.load_plan(plan2)
    for entry in [entries1[0], *entries2]:
        path = record.audio_path(data_dir, "S01", entry)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"audio")

    counts = record.run_session(
        "S01",
        plan_path=plan1,
        data_dir=data_dir,
        input_fn=lambda _prompt: "",
        output_fn=lambda _message: None,
        record_fn=lambda _input_fn: [],
        play_fn=lambda _path: None,
        write_fn=_fake_write,
    )

    assert counts["already_done"] == 1
    assert counts["saved"] == 0
    manifest_path = record.manifest_path_for(data_dir)
    assert len(record.load_manifest(manifest_path)) == 1
    record.sync_manifest_with_disk(data_dir, manifest_path, "S01", entries2)
    assert len(record.load_manifest(manifest_path)) == 3


def test_main_passes_custom_plan_path(
    monkeypatch: Any,
    capsys: Any,
    tmp_path: Path,
) -> None:
    _install_fake_sounddevice(monkeypatch)
    calls: list[tuple[str, dict[str, Any]]] = []
    monkeypatch.setattr(record, "require_consent", lambda: True)

    def fake_run_session(speaker_id: str, **kwargs: Any) -> dict[str, int]:
        calls.append((speaker_id, kwargs))
        return {"saved": 0, "skipped": 0, "errors": 0, "already_done": 0}

    monkeypatch.setattr(record, "run_session", fake_run_session)
    custom_plan = tmp_path / "plan_ronda2.csv"

    exit_code = record.main(
        ["S00", "--plan", str(custom_plan), "--device", "Micrófono USB"]
    )

    assert exit_code == 0
    assert calls == [("S00", {"plan_path": custom_plan, "device": 1})]
    assert "Dispositivo de entrada: Micrófono USB" in capsys.readouterr().out
