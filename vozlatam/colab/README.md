# CosyVoice 3 Base — Colab/Kaggle Serving

This folder contains the notebook and server to run **CosyVoice 3 base (0.5B, zero-shot)** on Colab/Kaggle and expose it via **ngrok** for the VozLatam web MVP.

## Contract (must match `ARQUITECTURA_WEB_MVP.md` §4.1 exactly)

| Method | Route | Request | Response |
|--------|-------|---------|----------|
| `GET` | `/health` | — | `{"status":"ok", "model":"cosyvoice3-base", "device":"cuda", "sample_rate":24000}` |
| `POST` | `/synthesize` | multipart: `ref_audio` (file .wav), `ref_text` (str), `text` (str), `speed` (float, opt, default=1.0), `seed` (int, opt) | `audio/wav` (mono 24 kHz PCM16) |

**Changing base ↔ LoRA** = swap notebook/server, **not** the web. The backend only knows `INFERENCE_URL`.

---

## Quick Start (Colab)

1. **Open the notebook**: `serve_cosyvoice3.ipynb` in Colab (File → Upload notebook, or copy to your Drive and open).
2. **Runtime → Change runtime type → GPU (T4)**.
3. **Run cells in order**:
   - **Cell 1**: Installs deps, clones CosyVoice with submodules (Matcha-TTS), installs Matcha-TTS editable.
   - **Cell 2**: Downloads weights from Hugging Face (`FunAudioLLM/Fun-CosyVoice3-0.5B-2512`) **or** mounts Google Drive if you have them there.
   - **Cell 3**: Writes `serve_cosyvoice3.py` to `/content/`.
   - **Cell 4**: Launches FastAPI server on port 50000 (background).
   - **Cell 5**: Starts ngrok tunnel. **Paste your ngrok authtoken** (get it at https://dashboard.ngrok.com/get-started/your-authtoken).
   - **Cell 6**: Test synthesis with the built-in reference audio.
   - **Cell 7**: Cleanup when done.

4. **Copy the public URL** printed in Cell 5 (e.g., `https://abcd-1234.ngrok-free.app`) into your backend `.env`:

```bash
# vozlatam/backend/.env
INFERENCE_URL=https://abcd-1234.ngrok-free.app
ENGINE=cosyvoice
```

5. Start the backend (`uvicorn app.main:app --reload`) and the web (`npm run dev`). The web will now use real CosyVoice 3 inference.

---

## Quick Start (Kaggle)

1. Create a new Notebook → **GPU T4 ×2** (or P100).
2. Enable **Internet** (Settings → Internet on).
3. Upload `serve_cosyvoice3.ipynb` and run cells same as Colab.
4. Kaggle has no ngrok pre-installed; Cell 5 installs `pyngrok` automatically.

---

## Files

| File | Purpose |
|------|---------|
| `serve_cosyvoice3.py` | Standalone FastAPI server (loads model via `AutoModel`, serves `/health` and `/synthesize`). |
| `serve_cosyvoice3.ipynb` | Colab/Kaggle notebook: installs deps, gets weights, launches server, opens ngrok, tests. |
| `README.md` | This file. |

---

## Server Arguments

```bash
python serve_cosyvoice3.py --port 50000 --model-dir /path/to/Fun-CosyVoice3-0.5B
```

- `--port`: Port to listen on (default 50000).
- `--model-dir`: **Required**. Path to model directory containing `cosyvoice3.yaml`, `llm.pt`, `flow.pt`, `hift.pt`, `campplus.onnx`, `speech_tokenizer_v3.onnx`, `CosyVoice-BlankEN/`.

---

## Weight Sources

| Source | How |
|--------|-----|
| **Hugging Face** (default) | `snapshot_download('FunAudioLLM/Fun-CosyVoice3-0.5B-2512', local_dir=...)` |
| **ModelScope** (China) | `snapshot_download('FunAudioLLM/Fun-CosyVoice3-0.5B-2512', local_dir=...)` via `modelscope` SDK |
| **Google Drive** | Mount Drive, symlink your local copy to `/content/Fun-CosyVoice3-0.5B` |
| **Local (Kaggle dataset)** | Add dataset, mount at `/kaggle/input/...`, symlink |

The notebook Cell 2 handles all three via a simple choice parameter.

---

## Limits & Known Constraints

| Constraint | Details |
|------------|---------|
| **GPU** | Requires CUDA. T4 (Colab free) works but is slow (~5–10× realtime). A100/V100 much faster. |
| **`load_trt` / `load_vllm` / `fp16`** | **Only on Ampere+ (A100, H100, RTX 30/40 series)**. T4 is Turing — **TensorRT / vLLM / fp16 will fail or fall back**. The server uses default (no TRT, no vLLM, fp32). |
| **CPU fallback** | Works but **very slow** (minutes per sentence). Not recommended for interactive use. |
| **Memory** | Model ~3.5 GB VRAM + activations. T4 (16 GB) is fine. |
| **Concurrency** | Single-request at a time (no batching). For multi-user, run multiple replicas or use the Triton/TensorRT-LLM deployment (see CosyVoice `runtime/triton_trtllm/`). |
| **Audio format** | Input `ref_audio`: any sample rate (resampled to 16 kHz internally). Output: **mono 24 kHz PCM16 WAV**. |
| **Text length** | CosyVoice splits long text internally. For best quality, keep `< 500 chars` per request (MVP limit). |
| **ngrok free tier** | 1 tunnel, 40 connections/min, 2 hr session. For longer sessions, use Cloudflare Tunnel or a paid ngrok plan. |

---

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `cosyvoice3.yaml not found` | `--model-dir` must point to the **model root** (contains `cosyvoice3.yaml`), not a parent folder. |
| `ModuleNotFoundError: cosyvoice` | Run Cell 1 fully (installs Matcha-TTS + requirements). Restart runtime after Cell 1 if needed. |
| `load_wav` / `torchaudio` errors | Ensure `soundfile` is installed (`pip install soundfile`). Colab has it by default. |
| ngrok `ERR_NGROK_3200` | Authtoken invalid or missing. Get a fresh one at dashboard.ngrok.com. |
| Server returns 503 "Model not loaded" | Wait for Cell 4 to print `✅ Server ready`. Model load takes 30–60s on T4. |
| Output audio is silent / garbled | Check `ref_text` matches the reference audio **exactly**. CosyVoice 3 zero-shot is sensitive to transcript accuracy. |
| `speech_tokenizer_v3.onnx` missing | You downloaded CosyVoice 2 weights. Must use `Fun-CosyVoice3-0.5B-2512` (has `speech_tokenizer_v3.onnx` and `cosyvoice3.yaml`). |

---

## Validation (Local, No GPU)

These checks run **without Colab/GPU** and are part of the repo CI:

```powershell
# 1. Python syntax check (compile only)
& "C:\Program Files\LibreOffice\program\python.exe" -m py_compile vozlatam/colab/serve_cosyvoice3.py

# 2. Notebook JSON validity + cell parsing
& "C:\Program Files\LibreOffice\program\python.exe" -c "
import json, sys
with open('vozlatam/colab/serve_cosyvoice3.ipynb', 'r', encoding='utf-8') as f:
    nb = json.load(f)
print(f'Notebook version: {nb[\"nbformat\"]}.{nb[\"nbformat_minor\"]}')
print(f'Cells: {len(nb[\"cells\"])}')
for i, cell in enumerate(nb['cells']):
    print(f'  Cell {i}: {cell[\"cell_type\"]} ({len(cell.get(\"source\", []))} lines)')
print('✅ Notebook JSON valid and cells parse')
"
```

**Runtime validation (real synthesis)** must be done in Colab/Kaggle with GPU — not possible here.

---

## References (Real Signatures from FunAudioLLM/CosyVoice HEAD 074ca6d)

| Component | File:Line | Notes |
|-----------|-----------|-------|
| `AutoModel` factory | `cosyvoice/cli/cosyvoice.py:228-238` | Detects model type by yaml filename |
| `CosyVoice3.__init__` | `cosyvoice/cli/cosyvoice.py:189-225` | Loads `cosyvoice3.yaml`, `speech_tokenizer_v3.onnx` |
| `inference_zero_shot` | `cosyvoice/cli/cosyvoice.py:91-103` | Signature: `(tts_text, prompt_text, prompt_wav, zero_shot_spk_id='', stream=False, speed=1.0, text_frontend=True)` |
| `frontend_zero_shot` | `cosyvoice/cli/frontend.py:168-189` | Expects `prompt_wav` at 16 kHz (via `load_wav`) |
| Zero-shot prompt prefix | `example.py:76-77` | `"You are a helpful assistant.<|endofprompt|>"` + user transcript |
| `load_wav` (resample) | `cosyvoice/utils/file_utils.py:44-50` | `load_wav(path, 16000)` |
| Official FastAPI pattern | `runtime/python/fastapi/server.py:53-58` | Multipart `prompt_wav` → `load_wav(file, 16000)` |

---

## After the MVP

- Swap to **LoRA fine-tuned model**: new notebook with `--model-dir` pointing to LoRA weights (same contract).
- **Streaming**: Use `stream=True` in `inference_zero_shot` + chunked response (WebSocket or SSE).
- **Multi-user**: Deploy via Triton/TensorRT-LLM (`runtime/triton_trtllm/`) for batching + concurrency.
- **Auth**: Add API key header validation in `serve_cosyvoice3.py` if exposing beyond localhost.

---

## License

CosyVoice is Apache-2.0 (FunAudioLLM). This serving code follows the same license.