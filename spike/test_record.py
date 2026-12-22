import sys
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

import record

PLAN_PATH = Path(__file__).parent / "plan_grabacion.csv"


def _write_small_plan(plan_path: Path) -> None:
    plan_path.write_text(
        "palabra_objetivo,produccion_real,categoria,fonema,error_esperado,"
        "lexicalidad\n"
        "rata,rata,correcto,R,-,-\n"
        "perro,perro,correcto,R,-,-\n",
        encoding="utf-8",
    )


def _fake_write(path: Path, _audio: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"new-audio")


def _install_fake_sounddevice(monkeypatch: pytest.MonkeyPatch) -> None:
    devices = [
        {"name": "Altavoces", "max_input_channels": 0},
        {"name": "Micrófono USB", "max_input_channels": 2},
        {"name": "Micrófono de auriculares", "max_input_channels": 1},
    ]
    fake_sounddevice = SimpleNamespace(
        default=SimpleNamespace(device=(1, 4)),
        query_devices=lambda: devices,
    )
    monkeypatch.setitem(sys.modules, "sounddevice", fake_sounddevice)


def test_load_plan_reads_all_rows_and_fields() -> None:
    entries = record.load_plan(PLAN_PATH)

    assert len(entries) == 28
    assert entries[0] == record.PlanEntry("rata", "rata", "correcto", "R", "-", "-")
    assert entries[1] == record.PlanEntry(
        "rata", "lata", "sustitucion", "R", "r->l", "palabra"
    )
    assert entries[10] == record.PlanEntry(
        "ferrocarril",
        "fecocaril",
        "omision",
        "R",
        "r omitida",
        "pseudopalabra",
    )
    assert entries[-1] == record.PlanEntry(
        "gato", "gato", "correcto", "Neutro", "-", "-"
    )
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


def test_audio_filename_uses_ascii_without_accents() -> None:
    entry = record.PlanEntry("mamá", "mamá", "correcto", "Neutro", "-")

    assert record.audio_filename(entry) == "mama_mama.wav"
    assert record.audio_relative_path("S01", entry) == "audio/S01/mama_mama.wav"


def test_load_plan_rejects_ascii_filename_collisions(tmp_path: Path) -> None:
    plan_path = tmp_path / "plan.csv"
    plan_path.write_text(
        "palabra_objetivo,produccion_real,categoria,fonema,error_esperado,"
        "lexicalidad\n"
        "mamá,mamá,correcto,Neutro,-,-\n"
        "mama,mama,correcto,Neutro,-,-\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="nombre de archivo duplicado"):
        record.load_plan(plan_path)


@pytest.mark.parametrize("speaker_id", ["", "  ", "../S01", "S 01", "S/01"])
def test_invalid_speaker_id_is_rejected(speaker_id: str) -> None:
    with pytest.raises(ValueError):
        record.validate_speaker_id(speaker_id)


def test_manifest_row_has_expected_columns_and_values() -> None:
    entry = record.PlanEntry("rata", "lata", "sustitucion", "R", "r->l", "palabra")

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
        "lexicalidad": "palabra",
        "duracion_s": "",
        "pico_dbfs": "",
    }


def test_manifest_row_keeps_accents_and_adds_metrics() -> None:
    entry = record.PlanEntry("mamá", "mamá", "correcto", "Neutro", "-")
    metrics = record.AudioMetrics(duration_s=1.234, peak=0.5, peak_dbfs=-6.0206)

    row = record.build_manifest_row("S01", entry, metrics)

    assert row["archivo"] == "audio/S01/mama_mama.wav"
    assert row["palabra_objetivo"] == "mamá"
    assert row["produccion_real"] == "mamá"
    assert row["duracion_s"] == "1.23"
    assert row["pico_dbfs"] == "-6.0"


def test_analyze_audio_computes_duration_peak_and_dbfs() -> None:
    metrics = record.analyze_audio([0.5] * 8000)

    assert metrics.duration_s == pytest.approx(0.5)
    assert metrics.peak == pytest.approx(0.5)
    assert metrics.peak_dbfs == pytest.approx(-6.0206, abs=0.001)


