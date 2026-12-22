from collections.abc import Mapping, Sequence

from eval.dataset import Recording, count_by_speaker
from eval.metrics import (
    EvaluationRow,
    MetricsSummary,
    autocorrection_kind,
    compute_metrics,
    grouped_metrics,
)
from eval.system_info import format_bytes

FONEMA_ORDER = ("R", "S", "L", "Neutro")
CATEGORY_ORDER = ("sustitucion", "omision")
LEXICALIDAD_ORDER = ("-", "palabra", "pseudopalabra")
EXAMPLE_PRIORITY = {"autocorregido": 0, "fiel": 1, "otro": 2}
EXAMPLE_LABELS = {
    "autocorregido": "autocorregido",
    "fiel": "fiel a producción",
    "otro": "otro",
}


def format_rate(value: float | None) -> str:
    if value is None:
        return "—"
    return f"{value * 100:.1f} %"


def format_rate_with_interval(
    value: float | None,
    interval: tuple[float, float] | None,
) -> str:
    if value is None:
        return "—"
    if interval is None:
        return format_rate(value)
    lower, upper = interval
    return f"{format_rate(value)} [{lower * 100:.1f}–{upper * 100:.1f}]"


def format_seconds(value: float | None) -> str:
    if value is None:
        return "—"
    return f"{value:.3f}"


def format_cer(value: float) -> str:
    return f"{value:.3f}"


def md_escape(text: str) -> str:
    if not text:
        return "(vacío)"
    return " ".join(text.replace("|", "\\|").split())


def select_revealing_examples(
    rows: Sequence[EvaluationRow],
    limit: int = 10,
) -> list[EvaluationRow]:
    errors = [row for row in rows if not row.es_correcto]

    def priority(row: EvaluationRow) -> tuple[int, str, str, str, str]:
        return (
            EXAMPLE_PRIORITY[autocorrection_kind(row)],
            row.speaker_id,
            row.palabra_objetivo,
            row.produccion_real,
            row.archivo,
        )

    return sorted(errors, key=priority)[:limit]


def _metrics_cells(summary: MetricsSummary) -> list[str]:
    return [
        str(summary.n),
        str(summary.errores_reales),
        format_rate(summary.far),
        format_rate(summary.frr),
        format_rate(summary.precision),
        format_rate(summary.recall),
        format_rate(summary.exactitud),
        format_rate(summary.tasa_autocorreccion),
        format_rate(summary.tasa_fiel),
        format_rate(summary.tasa_otros),
        format_seconds(summary.latencia_mediana_s),
        format_seconds(summary.latencia_p95_s),
    ]


def _main_table(results_by_engine: Mapping[str, Sequence[EvaluationRow]]) -> list[str]:
    headers = [
        "Motor",
        "N",
        "Errores reales",
        "FAR (IC 95 %)",
        "FRR (IC 95 %)",
        "Precisión",
        "Recall",
        "Exactitud",
        "Autocorrección",
        "Fiel",
        "Otros",
        "Ítems de error aceptados",
        "Grabaciones de error aceptadas",
        "Latencia mediana (s)",
        "Latencia p95 (s)",
    ]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for engine_name, rows in results_by_engine.items():
        summary = compute_metrics(rows)
        cells = [
            engine_name,
            str(summary.n),
            str(summary.errores_reales),
            format_rate_with_interval(summary.far, summary.far_ic95),
            format_rate_with_interval(summary.frr, summary.frr_ic95),
            format_rate(summary.precision),
            format_rate(summary.recall),
            format_rate(summary.exactitud),
            format_rate(summary.tasa_autocorreccion),
            format_rate(summary.tasa_fiel),
            format_rate(summary.tasa_otros),
            str(summary.items_error_aceptados),
            str(summary.errores_aceptados),
            format_seconds(summary.latencia_mediana_s),
            format_seconds(summary.latencia_p95_s),
        ]
        lines.append("| " + " | ".join(cells) + " |")
    return lines


def _confusion_tables(
    results_by_engine: Mapping[str, Sequence[EvaluationRow]],
) -> list[str]:
    lines: list[str] = []
    for engine_name, rows in results_by_engine.items():
        summary = compute_metrics(rows)
        matrix = summary.confusion
        lines.extend(
            [
                f"### {engine_name}",
                "",
                "| Verdad \\ Decisión | error | acierto |",
                "| --- | ---: | ---: |",
                f"| Error real | {matrix.tp} | {matrix.fn} |",
                f"| Correcto real | {matrix.fp} | {matrix.tn} |",
                "",
            ]
        )
    return lines


