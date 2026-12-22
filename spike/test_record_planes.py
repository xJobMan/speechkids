from pathlib import Path

import pytest

import record

PLAN1_PATH = Path(__file__).parent / "plan_grabacion.csv"
PLAN2_PATH = Path(__file__).parent / "plan_ronda2.csv"


def test_plan_grabacion_includes_lexicalidad_values() -> None:
    entries = record.load_plan(PLAN1_PATH)

    by_key = {
        (entry.palabra_objetivo, entry.produccion_real): entry for entry in entries
    }
    assert by_key[("rata", "rata")].lexicalidad == "-"
    assert by_key[("rata", "lata")].lexicalidad == "palabra"
    assert by_key[("lobo", "robo")].lexicalidad == "palabra"
    assert by_key[("ferrocarril", "fecocaril")].lexicalidad == "pseudopalabra"
    assert by_key[("caracol", "caraco")].lexicalidad == "pseudopalabra"
    assert sum(1 for entry in entries if entry.lexicalidad == "-") == 13
    assert sum(1 for entry in entries if entry.lexicalidad == "palabra") == 9
    assert sum(1 for entry in entries if entry.lexicalidad == "pseudopalabra") == 6


def test_plan_ronda2_reads_30_entries_with_fonema_objetivo_column() -> None:
    entries = record.load_plan(PLAN2_PATH)

    assert len(entries) == 30
    assert entries[0] == record.PlanEntry("libro", "libro", "correcto", "R", "-", "-")
    assert entries[1] == record.PlanEntry(
        "libro", "libo", "omision", "R", "r omitida", "pseudopalabra"
    )
    assert entries[-1] == record.PlanEntry(
        "sandía", "tandía", "sustitucion", "S", "s->t", "pseudopalabra"
    )
    assert sum(1 for entry in entries if entry.lexicalidad == "pseudopalabra") == 15
    assert sum(1 for entry in entries if entry.lexicalidad == "-") == 15
    assert record.audio_filename(entries[-1]) == "sandia_tandia.wav"


def test_load_plan_rejects_missing_lexicalidad_column(tmp_path: Path) -> None:
    plan_path = tmp_path / "plan.csv"
    plan_path.write_text(
        "palabra_objetivo,produccion_real,categoria,fonema,error_esperado\n"
        "rata,rata,correcto,R,-\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="lexicalidad"):
        record.load_plan(plan_path)


def test_load_plan_rejects_invalid_lexicalidad(tmp_path: Path) -> None:
    plan_path = tmp_path / "plan.csv"
    plan_path.write_text(
        "palabra_objetivo,produccion_real,categoria,fonema,error_esperado,"
        "lexicalidad\n"
        "rata,lata,sustitucion,R,r->l,inventada\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Lexicalidad no válida"):
        record.load_plan(plan_path)


def test_legacy_manifest_fills_lexicalidad_by_key(tmp_path: Path) -> None:
    manifest_path = tmp_path / "manifest.csv"
    manifest_path.write_text(
        "speaker_id,archivo,palabra_objetivo,produccion_real,categoria,"
        "fonema_objetivo,error_esperado,duracion_s,pico_dbfs\n"
        "S01,audio/S01/rata_rata.wav,rata,rata,correcto,R,-,1.20,-12.0\n"
        "S01,audio/S01/rata_lata.wav,rata,lata,sustitucion,R,r->l,1.10,-13.0\n"
        "S01,audio/S01/sol_ol.wav,sol,ol,omision,S,s omitida,1.00,-14.0\n",
        encoding="utf-8",
    )

    rows = record.load_manifest(manifest_path)

    assert [row["lexicalidad"] for row in rows] == ["-", "palabra", "pseudopalabra"]
    assert rows[0]["duracion_s"] == "1.20"
    record.write_manifest(manifest_path, rows)
    assert "lexicalidad" in manifest_path.read_text(encoding="utf-8").splitlines()[0]
