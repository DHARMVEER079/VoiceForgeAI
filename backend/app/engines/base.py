from abc import ABC, abstractmethod
from typing import List, Dict, Any
from pathlib import Path

class TTSEngine(ABC):
    @property
    @abstractmethod
    def id(self) -> str:
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @abstractmethod
    def get_supported_languages(self) -> List[Dict[str, str]]:
        pass

    @abstractmethod
    async def analyze_reference(self, audio_paths: List[str]) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def generate_segment(self, text: str, voice_profile: Dict[str, Any], language: str,
                               speed: float, pitch: float, emotion: str, style: str, output_path: str) -> float:
        pass
