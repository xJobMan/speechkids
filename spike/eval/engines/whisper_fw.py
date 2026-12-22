from dataclasses import dataclass
from pathlib import Path
from typing import Any

from eval.engines.base import ASREngine, EngineOutput

SPEC_INITIAL_PROMPT_TEMPLATE = (
    "prueba de pronunciación infantil, palabra aislada {palabra}"
)
NEUTRAL_INITIAL_PROMPT = "Palabra aislada en español."

SAMPLE_RATE = 16000
_MODEL_CACHE: dict[str, Any] = {}


@dataclass(frozen=True)
class WhisperSpec:
    name: str
    model_size: str
    prompt_template: str | None = None


ENGINE_SPECS: dict[str, WhisperSpec] = {
    "fw-base": WhisperSpec(name="fw-base", model_size="base"),
    "fw-base-prompt-objetivo": WhisperSpec(
        name="fw-base-prompt-objetivo",
        model_size="base",
        prompt_template=SPEC_INITIAL_PROMPT_TEMPLATE,
    ),
    "fw-base-prompt-neutro": WhisperSpec(
        name="fw-base-prompt-neutro",
        model_size="base",
        prompt_template=NEUTRAL_INITIAL_PROMPT,
    ),
    "fw-small": WhisperSpec(name="fw-small", model_size="small"),
    "fw-small-prompt-objetivo": WhisperSpec(
        name="fw-small-prompt-objetivo",
        model_size="small",
        prompt_template=SPEC_INITIAL_PROMPT_TEMPLATE,
    ),
}
ENGINE_NAMES = tuple(ENGINE_SPECS)


def build_initial_prompt(template: str | None, palabra_objetivo: str) -> str | None:
    if template is None:
        return None
    return template.format(palabra=palabra_objetivo)


def _load_shared_model(model_size: str) -> Any:
    if model_size not in _MODEL_CACHE:
        from faster_whisper import WhisperModel

        _MODEL_CACHE[model_size] = WhisperModel(
            model_size,
            device="cpu",
            compute_type="int8",
        )
    return _MODEL_CACHE[model_size]


def _mean_segment_value(segments: list[Any], attribute: str) -> float | None:
    values = [
        float(value)
        for segment in segments
        if (value := getattr(segment, attribute, None)) is not None
    ]
    if not values:
        return None
    return sum(values) / len(values)


class WhisperFwEngine(ASREngine):
    def __init__(self, spec: WhisperSpec, model: Any | None = None) -> None:
        self.spec = spec
        self.name = spec.name
        self._model = model

    def load(self) -> None:
        if self._model is None:
            self._model = _load_shared_model(self.spec.model_size)

    def transcribe(self, audio_path: Path, palabra_objetivo: str) -> EngineOutput:
        import soundfile as sf

        audio, sample_rate = sf.read(
            audio_path,
            dtype="float32",
            always_2d=False,
        )
        if getattr(audio, "ndim", 1) > 1:
            audio = audio[:, 0]
        if sample_rate != SAMPLE_RATE:
            raise ValueError(
                f"Se esperaba audio a {SAMPLE_RATE} Hz y se recibió {sample_rate} Hz: "
                f"{audio_path}."
            )

        if self._model is None:
            self.load()
        assert self._model is not None

        segments, _info = self._model.transcribe(
            audio,
            language="es",
            temperature=0.0,
            condition_on_previous_text=False,
            vad_filter=False,
            initial_prompt=build_initial_prompt(
                self.spec.prompt_template,
                palabra_objetivo,
            ),
        )
        segment_list = list(segments)
        text = " ".join(
            (segment.text or "").strip()
            for segment in segment_list
            if (segment.text or "").strip()
        ).strip()
        return EngineOutput(
            text=text,
            avg_logprob=_mean_segment_value(segment_list, "avg_logprob"),
            no_speech_prob=_mean_segment_value(segment_list, "no_speech_prob"),
        )


def create_engine(name: str) -> WhisperFwEngine:
    if name not in ENGINE_SPECS:
        raise ValueError(f"Motor desconocido: {name}.")
    return WhisperFwEngine(ENGINE_SPECS[name])