def test_analyze_silence_has_zero_peak_and_negative_infinity_dbfs() -> None:
    metrics = record.analyze_audio([0.0] * 16000)

    assert metrics.duration_s == pytest.approx(1.0)
    assert metrics.peak == 0.0
    assert metrics.peak_dbfs == float("-inf")


def test_format_metrics_line() -> None:
    metrics = record.AudioMetrics(duration_s=1.2, peak=0.25, peak_dbfs=-12.0)

    assert record.format_metrics_line(metrics) == ("Duración 1.2 s · pico -12 dBFS")


def _metrics(
    duration_s: float = 1.0,
    peak: float = 0.5,
) -> record.AudioMetrics:
    return record.analyze_audio([peak] * round(duration_s * record.SAMPLE_RATE))


def test_assess_audio_blocks_near_silence_below_threshold() -> None:
    assessment = record.assess_audio(record.AudioMetrics(1.0, 0.0199, -34.0))

    assert assessment.blocked is True
    assert assessment.messages == (record.SILENCE_MESSAGE,)

    boundary = record.assess_audio(record.AudioMetrics(1.0, 0.02, -33.9794))
    assert boundary.blocked is False
    assert boundary.messages == ()


def test_assess_audio_warns_about_saturation_without_blocking() -> None:
    assessment = record.assess_audio(record.AudioMetrics(1.0, 0.99, -0.0873))

    assert assessment.blocked is False
    assert any("saturado" in message for message in assessment.messages)

    below = record.assess_audio(record.AudioMetrics(1.0, 0.989, -0.0961))
    assert below.messages == ()


@pytest.mark.parametrize(
    ("duration_s", "should_warn"),
    [(0.29, True), (0.3, False), (6.0, False), (6.01, True)],
)
def test_assess_audio_warns_about_duration_out_of_range(
    duration_s: float,
    should_warn: bool,
) -> None:
    assessment = record.assess_audio(_metrics(duration_s=duration_s, peak=0.5))

    assert assessment.blocked is False
    assert any("duración" in message for message in assessment.messages) is should_warn


def test_process_entry_blocks_silent_audio_and_only_allows_retry_or_skip(
    tmp_path: Path,
) -> None:
    entry = record.PlanEntry("rata", "rata", "correcto", "R", "-")
    data_dir = tmp_path / "data"
    manifest_path = record.manifest_path_for(data_dir)
    inputs = iter(["", "", "", "s"])
    messages: list[str] = []

    def fake_record(_input_fn: Callable[[str], str]) -> list[float]:
        return [0.005] * record.SAMPLE_RATE

    outcome = record.process_entry(
        data_dir,
        manifest_path,
        "S01",
        entry,
        input_fn=lambda _prompt: next(inputs),
        output_fn=messages.append,
        record_fn=fake_record,
        play_fn=lambda _path: None,
        write_fn=_fake_write,
    )

    assert outcome == "skipped"
    assert record.SILENCE_MESSAGE in messages
    assert any("Opción no válida" in message for message in messages)
    assert not record.audio_path(data_dir, "S01", entry).exists()
    assert not manifest_path.exists()


def test_process_entry_warns_but_allows_saving_short_audio(tmp_path: Path) -> None:
    entry = record.PlanEntry("rata", "rata", "correcto", "R", "-")
    data_dir = tmp_path / "data"
    manifest_path = record.manifest_path_for(data_dir)
    inputs = iter(["", ""])
    messages: list[str] = []

    def fake_record(_input_fn: Callable[[str], str]) -> list[float]:
        return [0.5] * 1600

    outcome = record.process_entry(
        data_dir,
        manifest_path,
        "S01",
        entry,
        input_fn=lambda _prompt: next(inputs),
        output_fn=messages.append,
        record_fn=fake_record,
        play_fn=lambda _path: None,
        write_fn=_fake_write,
    )

    assert outcome == "saved"
    assert any("Duración 0.1 s" in message for message in messages)
    assert any("Advertencia: duración" in message for message in messages)
    rows = record.load_manifest(manifest_path)
    assert len(rows) == 1
    assert rows[0]["duracion_s"] == "0.10"
    assert rows[0]["pico_dbfs"] == "-6.0"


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


