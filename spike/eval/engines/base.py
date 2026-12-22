from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class EngineOutput:
    text: str
    avg_logprob: float | None = None
    no_speech_prob: float | None = None


class ASREngine(ABC):
    name: str

    def load(self) -> None:
        return None

    @abstractmethod
    def transcribe(self, audio_path: Path, palabra_objetivo: str) -> EngineOutput:
        raise NotImplementedError