def _breakdown_table(
    results_by_engine: Mapping[str, Sequence[EvaluationRow]],
    group_title: str,
    key_name: str,
    key_getter,
    allowed_keys: Sequence[str] | None = None,
) -> list[str]:
    headers = [
        "Motor",
        key_name,
        "N",
        "Errores reales",
        "FAR",
        "FRR",
        "Precisión",
        "Recall",
        "Exactitud",
        "Autocorrección",
        "Fiel",
        "Otros",
        "Latencia mediana (s)",
        "Latencia p95 (s)",
    ]
    lines = [
        f"### {group_title}",
        "",
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for engine_name, rows in results_by_engine.items():
        groupings = grouped_metrics(rows, key_getter, allowed_keys)
        for group_key, summary in groupings.items():
            cells = [engine_name, group_key, *_metrics_cells(summary)]
            lines.append("| " + " | ".join(cells) + " |")
    lines.append("")
    return lines


def _examples_section(
    results_by_engine: Mapping[str, Sequence[EvaluationRow]],
) -> list[str]:
    lines: list[str] = ["## Ejemplos reveladores", ""]
    for engine_name, rows in results_by_engine.items():
        lines.extend([f"### {engine_name}", ""])
        examples = select_revealing_examples(rows)
        if not examples:
            lines.extend(["Sin grabaciones con error real.", ""])
            continue
        lines.extend(
            [
                (
                    "| Hablante | Palabra objetivo | Producción real | Categoría | "
                    "Transcripción | Normalizado | Decisión | CER | Comportamiento |"
                ),
                "| --- | --- | --- | --- | --- | --- | --- | ---: | --- |",
            ]
        )
        for row in examples:
            kind = autocorrection_kind(row)
            lines.append(
                "| "
                + " | ".join(
                    [
                        row.speaker_id,
                        md_escape(row.palabra_objetivo),
                        md_escape(row.produccion_real),
                        row.categoria,
                        md_escape(row.texto_reconocido),
                        md_escape(row.texto_normalizado),
                        row.decision,
                        format_cer(row.cer),
                        EXAMPLE_LABELS[kind],
                    ]
                )
                + " |"
            )
        lines.append("")
    return lines


def render_summary(
    results_by_engine: Mapping[str, Sequence[EvaluationRow]],
    *,
    recordings: Sequence[Recording],
    system_info: Mapping[str, str],
    peak_ram_bytes: int | None,
    generated_at: str,
    notes: Sequence[str] = (),
) -> str:
    speakers = count_by_speaker(list(recordings))
    speaker_text = ", ".join(
        f"{speaker_id} ({count})" for speaker_id, count in speakers.items()
    )
    lines: list[str] = [
        "# Resumen de evaluación de motores ASR",
        "",
        f"- Fecha de evaluación: {generated_at}",
        f"- Grabaciones evaluadas: {len(recordings)}",
        f"- Hablantes evaluados: {speaker_text}",
        f"- Pico de RAM del proceso: {format_bytes(peak_ram_bytes)}",
    ]
    lines.extend(f"- {note}" for note in notes)
    lines.extend(["", "## Entorno", ""])
    lines.extend(f"- {key}: {value}" for key, value in system_info.items())
    lines.extend(["", "## Tabla principal", ""])
    lines.extend(_main_table(results_by_engine))
    lines.extend(["", "## Matrices de confusión", ""])
    lines.extend(_confusion_tables(results_by_engine))
    lines.extend(["## Desgloses", ""])
    lines.extend(
        _breakdown_table(
            results_by_engine,
            "Por fonema",
            "Fonema",
            lambda row: row.fonema_objetivo,
            FONEMA_ORDER,
        )
    )
    lines.extend(
        _breakdown_table(
            results_by_engine,
            "Por categoría de error",
            "Categoría",
            lambda row: row.categoria,
            CATEGORY_ORDER,
        )
    )
    lines.extend(
        _breakdown_table(
            results_by_engine,
            "Por lexicalidad",
            "Lexicalidad",
            lambda row: row.lexicalidad,
            LEXICALIDAD_ORDER,
        )
    )
    lines.extend(
        _breakdown_table(
            results_by_engine,
            "Por hablante",
            "Hablante",
            lambda row: row.speaker_id,
        )
    )
    lines.extend(_examples_section(results_by_engine))
    return "\n".join(lines).rstrip() + "\n"
