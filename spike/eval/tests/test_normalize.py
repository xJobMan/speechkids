import pytest

from eval.normalize import compute_cer, evaluate_transcription, normalize_text


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("¡Rata!", "rata"),
        ("Mamá.", "mama"),
        (" Perro. ", "perro"),
        ("¿Ferrocarril?;", "ferrocarril"),
        ("  MUCHOS   espacios  ", "muchos espacios"),
        ("", ""),
        (None, ""),
    ],
)
def test_normalize_text(raw: str | None, expected: str) -> None:
    assert normalize_text(raw) == expected


def test_compute_cer_uses_normalized_strings() -> None:
    assert compute_cer("rata", "Rata.") == 0.0
    assert compute_cer("rata", "lata") == pytest.approx(0.25)
    assert compute_cer("perro", "pero") == pytest.approx(0.2)


def test_empty_transcription_has_cer_one_and_error_decision() -> None:
    assert compute_cer("rata", "") == 1.0
    evaluation = evaluate_transcription("rata", "  ¡!  ")

    assert evaluation.texto_normalizado == ""
    assert evaluation.cer == 1.0
    assert evaluation.decision == "error"


def test_exact_match_is_success() -> None:
    evaluation = evaluate_transcription("mamá", "¡Mama!")

    assert evaluation.texto_normalizado == "mama"
    assert evaluation.cer == 0.0
    assert evaluation.decision == "acierto"


def test_different_text_is_error() -> None:
    evaluation = evaluate_transcription("rata", "data")

    assert evaluation.texto_normalizado == "data"
    assert evaluation.cer == pytest.approx(0.25)
    assert evaluation.decision == "error"
