from pathlib import Path

import pytest

from eval.dataset import (
    DEFAULT_PLAN_PATHS,
    EXPECTED_RECORDINGS_PER_SPEAKER,
    count_by_speaker,
    expected_recordings_per_speaker,
    incomplete_speakers,
    load_manifest,
    load_plan_pairs,
    missing_audio,
)


def _write_manifest(path: Path) -> None:
    path.write_text(
        "speaker_id,archivo,palabra_objetivo,produccion_real,categoria,"
        "fonema_objetivo,error_esperado,lexicalidad\n"
        "S00,audio/S00/rata_rata.wav,rata,rata,correcto,R,-,-\n"
        "S01,audio/S01/mama_mama.wav,mamá,mamá,correcto,Neutro,-,-\n"
        "S01,audio/S01/rata_lata.wav,rata,lata,sustitucion,R,r->l,palabra\n",
        encoding="utf-8",
    )


def test_load_manifest_excludes_s00_and_keeps_accents(tmp_path: Path) -> None:
    manifest_path = tmp_path / "manifest.csv"
    _write_manifest(manifest_path)

    recordings = load_manifest(manifest_path, tmp_path)

    assert len(recordings) == 2
    assert [recording.speaker_id for recording in recordings] == ["S01", "S01"]
    assert recordings[0].palabra_objetivo == "mamá"
    assert recordings[0].produccion_real == "mamá"
    assert recordings[0].audio_path == tmp_path / "audio/S01/mama_mama.wav"
    assert recordings[0].lexicalidad == "-"
    assert recordings[1].lexicalidad == "palabra"
    assert recordings[0].es_correcto is True
    assert recordings[1].es_correcto is False


def test_manifest_requires_expected_columns(tmp_path: Path) -> None:
    manifest_path = tmp_path / "manifest.csv"
    manifest_path.write_text("speaker_id,archivo\nS01,a.wav\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Faltan columnas"):
        load_manifest(manifest_path, tmp_path)


def test_count_missing_and_incomplete_speakers(tmp_path: Path) -> None:
    manifest_path = tmp_path / "manifest.csv"
    _write_manifest(manifest_path)
    recordings = load_manifest(manifest_path, tmp_path)
    existing = tmp_path / recordings[0].archivo
    existing.parent.mkdir(parents=True)
    existing.write_bytes(b"audio")

    counts = count_by_speaker(recordings)

    assert counts == {"S01": 2}
    assert [recording.archivo for recording in missing_audio(recordings)] == [
        "audio/S01/rata_lata.wav"
    ]
    assert incomplete_speakers(counts) == {"S01": 2}
    assert incomplete_speakers({"S01": EXPECTED_RECORDINGS_PER_SPEAKER}) == {}
    assert incomplete_speakers({"S01": 28}, expected=28) == {}


def test_expected_count_comes_from_union_of_plans() -> None:
    assert expected_recordings_per_speaker() == 58
    assert EXPECTED_RECORDINGS_PER_SPEAKER == 58
    pairs = load_plan_pairs(DEFAULT_PLAN_PATHS)
    assert len(pairs) == 58
    assert len(set(pairs)) == 58


def test_expected_count_deduplicates_pairs_across_plans(tmp_path: Path) -> None:
    plan1 = tmp_path / "p1.csv"
    plan1.write_text(
        "palabra_objetivo,produccion_real\nrata,rata\n",
        encoding="utf-8",
    )
    plan2 = tmp_path / "p2.csv"
    plan2.write_text(
        "palabra_objetivo,produccion_real\nrata,rata\nlibro,libo\n",
        encoding="utf-8",
    )

    assert load_plan_pairs([plan1, plan2]) == [
        ("rata", "rata"),
        ("libro", "libo"),
    ]
    assert expected_recordings_per_speaker([plan1, plan2]) == 2
