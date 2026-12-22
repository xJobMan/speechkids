import re
import unicodedata
from dataclasses import dataclass

from jiwer import process_characters

PUNCTUATION_PATTERN = re.compile(r"[¡!¿?.,;:]+")


@dataclass(frozen=True)
class TranscriptionEvaluation:
    texto_normalizado: str
    cer: float
    decision: str


def normalize_text(text: str | None) -> str:
    if not text:
        return ""
    decomposed = unicodedata.normalize("NFKD", str(text).lower())
    without_accents = "".join(
        character for character in decomposed if not unicodedata.combining(character)
    )
    without_punctuation = PUNCTUATION_PATTERN.sub("", without_accents)
    return " ".join(without_punctuation.split())


def compute_cer(palabra_objetivo: str, texto_reconocido: str) -> float:
    reference = normalize_text(palabra_objetivo)
    hypothesis = normalize_text(texto_reconocido)
    if not hypothesis:
        return 1.0
    if not reference:
        return 0.0
    if reference == hypothesis:
        return 0.0
    return float(process_characters(reference, hypothesis).cer)


def evaluate_transcription(
    palabra_objetivo: str,
    texto_reconocido: str,
) -> TranscriptionEvaluation:
    texto_normalizado = normalize_text(texto_reconocido)
    cer = compute_cer(palabra_objetivo, texto_reconocido)
    decision = "acierto" if cer == 0.0 else "error"
    return TranscriptionEvaluation(
        texto_normalizado=texto_normalizado,
        cer=cer,
        decision=decision,
    )
