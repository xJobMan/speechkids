import math
import statistics
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from eval.normalize import normalize_text

WILSON_Z_95 = 1.959963984540054


@dataclass(frozen=True)
class EvaluationRow:
    speaker_id: str
    archivo: str
    palabra_objetivo: str
    produccion_real: str
    categoria: str
    fonema_objetivo: str
    lexicalidad: str
    texto_reconocido: str
    texto_normalizado: str
    cer: float
    decision: str
    es_correcto: bool
    latencia_s: float
    avg_logprob: float | None = None
    no_speech_prob: float | None = None


@dataclass(frozen=True)
class ConfusionMatrix:
    tp: int
    fp: int
    fn: int
    tn: int


@dataclass(frozen=True)
class MetricsSummary:
    n: int
    errores_reales: int
    correctos_reales: int
    confusion: ConfusionMatrix
    far: float | None
    frr: float | None
    precision: float | None
    recall: float | None
    exactitud: float | None
    tasa_autocorreccion: float | None
    tasa_fiel: float | None
    tasa_otros: float | None
    autocorreccion_n: int
    fiel_n: int
    otros_n: int
    latencia_mediana_s: float | None
    latencia_p95_s: float | None
    far_ic95: tuple[float, float] | None = None
    frr_ic95: tuple[float, float] | None = None
    errores_aceptados: int = 0
    items_error_aceptados: int = 0


def safe_divide(numerator: float, denominator: float) -> float | None:
    if denominator == 0:
        return None
    return numerator / denominator


def wilson_interval(
    successes: int,
    total: int,
    z: float = WILSON_Z_95,
) -> tuple[float, float] | None:
    if total <= 0:
        return None
    if successes < 0 or successes > total:
        raise ValueError("successes debe estar entre 0 y total.")
    proportion = successes / total
    denominator = 1 + z * z / total
    center = (proportion + z * z / (2 * total)) / denominator
    margin = (
        z
        * math.sqrt((proportion * (1 - proportion) + z * z / (4 * total)) / total)
        / denominator
    )
    return max(0.0, center - margin), min(1.0, center + margin)


def percentile(values: Sequence[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * fraction
    lower_index = int(position)
    upper_index = min(lower_index + 1, len(ordered) - 1)
    weight = position - lower_index
    return ordered[lower_index] * (1 - weight) + ordered[upper_index] * weight


def autocorrection_kind(row: EvaluationRow) -> str:
    if row.es_correcto:
        return "no_aplica"
    target = normalize_text(row.palabra_objetivo)
    if row.texto_normalizado == target:
        return "autocorregido"
    production = normalize_text(row.produccion_real)
    if row.texto_normalizado == production:
        return "fiel"
    return "otro"


def compute_metrics(rows: Sequence[EvaluationRow]) -> MetricsSummary:
    n = len(rows)
    errors = [row for row in rows if not row.es_correcto]
    correct = [row for row in rows if row.es_correcto]

    tp = sum(1 for row in errors if row.decision == "error")
    accepted_errors = [row for row in errors if row.decision == "acierto"]
    fn = len(accepted_errors)
    fp = sum(1 for row in correct if row.decision == "error")
    tn = sum(1 for row in correct if row.decision == "acierto")
    confusion = ConfusionMatrix(tp=tp, fp=fp, fn=fn, tn=tn)
    accepted_items = {
        (row.palabra_objetivo, row.produccion_real) for row in accepted_errors
    }

    autocorregidos = sum(
        1 for row in errors if autocorrection_kind(row) == "autocorregido"
    )
    fieles = sum(1 for row in errors if autocorrection_kind(row) == "fiel")
    otros = len(errors) - autocorregidos - fieles

    latencies = [row.latencia_s for row in rows]
    return MetricsSummary(
        n=n,
        errores_reales=len(errors),
        correctos_reales=len(correct),
        confusion=confusion,
        far=safe_divide(fn, len(errors)),
        frr=safe_divide(fp, len(correct)),
        precision=safe_divide(tp, tp + fp),
        recall=safe_divide(tp, tp + fn),
        exactitud=safe_divide(tp + tn, n),
        tasa_autocorreccion=safe_divide(autocorregidos, len(errors)),
        tasa_fiel=safe_divide(fieles, len(errors)),
        tasa_otros=safe_divide(otros, len(errors)),
        autocorreccion_n=autocorregidos,
        fiel_n=fieles,
        otros_n=otros,
        latencia_mediana_s=statistics.median(latencies) if latencies else None,
        latencia_p95_s=percentile(latencies, 0.95),
        far_ic95=wilson_interval(fn, len(errors)),
        frr_ic95=wilson_interval(fp, len(correct)),
        errores_aceptados=fn,
        items_error_aceptados=len(accepted_items),
    )


def grouped_metrics(
    rows: Sequence[EvaluationRow],
    key: Callable[[EvaluationRow], str],
    allowed_keys: Sequence[str] | None = None,
) -> dict[str, MetricsSummary]:
    groups: dict[str, list[EvaluationRow]] = {}
    for row in rows:
        group_key = key(row)
        groups.setdefault(group_key, []).append(row)
    ordered_keys = list(allowed_keys) if allowed_keys is not None else sorted(groups)
    return {
        group_key: compute_metrics(groups[group_key])
        for group_key in ordered_keys
        if group_key in groups
    }
