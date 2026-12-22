import pytest

from eval.metrics import (
    EvaluationRow,
    compute_metrics,
    grouped_metrics,
    percentile,
)


def _row(
    *,
    es_correcto: bool,
    decision: str,
    texto_normalizado: str = "",
    palabra_objetivo: str = "rata",
    produccion_real: str = "lata",
    speaker_id: str = "S01",
    fonema_objetivo: str = "R",
    categoria: str = "sustitucion",
    latencia_s: float = 0.5,
) -> EvaluationRow:
    return EvaluationRow(
        speaker_id=speaker_id,
        archivo=f"audio/{speaker_id}/{palabra_objetivo}_{produccion_real}.wav",
        palabra_objetivo=palabra_objetivo,
        produccion_real=produccion_real,
        categoria=categoria,
        fonema_objetivo=fonema_objetivo,
        texto_reconocido=texto_normalizado,
        texto_normalizado=texto_normalizado,
        cer=0.0 if decision == "acierto" else 1.0,
        decision=decision,
        es_correcto=es_correcto,
        latencia_s=latencia_s,
    )


def test_far_frr_precision_recall_and_accuracy_with_synthetic_data() -> None:
    rows = [
        _row(es_correcto=True, decision="acierto", texto_normalizado="rata"),
        _row(es_correcto=True, decision="error", texto_normalizado="lata"),
        _row(es_correcto=False, decision="error", texto_normalizado="lata"),
        _row(es_correcto=False, decision="acierto", texto_normalizado="rata"),
    ]

    summary = compute_metrics(rows)

    assert summary.confusion.tp == 1
    assert summary.confusion.fp == 1
    assert summary.confusion.fn == 1
    assert summary.confusion.tn == 1
    assert summary.far == pytest.approx(0.5)
    assert summary.frr == pytest.approx(0.5)
    assert summary.precision == pytest.approx(0.5)
    assert summary.recall == pytest.approx(0.5)
    assert summary.exactitud == pytest.approx(0.5)
    assert summary.tasa_autocorreccion == pytest.approx(0.5)
    assert summary.tasa_fiel == pytest.approx(0.5)


def test_autocorrection_faithful_and_other_rates() -> None:
    rows = [
        _row(
            es_correcto=False,
            decision="acierto",
            texto_normalizado="rata",
            produccion_real="lata",
        ),
        _row(
            es_correcto=False,
            decision="error",
            texto_normalizado="lata",
            produccion_real="lata",
        ),
        _row(
            es_correcto=False,
            decision="error",
            texto_normalizado="pata",
            produccion_real="lata",
        ),
    ]

    summary = compute_metrics(rows)

    assert summary.autocorreccion_n == 1
    assert summary.fiel_n == 1
    assert summary.otros_n == 1
    assert summary.tasa_autocorreccion == pytest.approx(1 / 3)
    assert summary.tasa_fiel == pytest.approx(1 / 3)
    assert summary.tasa_otros == pytest.approx(1 / 3)


def test_undefined_rates_are_none_when_denominator_is_zero() -> None:
    summary = compute_metrics(
        [_row(es_correcto=True, decision="acierto", texto_normalizado="rata")]
    )

    assert summary.far is None
    assert summary.frr == 0.0
    assert summary.tasa_autocorreccion is None


def test_grouped_metrics_by_fonema_and_category() -> None:
    rows = [
        _row(
            es_correcto=True,
            decision="acierto",
            texto_normalizado="rata",
            fonema_objetivo="R",
            categoria="correcto",
        ),
        _row(
            es_correcto=False,
            decision="error",
            texto_normalizado="lata",
            fonema_objetivo="R",
            categoria="sustitucion",
        ),
        _row(
            es_correcto=False,
            decision="acierto",
            texto_normalizado="ol",
            palabra_objetivo="sol",
            produccion_real="ol",
            fonema_objetivo="S",
            categoria="omision",
        ),
    ]

    by_fonema = grouped_metrics(rows, lambda row: row.fonema_objetivo)
    by_category = grouped_metrics(
        rows,
        lambda row: row.categoria,
        allowed_keys=("sustitucion", "omision"),
    )

    assert by_fonema["R"].n == 2
    assert by_fonema["R"].far == 0.0
    assert by_fonema["S"].far == 1.0
    assert set(by_category) == {"sustitucion", "omision"}
    assert by_category["omision"].tasa_autocorreccion == 0.0
    assert by_category["omision"].tasa_fiel == 1.0


def test_percentile_interpolates() -> None:
    assert percentile([1.0, 2.0, 3.0, 4.0, 5.0], 0.95) == pytest.approx(4.8)
    assert percentile([], 0.5) is None
