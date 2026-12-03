#!/usr/bin/env python3
"""
FastAPI server for CosyVoice 3 base (zero-shot) — contract per ARQUITECTURA_WEB_MVP.md §4.1.

Endpoints:
  GET  /health                    → {status, model, device, sample_rate}
  POST /synthesize (multipart)    → audio/wav (mono 24 kHz PCM16)

Multipart fields:
  - ref_audio (file, .wav)
  - ref_text  (str)  — transcript of ref_audio
  - text      (str)  — text to synthesize
  - speed     (float, optional, default=1.0)
  - seed      (int, optional)

Run:
  python serve_cosyvoice3.py --port 50000 --model-dir /path/to/Fun-CosyVoice3-0.5B

References (real signatures from FunAudioLLM/CosyVoice HEAD 074ca6d):
- AutoModel factory: cosyvoice/cli/cosyvoice.py:228-238
- CosyVoice3.__init__: cosyvoice/cli/cosyvoice.py:189-225 (loads cosyvoice3.yaml, speech_tokenizer_v3.onnx)
- CosyVoice.inference_zero_shot: cosyvoice/cli/cosyvoice.py:91-103
- CosyVoiceFrontEnd.frontend_zero_shot: cosyvoice/cli/frontend.py:168-189 (expects prompt_wav at 16 kHz)
- Example zero-shot prefix: example.py:76-77 ("You are a helpful assistant.<|endofprompt|>")
- load_wav(resample=16000): cosyvoice/utils/file_utils.py:44-50
- Official FastAPI server pattern: runtime/python/fastapi/server.py:53-58
"""

import argparse
import os
import sys
import tempfile
from contextlib import asynccontextmanager
from typing import Optional

import uvicorn
from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

# Global model instance (loaded at startup)
cosyvoice = None
MODEL_DIR = None
DEVICE = None
SAMPLE_RATE = None


def _load_model(model_dir: str):
    """Load CosyVoice 3 model via AutoModel. Imports torch/cosyvoice locally."""
    import torch
    from cosyvoice.cli.cosyvoice import AutoModel

    global cosyvoice, DEVICE, SAMPLE_RATE
    cosyvoice = AutoModel(model_dir=model_dir)
    DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
    SAMPLE_RATE = cosyvoice.sample_rate
    print(f"[serve_cosyvoice3] Loaded model from {model_dir} on {DEVICE}, sample_rate={SAMPLE_RATE}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    _load_model(MODEL_DIR)
    yield
    # Shutdown (nothing special needed)


app = FastAPI(title="CosyVoice 3 Zero-Shot API", lifespan=lifespan)

# Open CORS for local web ↔ Colab tunnel
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    """Health check — matches §4.1 contract."""
    return {
        "status": "ok",
        "model": "cosyvoice3-base",
        "device": DEVICE,
        "sample_rate": SAMPLE_RATE,
    }


@app.post("/synthesize")
async def synthesize(
    ref_audio: UploadFile = File(..., description="Reference audio (.wav)"),
    ref_text: str = Form(..., description="Transcript of ref_audio"),
    text: str = Form(..., description="Text to synthesize"),
    speed: float = Form(1.0, description="Speech speed factor"),
    seed: Optional[int] = Form(None, description="Random seed for reproducibility"),
):
    """
    Zero-shot synthesis per §4.1 contract.
    Returns WAV (mono 24 kHz PCM16) as audio/wav.
    """
    if cosyvoice is None:
        return Response(content="Model not loaded", status_code=503)

    # Save uploaded ref_audio to a temp file so load_wav can read it
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp.write(await ref_audio.read())
        tmp_path = tmp.name

    try:
        # Load reference audio at 16 kHz as expected by CosyVoice frontend
        # cosyvoice/utils/file_utils.py:44-50
        from cosyvoice.utils.file_utils import load_wav
        prompt_wav_16k = load_wav(tmp_path, 16000)

        # CosyVoice 3 zero-shot requires the special prompt prefix
        # example.py:76-77
        prompt_text = "You are a helpful assistant.<|endofprompt|>" + ref_text

        # Optional seed for reproducibility
        if seed is not None:
            import torch
            torch.manual_seed(seed)
            if torch.cuda.is_available():
                torch.cuda.manual_seed_all(seed)

        # Run inference_zero_shot — cosyvoice/cli/cosyvoice.py:91-103
        # Returns generator of dicts with 'tts_speech' tensor [1, T]
        gen = cosyvoice.inference_zero_shot(
            tts_text=text,
            prompt_text=prompt_text,
            prompt_wav=prompt_wav_16k,
            zero_shot_spk_id="",
            stream=False,
            speed=speed,
            text_frontend=True,
        )

        # Collect all chunks (non-streaming returns one chunk typically)
        import torch
        speech_chunks = []
        for out in gen:
            speech_chunks.append(out["tts_speech"])
        if not speech_chunks:
            return Response(content="No audio generated", status_code=500)

        full_speech = torch.cat(speech_chunks, dim=1)  # [1, T_total]

        # Save to BytesIO as WAV (mono, 24 kHz, PCM16)
        import io
        import torchaudio
        buf = io.BytesIO()
        torchaudio.save(buf, full_speech, SAMPLE_RATE, format="wav", bits_per_sample=16)
        buf.seek(0)

        return Response(content=buf.read(), media_type="audio/wav")

    finally:
        # Cleanup temp file
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def main():
    parser = argparse.ArgumentParser(description="CosyVoice 3 Zero-Shot FastAPI Server")
    parser.add_argument("--port", type=int, default=50000, help="Port to listen on")
    parser.add_argument("--model-dir", type=str, required=True, help="Path to Fun-CosyVoice3-0.5B model dir (contains cosyvoice3.yaml)")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Host to bind")
    args = parser.parse_args()

    global MODEL_DIR
    MODEL_DIR = args.model_dir

    if not os.path.exists(os.path.join(MODEL_DIR, "cosyvoice3.yaml")):
        print(f"ERROR: {MODEL_DIR}/cosyvoice3.yaml not found. This must be a CosyVoice 3 model directory.")
        sys.exit(1)

    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()