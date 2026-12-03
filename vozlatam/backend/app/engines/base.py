from pathlib import Path
from typing import Protocol


class Engine(Protocol):
    """Interfaz común para motores de síntesis de voz."""

    name: str

    def is_ready(self) -> bool:
        """Verifica si el motor está listo para sintetizar."""
        ...

    async def synthesize(
        self,
        *,
        text: str,
        ref_wav: Path,
        ref_text: str,
        speed: float = 1.0,
        seed: int | None = None,
    ) -> bytes:
        """
        Sintetiza audio a partir de texto y referencia.

        Args:
            text: Texto a sintetizar (máx 500 chars en MVP).
            ref_wav: Ruta al archivo WAV de referencia.
            ref_text: Transcripción del audio de referencia.
            speed: Factor de velocidad (0.5–2.0).
            seed: Semilla opcional para reproducibilidad.

        Returns:
            Bytes del archivo WAV (mono 24 kHz PCM16).
        """
        ...