def test_load_manifest_accepts_legacy_columns_and_sync_preserves_metrics(
    tmp_path: Path,
) -> None:
    entries = [record.PlanEntry("rata", "rata", "correcto", "R", "-")]
    data_dir = tmp_path / "data"
    manifest_path = record.manifest_path_for(data_dir)
    audio_file = record.audio_path(data_dir, "S01", entries[0])
    audio_file.parent.mkdir(parents=True)
    audio_file.write_bytes(b"audio")
    manifest_path.write_text(
        "speaker_id,archivo,palabra_objetivo,produccion_real,categoria,"
        "fonema_objetivo,error_esperado\n"
        "S01,audio/S01/rata_rata.wav,rata,rata,correcto,R,-\n",
        encoding="utf-8",
    )

    legacy_rows = record.load_manifest(manifest_path)
    assert legacy_rows[0]["duracion_s"] == ""
    assert legacy_rows[0]["pico_dbfs"] == ""
    assert legacy_rows[0]["lexicalidad"] == "-"

    record.write_manifest(
        manifest_path,
        [
            {
                **record.build_manifest_row("S01", entries[0]),
                "duracion_s": "1.25",
                "pico_dbfs": "-6.0",
            }
        ],
    )
    record.sync_manifest_with_disk(data_dir, manifest_path, "S01", entries)

    rows = record.load_manifest(manifest_path)
    assert rows[0]["duracion_s"] == "1.25"
    assert rows[0]["pico_dbfs"] == "-6.0"
    assert rows[0]["lexicalidad"] == "-"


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
        "palabra_objetivo,produccion_real,categoria,fonema,error_esperado,"
        "lexicalidad\n"
        "rata,rata,correcto,R,-,-\n",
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


def test_list_and_resolve_input_devices_without_microphone(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake_sounddevice(monkeypatch)

    devices = record.list_input_devices()

    assert devices == [
        record.InputDevice(1, "Micrófono USB", 2),
        record.InputDevice(2, "Micrófono de auriculares", 1),
    ]
    assert record.format_input_devices(devices) == (
        "1: Micrófono USB (2 canal(es))\n2: Micrófono de auriculares (1 canal(es))"
    )
    assert record.resolve_input_device() == devices[0]
    assert record.resolve_input_device("1") == devices[0]
    assert record.resolve_input_device("Micrófono usb") == devices[0]
    assert record.resolve_input_device("auriculares") == devices[1]

    with pytest.raises(ValueError, match="ambiguo"):
        record.resolve_input_device("micrófono")
    with pytest.raises(ValueError, match="No existe"):
        record.resolve_input_device("99")
    with pytest.raises(ValueError, match="No se encontró"):
        record.resolve_input_device("inexistente")


def test_list_devices_argument_prints_inputs_and_exits(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _install_fake_sounddevice(monkeypatch)

    exit_code = record.main(["--list-devices"])

    assert exit_code == 0
    output = capsys.readouterr().out
    assert "1: Micrófono USB (2 canal(es))" in output
    assert "Altavoces" not in output


def test_main_prints_selected_device_and_passes_its_index(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _install_fake_sounddevice(monkeypatch)
    calls: list[tuple[str, dict[str, Any]]] = []
    monkeypatch.setattr(record, "require_consent", lambda: True)

    def fake_run_session(speaker_id: str, **kwargs: Any) -> dict[str, int]:
        calls.append((speaker_id, kwargs))
        return {"saved": 0, "skipped": 0, "errors": 0, "already_done": 0}

    monkeypatch.setattr(record, "run_session", fake_run_session)

    exit_code = record.main(["S01", "--device", "Micrófono USB"])

    assert exit_code == 0
    assert calls == [("S01", {"device": 1, "plan_path": record.PLAN_PATH})]
    output = capsys.readouterr().out
    assert "Dispositivo de entrada: Micrófono USB (id 1)" in output


def test_main_rejects_unknown_device(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _install_fake_sounddevice(monkeypatch)

    exit_code = record.main(["S01", "--device", "inexistente"])

    assert exit_code == 2
    assert "Error al seleccionar el micrófono" in capsys.readouterr().err


def test_format_metrics_handles_empty_audio() -> None:
    metrics: Any = record.analyze_audio([])

    assert metrics.duration_s == 0.0
    assert metrics.peak == 0.0
    assert record.format_metrics_line(metrics) == ("Duración 0.0 s · pico -inf dBFS")
