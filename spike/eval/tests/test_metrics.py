import pytest

from eval.metrics import (
    EvaluationRow,
    compute_metrics,
    grouped_metrics,
    percentile,
    wilson_interval,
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
    lexicalidad: str = "palabra",
    latencia_s: float = 0.5,
) -> EvaluationRow:
    return EvaluationRow(
        speaker_id=speaker_id,
        archivo=f"audio/{speaker_id}/{palabra_objetivo}_{produccion_real}.wav",
        palabra_objetivo=palabra_objetivo,
        produccion_real=produccion_real,
        categoria=categoria,
        fonema_objetivo=fonema_objetivo,
        lexicalidad=lexicalidad,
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


def test_wilson_interval_known_cases() -> None:
    assert wilson_interval(0, 0) is None
    assert wilson_interval(0, 10) == pytest.approx((0.0, 0.27753), abs=1e-5)
    assert wilson_interval(10, 10) == pytest.approx((0.72247, 1.0), abs=1e-5)
    assert wilson_interval(5, 10) == pytest.approx((0.23659, 0.76341), abs=1e-5)
    assert wilson_interval(3, 75) == pytest.approx((0.01370, 0.11113), abs=1e-4)
    with pytest.raises(ValueError, match="successes"):
        wilson_interval(2, 1)


def test_summary_includes_wilson_and_distinct_accepted_error_items() -> None:
    rows = [
        _row(
            es_correcto=True,
            decision="acierto",
            texto_normalizado="rata",
            lexicalidad="-",
        ),
        _row(
            es_correcto=False,
            decision="acierto",
            texto_normalizado="rata",
            palabra_objetivo="rata",
            produccion_real="lata",
            speaker_id="S01",
        ),
        _row(
            es_correcto=False,
            decision="acierto",
            texto_normalizado="rata",
            palabra_objetivo="rata",
            produccion_real="lata",
            speaker_id="S02",
        ),
        _row(
            es_correcto=False,
            decision="acierto",
            texto_normalizado="caracol",
            palabra_objetivo="caracol",
            produccion_real="caraco",
            speaker_id="S01",
            lexicalidad="pseudopalabra",
        ),
        _row(es_correcto=False, decision="error", texto_normalizado="lata"),
    ]

    summary = compute_metrics(rows)

    assert summary.far == pytest.approx(3 / 4)
    assert summary.far_ic95 == wilson_interval(3, 4)
    assert summary.frr == 0.0
    assert summary.frr_ic95 == wilson_interval(0, 1)
    assert summary.errores_aceptados == 3
    assert summary.items_error_aceptados == 2
    by_lexicalidad = grouped_metrics(rows, lambda row: row.lexicalidad)
    assert by_lexicalidad["palabra"].n == 3
    assert by_lexicalidad["pseudopalabra"].n == 1
