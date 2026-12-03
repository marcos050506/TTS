import httpx
from pathlib import Path

from app.config import settings
from app.engines.base import Engine


class CosyVoiceEngine:
    """Cliente para el servidor de inferencia CosyVoice (Colab/Kaggle + ngrok)."""

    name = "cosyvoice"

    def __init__(self, inference_url: str | None = None, timeout_s: float | None = None):
        self.inference_url = (inference_url or settings.inference_url).rstrip("/")
        self.timeout_s = timeout_s or settings.synthesize_timeout_s
        self._client: httpx.AsyncClient | None = None

    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=self.timeout_s)
        return self._client

    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None

    def is_ready(self) -> bool:
        """Verifica si el servidor de inferencia responde en /health."""
        if not self.inference_url:
            return False
        try:
            # Usar cliente síncrono para check rápido
            with httpx.Client(timeout=5.0) as client:
                resp = client.get(f"{self.inference_url}/health")
                return resp.status_code == 200
        except Exception:
            return False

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
        Envía petición multipart al servidor de inferencia CosyVoice.

        Args:
            text: Texto a sintetizar.
            ref_wav: Ruta al archivo WAV de referencia.
            ref_text: Transcripción del audio de referencia.
            speed: Factor de velocidad (0.5–2.0).
            seed: Semilla opcional.

        Returns:
            Bytes del WAV devuelto por el servidor (audio/wav).
        """
        if not self.inference_url:
            raise RuntimeError("INFERENCE_URL no configurado para CosyVoiceEngine")

        client = self._get_client()

        # Leer archivo de referencia
        with open(ref_wav, "rb") as f:
            ref_audio_bytes = f.read()

        # Preparar multipart form data
        files = {
            "ref_audio": (ref_wav.name, ref_audio_bytes, "audio/wav"),
        }
        data = {
            "ref_text": ref_text,
            "text": text,
            "speed": str(speed),
        }
        if seed is not None:
            data["seed"] = str(seed)

        resp = await client.post(
            f"{self.inference_url}/synthesize",
            files=files,
            data=data,
        )
        resp.raise_for_status()

        # Verificar que la respuesta es audio/wav
        content_type = resp.headers.get("content-type", "")
        if "audio" not in content_type and "wav" not in content_type:
            # El servidor podría devolver JSON de error
            raise RuntimeError(f"Respuesta inesperada del servidor: {content_type} - {resp.text[:200]}")

        return resp.content