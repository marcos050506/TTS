import math
import struct
import wave
from pathlib import Path
from tempfile import NamedTemporaryFile

from app.engines.base import Engine


class MockEngine:
    """Motor de síntesis mock que genera WAV válido (mono 24 kHz PCM16) usando solo stdlib."""

    name = "mock"
    SAMPLE_RATE = 24000
    CHANNELS = 1
    SAMPLE_WIDTH = 2  # 16-bit PCM

    def is_ready(self) -> bool:
        return True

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
        Genera un WAV de tono suave con duración proporcional al texto.
        Duración ≈ 0.12 s/char, mínimo 0.5 s, máximo ~30 s.
        Incluye fade in/out para evitar clicks.
        """
        # Calcular duración basada en longitud del texto
        char_count = len(text.strip())
        duration_s = max(0.5, min(30.0, char_count * 0.12 / max(0.1, speed)))

        # Generar muestras de audio
        num_samples = int(duration_s * self.SAMPLE_RATE)
        frequency = 220.0  # A3 - tono suave

        # Usar seed para fase inicial si se proporciona (reproducibilidad)
        phase_offset = 0.0
        if seed is not None:
            # Derivar fase del seed de forma determinística
            phase_offset = (seed * 0.123456789) % (2 * math.pi)

        samples = []
        fade_samples = int(0.01 * self.SAMPLE_RATE)  # 10ms fade
        fade_samples = min(fade_samples, num_samples // 2)

        for i in range(num_samples):
            t = i / self.SAMPLE_RATE
            # Onda senoidal con fase offset
            value = math.sin(2 * math.pi * frequency * t + phase_offset)

            # Aplicar fade in/out
            if i < fade_samples:
                value *= i / fade_samples
            elif i >= num_samples - fade_samples:
                value *= (num_samples - i) / fade_samples

            # Convertir a 16-bit PCM
            sample = int(max(-32768, min(32767, value * 32767)))
            samples.append(sample)

        # Escribir WAV a bytes usando wave + BytesIO
        import io

        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wf:
            wf.setnchannels(self.CHANNELS)
            wf.setsampwidth(self.SAMPLE_WIDTH)
            wf.setframerate(self.SAMPLE_RATE)
            wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))

        return buffer.getvalue()