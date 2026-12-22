import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from eval.engines.base import EngineOutput
from eval.engines.whisper_fw import (
    ENGINE_NAMES,
    ENGINE_SPECS,
    NEUTRAL_INITIAL_PROMPT,
    SPEC_INITIAL_PROMPT_TEMPLATE,
    WhisperFwEngine,
    build_initial_prompt,
)


class FakeSegment:
    def __init__(self, text: str) -> None:
        self.text = text
        self.avg_logprob = -0.25
        self.no_speech_prob = 0.01


class FakeModel:
    def __init__(self) -> None:
        self.calls: list[tuple[np.ndarray, dict[str, object]]] = []

    def transcribe(self, audio: np.ndarray, **kwargs: object):
        self.calls.append((audio, kwargs))
        return [FakeSegment(" Rata. ")], None


def _install_fake_soundfile(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_soundfile = SimpleNamespace(
        read=lambda *_args, **_kwargs: (
            np.ones(16000, dtype=np.float32) * 0.25,
            16000,
        )
    )
    monkeypatch.setitem(sys.modules, "soundfile", fake_soundfile)


def test_engine_names_and_spec_prompt_template() -> None:
    assert ENGINE_NAMES == (
        "fw-base",
        "fw-base-prompt-objetivo",
        "fw-base-prompt-neutro",
        "fw-small",
        "fw-small-prompt-objetivo",
    )
    assert SPEC_INITIAL_PROMPT_TEMPLATE == (
        "prueba de pronunciación infantil, palabra aislada {palabra}"
    )
    assert NEUTRAL_INITIAL_PROMPT == "Palabra aislada en español."


def test_build_initial_prompt_variants() -> None:
    assert build_initial_prompt(None, "rata") is None
    assert build_initial_prompt(SPEC_INITIAL_PROMPT_TEMPLATE, "mamá") == (
        "prueba de pronunciación infantil, palabra aislada mamá"
    )
    assert build_initial_prompt(NEUTRAL_INITIAL_PROMPT, "rata") == (
        "Palabra aislada en español."
    )


def test_whisper_engine_passes_spec_parameters(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake_soundfile(monkeypatch)
    model = FakeModel()
    engine = WhisperFwEngine(ENGINE_SPECS["fw-base-prompt-objetivo"], model=model)

    output = engine.transcribe(Path("clip.wav"), "mamá")

    assert isinstance(output, EngineOutput)
    assert output.text == "Rata."
    assert output.avg_logprob == pytest.approx(-0.25)
    assert output.no_speech_prob == pytest.approx(0.01)
    audio, kwargs = model.calls[0]
    assert audio.dtype == np.float32
    assert len(audio) == 16000
    assert kwargs == {
        "language": "es",
        "temperature": 0.0,
        "condition_on_previous_text": False,
        "vad_filter": False,
        "initial_prompt": ("prueba de pronunciación infantil, palabra aislada mamá"),
    }


def test_whisper_engine_without_prompt_sends_none(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake_soundfile(monkeypatch)
    model = FakeModel()
    engine = WhisperFwEngine(ENGINE_SPECS["fw-base"], model=model)

    engine.transcribe(Path("clip.wav"), "rata")

    assert model.calls[0][1]["initial_prompt"] is None


def test_whisper_engine_rejects_wrong_sample_rate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(
        sys.modules,
        "soundfile",
        SimpleNamespace(
            read=lambda *_args, **_kwargs: (np.ones(8000, dtype=np.float32), 8000)
        ),
    )
    engine = WhisperFwEngine(ENGINE_SPECS["fw-base"], model=FakeModel())

    with pytest.raises(ValueError, match="16000"):
        engine.transcribe(Path("clip.wav"), "rata")
