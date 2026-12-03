#!/usr/bin/env python3
"""
eval_protocol.py - Evaluation protocol for VozLatam TTS system.

Subcommands:
1. prepare --split dev|eval --data-root DIR --manifests DIR --out PLAN.json
2. synthesize --plan PLAN.json --model-dir DIR --out-dir DIR [--fp16] [--limit N] [--seed 1986]
3. score --plan PLAN.json --synth-dir DIR [--model-dir DIR] [--asr-model large-v3] [--device cuda] [--skip sim_ecapa,wer,dnsmos] [--floor]
4. compare --baseline A.json --system B.json --out C.json
Flag:
5. --selftest  (synthetic, no external deps)

Run `python kit/eval_protocol.py --help` for the full CLI.
"""

import argparse
import hashlib
import json
import os
import random
import statistics
import sys
import time
from typing import Any, Dict, List, Optional, Tuple


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_str(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def normalize_text_wer(text: str) -> str:
    import re
    text = text.lower()
    text = re.sub(r"[^\w\s]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def fmt_dur(seconds: float) -> str:
    return f"{seconds:.4f}"


# ---------------------------------------------------------------------------
# Subcommand: prepare
# ---------------------------------------------------------------------------

def cmd_prepare(args: argparse.Namespace) -> None:
    """prepare --split dev|eval --data-root DIR --manifests DIR --out PLAN.json

    For each speaker, the longest clip becomes the reference (stored in refs,
    excluded from targets). Duplicates by audio path are removed (keeping the
    longer transcription).  Eval => 139 targets; dev => 154 targets (161 unique
    clips - 7 references, after removing 1 duplicate from dev.csv).

    Output JSON: {"split","created","n_targets","n_duplicates_removed","refs":
                  {spk:{audio,text,duration,ref_prompt_text}},"targets":
                  [{utt,spk,audio,text}]}
    """
    split = args.split
    data_root = args.data_root.rstrip("/")
    manifests_dir = args.manifests.rstrip("/")
    out_path = args.out

    if split == "eval":
        manifest_name = "eval.csv"
    elif split == "dev":
        manifest_name = "dev.csv"
    else:
        print(f"Error: unknown split '{split}', use 'dev' or 'eval'", file=sys.stderr)
        sys.exit(1)

    manifest_path = os.path.join(manifests_dir, manifest_name)
    if not os.path.exists(manifest_path):
        print(f"Error: manifest not found at {manifest_path}", file=sys.stderr)
        sys.exit(1)

    # Read manifest: audio_path|speaker_id|text|duracion
    records = []
    with open(manifest_path, "r", encoding="utf-8-sig") as f:
        header = f.readline()  # skip header
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split("|")
            if len(parts) != 4:
                print(f"Warning: malformed line in {manifest_path}: {line}", file=sys.stderr)
                continue
            audio_path, speaker_id, text, dur_str = parts
            try:
                duration = float(dur_str)
            except ValueError:
                print(f"Warning: invalid duration in {manifest_path}: {line}", file=sys.stderr)
                continue
            records.append({
                "audio_path": audio_path,
                "speaker_id": speaker_id,
                "text": text,
                "duration": duration,
            })

    # Deduplicate by audio path (relative), keeping the longer transcription
    seen_audio: Dict[str, Dict] = {}
    n_duplicates_removed = 0
    for rec in records:
        key = rec["audio_path"]
        if key in seen_audio:
            n_duplicates_removed += 1
            if len(rec["text"]) > len(seen_audio[key]["text"]):
                seen_audio[key] = rec
        else:
            seen_audio[key] = rec

    records = list(seen_audio.values())

    # Group by speaker
    by_speaker: Dict[str, List[Dict]] = {}
    for rec in records:
        spk = rec["speaker_id"]
        if spk not in by_speaker:
            by_speaker[spk] = []
        by_speaker[spk].append(rec)

    # For each speaker, find the longest clip (reference)
    refs: Dict[str, Dict] = {}
    targets: List[Dict] = []
    sorted_speakers = sorted(by_speaker.keys())

    for spk in sorted_speakers:
        clips = by_speaker[spk]
        if not clips:
            continue
        clips.sort(key=lambda c: (-c["duration"], c["audio_path"]))
        longest = clips[0]
        ref_audio_abs = os.path.abspath(os.path.join(data_root, longest["audio_path"]))
        rel_path = longest["audio_path"]
        base = os.path.splitext(rel_path)[0]
        utt = base.replace("/", "_")
        ref_prompt_text = longest["text"]
        refs[spk] = {
            "audio": ref_audio_abs,
            "text": longest["text"],
            "duration": longest["duration"],
            "ref_prompt_text": ref_prompt_text,
        }

        for clip in clips[1:]:
            tgt_audio_abs = os.path.abspath(os.path.join(data_root, clip["audio_path"]))
            tgt_rel = clip["audio_path"]
            tgt_base = os.path.splitext(tgt_rel)[0]
            tgt_utt = tgt_base.replace("/", "_")
            targets.append({
                "utt": tgt_utt,
                "spk": clip["speaker_id"],
                "audio": tgt_audio_abs,
                "text": clip["text"],
            })

    # Check for duplicate utt values after deduplication
    utt_seen: Dict[str, bool] = {}
    for t in targets:
        u = t["utt"]
        if u in utt_seen:
            print(f"Error: duplicate utt '{u}' after deduplication; aborting.", file=sys.stderr)
            sys.exit(1)
        utt_seen[u] = True

    n_targets = len(targets)
    created = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    plan = {
        "split": split,
        "created": created,
        "n_targets": n_targets,
        "n_duplicates_removed": n_duplicates_removed,
        "refs": refs,
        "targets": targets,
    }

    out_dir = os.path.dirname(os.path.abspath(out_path))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=2)

    print(f"Prepared {split} plan: {n_targets} targets, {len(refs)} references, "
          f"{n_duplicates_removed} duplicates removed")
    print(f"  Written to: {out_path}")


# ---------------------------------------------------------------------------
# Subcommand: synthesize
# ---------------------------------------------------------------------------

def cmd_synthesize(args: argparse.Namespace) -> None:
    plan_path = args.plan
    model_dir = args.model_dir
    out_dir = args.out_dir
    fp16 = args.fp16
    limit = args.limit if args.limit is not None else float("inf")
    seed = args.seed if args.seed is not None else 1986

    if not os.path.exists(plan_path):
        print(f"Error: plan file not found: {plan_path}", file=sys.stderr)
        sys.exit(1)
    with open(plan_path, "r", encoding="utf-8") as f:
        plan = json.load(f)

    split = plan["split"]
    targets = plan["targets"]
    refs = plan["refs"]

    if limit < len(targets):
        targets = targets[:limit]

    wav_out = os.path.join(out_dir, "wav")
    os.makedirs(wav_out, exist_ok=True)
    synth_meta_out = os.path.join(out_dir, "synth_meta.json")

    cosyvoice_repo = os.environ.get("COSYVOICE_REPO", "")
    if cosyvoice_repo and os.path.isdir(cosyvoice_repo) and cosyvoice_repo not in sys.path:
        sys.path.insert(0, cosyvoice_repo)

    try:
        from cosyvoice.cli.cosyvoice import CosyVoice3
    except ImportError as e:
        print(f"Error: cannot import CosyVoice3. {e}", file=sys.stderr)
        sys.exit(1)

    random.seed(seed)
    import numpy as np
    np.random.seed(seed)

    print(f"Initializing CosyVoice3 from {model_dir}...")
    try:
        tts = CosyVoice3(model_dir=model_dir, load_trt=False, load_vllm=False, fp16=fp16)
    except Exception as e:
        print(f"Error: failed to initialize CosyVoice3. {e}", file=sys.stderr)
        sys.exit(1)

    instruct_prefix = args.instruct_prefix

    all_speakers = set(refs.keys())
    for t in targets:
        all_speakers.add(t["spk"])

    print(f"Adding {len(all_speakers)} zero-shot speakers...")

    for spk in sorted(all_speakers):
        if spk not in refs:
            continue
        ref = refs[spk]
        prompt_text = instruct_prefix + ref["ref_prompt_text"]
        prompt_wav = ref["audio"]
        try:
            tts.add_zero_shot_spk(prompt_text=prompt_text, prompt_wav=prompt_wav, zero_shot_spk_id=spk)
        except Exception as e:
            print(f"Warning: failed speaker {spk}: {e}", file=sys.stderr)

    try:
        tts.save_spkinfo()
        print(f"Saved spk2info to {model_dir}/spk2info.pt")
    except Exception as e:
        print(f"Warning: could not save spk2info. {e}", file=sys.stderr)

    import torch

    failed_utts: List[str] = []
    synth_results: List[Dict] = []

    # Hashes/version fijos para todo el run (no dentro del try: si falla una
    # utterance, el except tambien necesita estos valores).
    plan_hash = sha256_str(json.dumps(plan, ensure_ascii=False, sort_keys=True))
    llm_pt_path = os.path.join(model_dir, "llm.pt")
    llm_hash = sha256_file(llm_pt_path) if os.path.exists(llm_pt_path) else None
    torch_version = torch.__version__

    for i, tgt in enumerate(targets):
        if i >= limit:
            break

        spk = tgt["spk"]
        utt = tgt["utt"]
        tts_text = tgt["text"]
        prompt_wav = refs[spk]["audio"]
        prompt_text = instruct_prefix + refs[spk]["ref_prompt_text"]

        random.seed(seed + i)
        np.random.seed(seed + i)
        torch.manual_seed(seed + i)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed + i)

        try:
            generator = tts.inference_zero_shot(
                tts_text=tts_text,
                prompt_text=prompt_text,
                prompt_wav=prompt_wav,
                zero_shot_spk_id=spk,
                stream=False,
                speed=1.0,
                text_frontend=True,
            )
            output = next(generator)
            tts_speech = output["tts_speech"]

            sr = tts.sample_rate
            import torchaudio

            if sr != 24000:
                resampler = torchaudio.transforms.Resample(orig_freq=sr, new_freq=24000)
                speech_24k = resampler(tts_speech)
            else:
                speech_24k = tts_speech

            if speech_24k.dtype != torch.float32:
                speech_24k = speech_24k.float()

            if speech_24k.shape[0] > 1:
                speech_24k = torch.mean(speech_24k, dim=0, keepdim=True)

            out_wav_path = os.path.join(wav_out, f"{utt}.wav")
            torchaudio.save(out_wav_path, speech_24k, sample_rate=24000, format="wav")

            synth_results.append({
                "utt": utt,
                "spk": spk,
                "text": tts_text,
                "audio_path": out_wav_path,
                "duration": float(tts_speech.shape[1]) / sr / (24000 / sr),
                "seed": seed,
                "plan_hash": plan_hash,
                "llm_checksum": llm_hash,
                "torch_version": torch_version,
                "status": "success",
            })
        except StopIteration:
            print(f"Warning: no output for utt={utt}, spk={spk}", file=sys.stderr)
            failed_utts.append(utt)
            synth_results.append({
                "utt": utt, "spk": spk, "text": tts_text,
                "audio_path": None, "duration": None,
                "seed": seed, "plan_hash": plan_hash,
                "llm_checksum": llm_hash, "torch_version": torch_version,
                "status": "failed_stop_iteration",
            })
        except Exception as e:
            print(f"Error synthesizing utt={utt}, spk={spk}: {e}", file=sys.stderr)
            failed_utts.append(utt)
            synth_results.append({
                "utt": utt, "spk": spk, "text": tts_text,
                "audio_path": None, "duration": None,
                "seed": seed, "plan_hash": None,
                "llm_checksum": None, "torch_version": None,
                "status": "failed", "error": str(e),
            })

    meta = {
        "split": split,
        "n_targets": len(targets),
        "n_succeeded": len([r for r in synth_results if r["status"] == "success"]),
        "n_failed": len(failed_utts),
        "failed_utts": failed_utts,
        "results": synth_results,
        "decoding_params": {
            "seed": seed, "fp16": fp16, "speed": 1.0, "text_frontend": True,
        },
        "instruct_prefix": instruct_prefix,
        "plan_sha256": plan_hash,
        "llm_checksum": llm_hash,
        "torch_version": torch_version,
    }

    with open(synth_meta_out, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    print(f"Synthesis complete: {meta['n_succeeded']} succeeded, {meta['n_failed']} failed")
    print(f"  Written to: {out_dir}")


# ---------------------------------------------------------------------------
# Subcommand: score
# ---------------------------------------------------------------------------

def cmd_score(args: argparse.Namespace) -> None:
    plan_path = args.plan
    synth_dir = args.synth_dir
    model_dir = args.model_dir
    asr_model_name = args.asr_model
    device = args.device
    skip = args.skip if args.skip else ""
    do_floor = args.floor

    if not os.path.exists(plan_path):
        print(f"Error: plan file not found", file=sys.stderr)
        sys.exit(1)
    with open(plan_path, "r", encoding="utf-8") as f:
        plan = json.load(f)

    split = plan["split"]
    refs = plan["refs"]
    targets = plan["targets"]

    if model_dir is None:
        model_dir = synth_dir

    # Normaliza --skip ("sim_ecapa,wer" -> {"sim_ecapa", "wer"})
    skip_flags = {x.strip() for x in skip.split(",") if x.strip()} if skip else set()

    try:
        import onnxruntime
        CAMPPLUS_AVAILABLE = True
    except ImportError:
        CAMPPLUS_AVAILABLE = False
        print("Note: onnxruntime not available; SIM CAMPPlus will be skipped (null).", file=sys.stderr)

    try:
        import speechbrain
        ECAPA_AVAILABLE = True
    except ImportError:
        ECAPA_AVAILABLE = False
        print("Note: speechbrain not available; SIM ECAPA will be skipped (null).", file=sys.stderr)

    try:
        from faster_whisper import WhisperModel
        FWHISPER_AVAILABLE = True
    except ImportError:
        FWHISPER_AVAILABLE = False
        print("Note: faster-whisper not available; WER will be skipped (null).", file=sys.stderr)

    try:
        import speechmos
        DNSMOS_AVAILABLE = True
    except ImportError:
        DNSMOS_AVAILABLE = False
        print("Note: speechmos not available; DNSMOS will be skipped (null).", file=sys.stderr)

    def campplus_embedding(audio_path, ort_session):
        if not CAMPPLUS_AVAILABLE:
            return None
        import torchaudio
        import torchaudio.compliance.kaldi as kaldi
        try:
            audio, sr = torchaudio.load(audio_path)
            if sr != 16000:
                audio = torchaudio.transforms.Resample(orig_freq=sr, new_freq=16000)(audio)
            feat = kaldi.fbank(audio, num_mel_bins=80, dither=0, sample_frequency=16000)
            feat = feat - feat.mean(dim=0, keepdim=True)
            feat_np = feat.unsqueeze(dim=0).cpu().numpy()
            inputs = ort_session.get_inputs()
            output = ort_session.run(None, {inputs[0].name: feat_np})
            return output[0].flatten().tolist()
        except Exception as e:
            print(f"Warning: CAMPPlus embedding failed: {e}", file=sys.stderr)
            return None

    def compute_wer(ref_text, hyp_text):
        if not FWHISPER_AVAILABLE:
            return float("nan")
        ref_norm = normalize_text_wer(ref_text)
        hyp_norm = normalize_text_wer(hyp_text)
        ref_words = ref_norm.split()
        hyp_words = hyp_norm.split()
        if not ref_words and not hyp_words:
            return 0.0
        if not ref_words:
            return 1.0
        if not hyp_words:
            return 1.0
        m, n = len(ref_words), len(hyp_words)
        D = [[0] * (n + 1) for _ in range(m + 1)]
        for i in range(m + 1):
            D[i][0] = i
        for j in range(n + 1):
            D[0][j] = j
        for i in range(1, m + 1):
            for j in range(1, n + 1):
                if ref_words[i - 1] == hyp_words[j - 1]:
                    cost_sub = D[i - 1][j - 1]
                else:
                    cost_sub = D[i - 1][j - 1] + 1
                ins = D[i][j - 1] + 1
                dele = D[i - 1][j] + 1
                D[i][j] = min(cost_sub, ins, dele)
        edit_distance = D[m][n]
        return edit_distance / max(m, 1)

    # --- WER floor: ASR sobre el audio REAL, comparado con la transcripcion
    # humana. No requiere wavs sintetizados y escribe floor.json.
    if do_floor:
        if not FWHISPER_AVAILABLE:
            print("Error: --floor requiere faster-whisper instalado", file=sys.stderr)
            sys.exit(1)
        import torch as _torch
        device_torch = device
        if device == "cuda" and not _torch.cuda.is_available():
            device_torch = "cpu"
            print("Note: cuda not available, using cpu for ASR", file=sys.stderr)
        wm = WhisperModel(asr_model_name, device=device_torch, compute_type="float32")
        floor_entries = []
        for tgt in targets:
            real_wav = tgt.get("audio")
            if not real_wav or not os.path.exists(real_wav):
                continue
            segments, _ = wm.transcribe(real_wav, language="es", beam_size=5, vad_filter=False)
            hyp = " ".join(seg.text for seg in segments)
            floor_entries.append({
                "utt": tgt["utt"],
                "spk": tgt["spk"],
                "text": tgt["text"],
                "wer": round(compute_wer(tgt["text"], hyp), 4),
            })
        per_spk = {}
        for e in floor_entries:
            per_spk.setdefault(e["spk"], []).append(e["wer"])
        all_wer = [e["wer"] for e in floor_entries]
        floor = {
            "split": split,
            "floor": True,
            "asr_model": asr_model_name,
            "n_targets": len(floor_entries),
            "wer_mean": round(statistics.mean(all_wer), 4) if all_wer else None,
            "wer_median": round(statistics.median(all_wer), 4) if all_wer else None,
            "per_speaker": {k: {"n_utts": len(v), "avg_wer": round(statistics.mean(v), 4)}
                            for k, v in per_spk.items()},
            "per_utterance": floor_entries,
        }
        os.makedirs(synth_dir, exist_ok=True)
        floor_path = os.path.join(synth_dir, "floor.json")
        with open(floor_path, "w", encoding="utf-8") as f:
            json.dump(floor, f, ensure_ascii=False, indent=2)
        print("Floor WER sobre audio real: mean=%s median=%s -> %s" % (
            floor["wer_mean"], floor["wer_median"], floor_path))
        return

    target_by_utt = {t["utt"]: t for t in targets}
    ref_by_spk = {s: refs[s] for s in refs}

    campplus_ort_session = None
    if not ("sim_ecapa" in skip_flags or "sim_campplus" in skip_flags) and CAMPPLUS_AVAILABLE:
        campplus_onnx_path = os.path.join(model_dir, "campplus.onnx")
        if os.path.exists(campplus_onnx_path):
            try:
                import onnxruntime as ort
                option = ort.SessionOptions()
                option.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
                providers = ["CPUExecutionProvider"]
                campplus_ort_session = ort.InferenceSession(campplus_onnx_path, sess_options=option, providers=providers)
                print(f"Loaded CAMPPlus ONNX from {campplus_onnx_path}")
            except Exception as e:
                print(f"Warning: could not load CAMPPlus ONNX: {e}", file=sys.stderr)
                campplus_ort_session = None

    ref_campplus_emb: Dict[str, List[float]] = {}
    if campplus_ort_session is not None:
        for spk, ref_info in refs.items():
            emb = campplus_embedding(ref_info["audio"], campplus_ort_session)
            if emb is not None:
                ref_campplus_emb[spk] = emb

    # SIM ECAPA: se carga una sola vez y se cachean los embeddings de referencia.
    ecapa_model = None
    ecapa_embeddings: Dict[str, Any] = {}
    if "sim_ecapa" not in skip_flags and ECAPA_AVAILABLE:
        try:
            import torchaudio as _ta
            try:
                from speechbrain.inference.speaker import SpeakerRecognition
            except ImportError:  # speechbrain antiguo
                from speechbrain.pretrained import SpeakerRecognition
            ecapa_model = SpeakerRecognition.from_hparams(
                source="speechbrain/spkrec-ecapa-voxceleb",
                savedir=os.path.join(synth_dir, "_ecapa_model"),
                run_opts={"device": "cpu"},
            )
            for spk, ref_info in refs.items():
                try:
                    wav, sr = _ta.load(ref_info["audio"])
                    if wav.shape[0] > 1:
                        wav = wav.mean(dim=0, keepdim=True)
                    if sr != 16000:
                        wav = _ta.transforms.Resample(orig_freq=sr, new_freq=16000)(wav)
                    emb = ecapa_model.encode_batch(wav).squeeze().detach().cpu().reshape(-1)
                    ecapa_embeddings[spk] = emb
                except Exception as e:
                    print("Warning: ECAPA ref embedding failed for %s: %s" % (ref_info["audio"], e), file=sys.stderr)
        except Exception as e:
            ecapa_model = None
            ecapa_embeddings = {}
            print("Note: speechbrain ECAPA unavailable (%s); SIM ECAPA = null." % e, file=sys.stderr)

    synth_results_detailed: List[Dict] = []
    n_skipped_reasons: Dict[str, int] = {}

    # ASR: se carga una sola vez, fuera del bucle por utterance
    whisper_model = None
    if "wer" not in skip_flags and FWHISPER_AVAILABLE:
        import torch as _torch
        device_torch = device
        if device == "cuda" and not _torch.cuda.is_available():
            device_torch = "cpu"
            print("Note: cuda not available, using cpu for ASR", file=sys.stderr)
        whisper_model = WhisperModel(asr_model_name, device=device_torch, compute_type="float32")

    for tgt in targets:
        utt = tgt["utt"]
        spk = tgt["spk"]
        ref_text = refs[spk]["text"]
        synth_text = tgt["text"]
        synth_wav = os.path.join(synth_dir, "wav", f"{utt}.wav")

        entry = {"utt": utt, "spk": spk, "text": synth_text, "ref_text": ref_text}

        # --- SIM CAMPPlus ---
        if "sim_campplus" not in skip_flags and campplus_ort_session is not None and spk in ref_campplus_emb:
            try:
                emb_synth = campplus_embedding(synth_wav, campplus_ort_session)
                if emb_synth and len(emb_synth) > 0:
                    import numpy as np
                    a = np.array(emb_synth, dtype=np.float64)
                    b = np.array(ref_campplus_emb[spk], dtype=np.float64)
                    sim = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))
                    entry["sim_campplus"] = round(sim, 4)
                else:
                    entry["sim_campplus"] = None
                    n_skipped_reasons["campplus_emb_fail"] = n_skipped_reasons.get("campplus_emb_fail", 0) + 1
            except Exception as e:
                entry["sim_campplus"] = None
                n_skipped_reasons["campplus_err"] = n_skipped_reasons.get("campplus_err", 0) + 1
        else:
            if "sim_campplus" in skip_flags:
                entry["sim_campplus"] = None
            elif campplus_ort_session is None:
                entry["sim_campplus"] = None
            else:
                entry["sim_campplus"] = None

        # SIM ECAPA por utterance
        if "sim_ecapa" not in skip_flags and ecapa_model is not None and spk in ecapa_embeddings:
            try:
                import torch as _torch
                import torchaudio as _ta
                wav, sr = _ta.load(synth_wav)
                if wav.shape[0] > 1:
                    wav = wav.mean(dim=0, keepdim=True)
                if sr != 16000:
                    wav = _ta.transforms.Resample(orig_freq=sr, new_freq=16000)(wav)
                emb = ecapa_model.encode_batch(wav).squeeze().detach().cpu().reshape(-1)
                ref = ecapa_embeddings[spk].reshape(-1)
                sim = float(_torch.nn.functional.cosine_similarity(
                    emb.unsqueeze(0), ref.unsqueeze(0), dim=1).item())
                entry["sim_ecapa"] = round(sim, 4)
            except Exception as e:
                entry["sim_ecapa"] = None
                n_skipped_reasons["ecapa_err"] = n_skipped_reasons.get("ecapa_err", 0) + 1
        else:
            entry["sim_ecapa"] = None

        # --- WER (using pre-loaded whisper_model) ---
        if "wer" not in skip_flags and FWHISPER_AVAILABLE and os.path.exists(synth_wav):
            try:
                segments, info = whisper_model.transcribe(synth_wav, language="es", beam_size=5, vad_filter=False)
                hyp_parts = [seg.text for seg in segments]
                hyp_text = " ".join(hyp_parts)
                wer_score = compute_wer(ref_text, hyp_text)
                entry["wer"] = round(wer_score, 4)
                entry["ref_text_norm"] = normalize_text_wer(ref_text)
                entry["hyp_text_norm"] = normalize_text_wer(hyp_text)
            except Exception as e:
                entry["wer"] = None
                entry["wer_error"] = str(e)
                n_skipped_reasons["wer_err"] = n_skipped_reasons.get("wer_err", 0) + 1
        else:
            if not FWHISPER_AVAILABLE:
                entry["wer"] = None
                n_skipped_reasons["fwhisper_not_avail"] = n_skipped_reasons.get("fwhisper_not_avail", 0) + 1
            else:
                entry["wer"] = None
                n_skipped_reasons["synth_wav_missing"] = n_skipped_reasons.get("synth_wav_missing", 0) + 1

        # DNSMOS P808 (naturalidad). speechmos.dnsmos.run acepta una ruta o un
        # array mono a 16 kHz y devuelve un dict con 'p808_mos'.
        if "dnsmos" not in skip_flags and DNSMOS_AVAILABLE:
            try:
                from speechmos import dnsmos as _dnsmos
                res = _dnsmos.run(synth_wav, sr=16000, return_df=False)
                if isinstance(res, list):
                    res = res[0]
                entry["dnsmos"] = round(float(res["p808_mos"]), 4)
            except Exception:
                entry["dnsmos"] = None
                n_skipped_reasons["dnsmos_err"] = n_skipped_reasons.get("dnsmos_err", 0) + 1
        else:
            entry["dnsmos"] = None

        # UTMOS: speechmos solo trae AECMOS/DNSMOS/PLCMOS, no UTMOS. Se deja
        # null (comparativa opcional) en vez de inventar una cifra.
        entry["utmos"] = None

        synth_results_detailed.append(entry)

    spk_results: Dict[str, List[Dict]] = {}
    for entry in synth_results_detailed:
        spk = entry["spk"]
        if spk not in spk_results:
            spk_results[spk] = []
        spk_results[spk].append(entry)

    spk_aggregates: Dict[str, Dict] = {}
    for spk, entries in spk_results.items():
        sim_cp = [e.get("sim_campplus") for e in entries if e.get("sim_campplus") is not None]
        sim_ec = [e.get("sim_ecapa") for e in entries if e.get("sim_ecapa") is not None]
        wer_vals = [e.get("wer") for e in entries if e.get("wer") is not None and not (isinstance(e.get("wer"), float) and e.get("wer") != e.get("wer"))]
        dnmos_vals = [e.get("dnsmos") for e in entries if e.get("dnsmos") is not None]
        utmos_vals = [e.get("utmos") for e in entries if e.get("utmos") is not None]
        avg_sim_cp = float(statistics.mean(sim_cp)) if sim_cp else None
        avg_ec = float(statistics.mean(sim_ec)) if sim_ec else None
        avg_wer = float(statistics.mean(wer_vals)) if wer_vals else None
        avg_dnmos = float(statistics.mean(dnmos_vals)) if dnmos_vals else None
        avg_utmos = float(statistics.mean(utmos_vals)) if utmos_vals else None
        spk_aggregates[spk] = {
            "n_utts": len(entries),
            "avg_sim_campplus": round(avg_sim_cp, 4) if avg_sim_cp is not None else None,
            "avg_sim_ecapa": round(avg_ec, 4) if avg_ec is not None else None,
            "avg_wer": round(avg_wer, 4) if avg_wer is not None else None,
            "avg_dnsmos": avg_dnmos,
            "avg_utmos": avg_utmos,
            "sim_campplus_per_utt": sim_cp,
            "sim_ecapa_per_utt": sim_ec,
            "wer_per_utt": wer_vals,
        }

    # Versiones reales de las dependencias usadas
    import platform

    def _ver(modname):
        try:
            m = __import__(modname)
            return getattr(m, "__version__", "unknown")
        except Exception:
            return None

    versions = {
        "torch": _ver("torch"),
        "faster_whisper": _ver("faster_whisper"),
        "onnxruntime": _ver("onnxruntime"),
        "speechbrain": _ver("speechbrain"),
        "speechmos": _ver("speechmos"),
        "python": platform.python_version(),
    }

    # Resumen global (media, SD entre speakers, n)
    all_sim_cp = [e.get("sim_campplus") for e in synth_results_detailed if e.get("sim_campplus") is not None]
    all_ec = [e.get("sim_ecapa") for e in synth_results_detailed if e.get("sim_ecapa") is not None]
    all_wer = [e.get("wer") for e in synth_results_detailed if e.get("wer") is not None and not (isinstance(e.get("wer"), float) and e.get("wer") != e.get("wer"))]
    all_dnmos = [e.get("dnsmos") for e in synth_results_detailed if e.get("dnsmos") is not None]
    all_utmos = [e.get("utmos") for e in synth_results_detailed if e.get("utmos") is not None]

    summary = {}
    if all_sim_cp:
        summary["sim_campplus"] = {
            "global_mean": round(statistics.mean(all_sim_cp), 4),
            "global_sd": round(statistics.stdev(all_sim_cp), 4) if len(all_sim_cp) > 1 else None,
            "n": len(all_sim_cp),
        }
    else:
        summary["sim_campplus"] = None
    if all_ec:
        summary["sim_ecapa"] = {
            "global_mean": round(statistics.mean(all_ec), 4),
            "global_sd": round(statistics.stdev(all_ec), 4) if len(all_ec) > 1 else None,
            "n": len(all_ec),
        }
    else:
        summary["sim_ecapa"] = None
    if all_wer:
        summary["wer"] = {
            "global_mean": round(statistics.mean(all_wer), 4),
            "global_sd": round(statistics.stdev(all_wer), 4) if len(all_wer) > 1 else None,
            "n": len(all_wer),
        }
    else:
        summary["wer"] = None
    if all_dnmos:
        summary["dnsmos"] = {
            "global_mean": round(statistics.mean(all_dnmos), 4),
            "global_sd": round(statistics.stdev(all_dnmos), 4) if len(all_dnmos) > 1 else None,
            "n": len(all_dnmos),
        }
    else:
        summary["dnsmos"] = None
    if all_utmos:
        summary["utmos"] = {
            "global_mean": round(statistics.mean(all_utmos), 4),
            "global_sd": round(statistics.stdev(all_utmos), 4) if len(all_utmos) > 1 else None,
            "n": len(all_utmos),
        }
    else:
        summary["utmos"] = None

    metrics = {
        "split": split,
        "n_targets": len(targets),
        "utts_per_speaker": {spk: len(entries) for spk, entries in spk_results.items()},
        "per_utterance": synth_results_detailed,
        "per_speaker": spk_aggregates,
        "versions": versions,
        "summary": summary,
        "skipped_metrics": {
            "sim_ecapa": n_skipped_reasons.get("ecapa_not_avail", 0) + n_skipped_reasons.get("ecapa_err", 0),
            "sim_campplus": n_skipped_reasons.get("campplus_emb_fail", 0) + n_skipped_reasons.get("campplus_err", 0),
            "wer": n_skipped_reasons.get("wer_err", 0) + n_skipped_reasons.get("fwhisper_not_avail", 0) + n_skipped_reasons.get("synth_wav_missing", 0),
            "dnsmos": n_skipped_reasons.get("dnsmos_err", 0),
            "utmos": n_skipped_reasons.get("utmos_not_avail", 0),
        },
    }

    if synth_results_detailed and "ref_text_norm" in synth_results_detailed[0]:
        metrics["text_normalization"] = {
            "description": "lowercase, remove punctuation, collapse spaces",
            "ref_text_norm_example": synth_results_detailed[0]["ref_text_norm"],
            "hyp_text_norm_example": synth_results_detailed[0].get("hyp_text_norm", "N/A"),
        }

    out_meta_path = os.path.join(synth_dir, "metrics.json")
    out_dir_meta = os.path.dirname(os.path.abspath(out_meta_path))
    if out_dir_meta:
        os.makedirs(out_dir_meta, exist_ok=True)
    with open(out_meta_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)

    print(f"Score metrics written to {out_meta_path}")
    print(f"  Utterances: {len(synth_results_detailed)}")
    for spk, agg in spk_aggregates.items():
        print(f"  Speaker {spk}: avg SIM-CAMPPlus={agg['avg_sim_campplus']}, avg WER={agg['avg_wer']}")


# ---------------------------------------------------------------------------
# Subcommand: compare
# ---------------------------------------------------------------------------

def cmd_compare(args: argparse.Namespace) -> None:
    baseline_path = args.baseline
    system_path = args.system
    out_path = args.out

    if not os.path.exists(baseline_path):
        print(f"Error: baseline not found", file=sys.stderr)
        sys.exit(1)
    if not os.path.exists(system_path):
        print(f"Error: system not found", file=sys.stderr)
        sys.exit(1)

    with open(baseline_path, "r", encoding="utf-8") as f:
        baseline = json.load(f)
    with open(system_path, "r", encoding="utf-8") as f:
        system = json.load(f)

    split = baseline.get("split") or system.get("split") or "unknown"

    def extract_metrics(data):
        result = {}
        for spk, agg in data.get("per_speaker", {}).items():
            result[spk] = {
                "avg_sim_campplus": agg.get("avg_sim_campplus"),
                "avg_sim_ecapa": agg.get("avg_sim_ecapa"),
                "avg_wer": agg.get("avg_wer"),
            }
        return result

    baseline_spk = extract_metrics(baseline)
    system_spk = extract_metrics(system)

    all_speakers = sorted(set(baseline_spk.keys()) & set(system_spk.keys()))
    if len(all_speakers) < 2:
        print("Error: fewer than 2 speakers in common", file=sys.stderr)
        sys.exit(1)

    delta_campplus = {}
    delta_wer = {}
    for spk in all_speakers:
        b_cp = baseline_spk[spk].get("avg_sim_campplus")
        s_cp = system_spk[spk].get("avg_sim_campplus")
        delta_campplus[spk] = s_cp - b_cp if b_cp is not None and s_cp is not None else None
        b_wer = baseline_spk[spk].get("avg_wer")
        s_wer = system_spk[spk].get("avg_wer")
        delta_wer[spk] = s_wer - b_wer if b_wer is not None and s_wer is not None else None

    import math
    import random as random_mod
    random_mod.seed(42)
    n_bootstrap = 10000

    def deltas_for(key):
        out = {}
        for s in all_speakers:
            b = baseline_spk[s].get(key)
            v = system_spk[s].get(key)
            out[s] = (v - b) if (b is not None and v is not None) else None
        return out

    delta_campplus = deltas_for("avg_sim_campplus")
    delta_ecapa = deltas_for("avg_sim_ecapa")
    delta_wer = deltas_for("avg_wer")

    def percentile_ci(vals):
        if not vals:
            return (None, None)
        s = sorted(vals)
        return (s[int(0.025 * len(s))], s[int(0.975 * len(s))])

    def bootstrap_ci(delta_map):
        vals = [delta_map[s] for s in all_speakers if delta_map[s] is not None]
        if len(vals) < 2:
            return (None, None), vals
        boot = [statistics.mean(random_mod.choices(vals, k=len(vals))) for _ in range(n_bootstrap)]
        return percentile_ci(boot), vals

    def signflip_p(vals):
        """p exacto de una cola (EVAL_PROTOCOL 4.2: 1/2^n con signos iguales).

        Con n=6 y los seis del mismo signo da 1/64 = 0.0156, como pre-registra
        el protocolo. No depende de remuestrear: solo de los signos de los Δ.
        """
        n = len(vals)
        if n == 0:
            return 1.0
        k = sum(1 for v in vals if v > 0)
        k = max(k, n - k)
        return sum(math.comb(n, i) for i in range(k, n + 1)) / float(2 ** n)

    cp_ci, cp_vals = bootstrap_ci(delta_campplus)
    ec_ci, ec_vals = bootstrap_ci(delta_ecapa)
    wer_ci, wer_vals = bootstrap_ci(delta_wer)
    cp_p = signflip_p(cp_vals)
    ec_p = signflip_p(ec_vals)

    def sim_status(ci, p):
        if ci is None or ci[0] is None:
            return "unavailable"
        if ci[1] < 0:
            return "down"
        if ci[0] > 0:
            return "up" if p < 0.05 else "weak_up"
        return "null"

    cp_status = sim_status(cp_ci, cp_p)
    ec_status = sim_status(ec_ci, ec_p)
    sim_statuses = [st for st in (cp_status, ec_status) if st != "unavailable"]
    primary = cp_status if cp_status != "unavailable" else ec_status
    # EVAL_PROTOCOL 4.2: discrepancia bootstrap vs sign-flip = INCONCLUSO.
    discrepancy = primary == "weak_up"
    wer_worse = wer_ci[0] is not None and wer_ci[0] > 0

    if not sim_statuses:
        decision, justification = "INCONCLUSO", "sin metrica SIM medible; no se decide"
    elif discrepancy:
        decision = "INCONCLUSO"
        justification = "bootstrap y sign-flip discrepan en la SIM primaria (%s)" % primary
    elif any(st == "down" for st in sim_statuses):
        decision = "NO-GO"
        justification = "la SIM empeora (IC excluye 0 hacia abajo): %s" % sim_statuses
    elif any(st == "null" for st in sim_statuses):
        decision = "NO-GO"
        justification = "la SIM no mejora de forma clara (IC incluye 0): %s" % sim_statuses
    elif wer_worse:
        decision = "NO-GO"
        justification = "la SIM mejora pero el WER empeora de forma significativa"
    elif all(st == "up" for st in sim_statuses):
        decision = "GO"
        justification = "la SIM mejora en todas las metricas disponibles y el WER no empeora"
    else:
        decision = "INCONCLUSO"
        justification = "estado SIM no concluyente: %s" % sim_statuses

    output = {
        "split": split,
        "n_speakers": len(all_speakers),
        "delta_campplus": delta_campplus,
        "delta_ecapa": delta_ecapa,
        "delta_wer": delta_wer,
        "bootstrap": {
            "n_iterations": n_bootstrap,
            "seed": 42,
            "ci_campplus": cp_ci,
            "ci_ecapa": ec_ci,
            "ci_wer": wer_ci,
            "signflip_p_campplus": cp_p,
            "signflip_p_ecapa": ec_p,
        },
        "sim_status": {"campplus": cp_status, "ecapa": ec_status},
        "wer_worse_significant": wer_worse,
        "decision": decision,
        "justification": justification,
    }
    for s in all_speakers:
        output[f"delta_campplus_{s}"] = delta_campplus.get(s)
        output[f"delta_wer_{s}"] = delta_wer.get(s)

    out_d = os.path.dirname(os.path.abspath(out_path))
    if out_d:
        os.makedirs(out_d, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"Compare: {decision} - {justification[:100]}")


# ---------------------------------------------------------------------------
# Subcommand: selftest
# ---------------------------------------------------------------------------

def cmd_selftest(args: argparse.Namespace) -> None:
    import tempfile
    import warnings
    warnings.filterwarnings("ignore")
    print("Self-test running...")
    print("=" * 60)

    with tempfile.TemporaryDirectory() as tmpdir:
        speakers = [f"spk_{i}" for i in range(1, 7)]
        lines = ["audio_path|speaker_id|text|duracion"]
        for spk in speakers:
            for i in range(3):
                lines.append(f"eval/{spk}/clip_{i}.wav|{spk}|Texto {i} para {spk}|{float(i+1)}")
        with open(os.path.join(tmpdir, "eval.csv"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        records = []
        with open(os.path.join(tmpdir, "eval.csv"), "r", encoding="utf-8") as f:
            f.readline()
            for line in f:
                parts = line.strip().split("|")
                if len(parts) == 4:
                    records.append({"audio_path": parts[0], "speaker_id": parts[1], "text": parts[2], "duration": float(parts[3])})

        by_spk = {}
        for r in records:
            by_spk.setdefault(r["speaker_id"], []).append(r)
        refs = {}
        targets = []
        for spk in sorted(by_spk.keys()):
            clips = sorted(by_spk[spk], key=lambda c: (-c["duration"], c["audio_path"]))
            longest = clips[0]
            base = os.path.splitext(longest["audio_path"])[0]
            utt = base.replace("/", "_")
            ra = os.path.abspath(os.path.join(tmpdir, longest["audio_path"]))
            os.makedirs(os.path.dirname(ra), exist_ok=True)
            if not os.path.exists(ra):
                open(ra, "w").close()
            refs[spk] = {"audio": ra, "text": longest["text"], "duration": longest["duration"], "ref_prompt_text": longest["text"]}
            for c in clips[1:]:
                ta = os.path.abspath(os.path.join(tmpdir, c["audio_path"]))
                os.makedirs(os.path.dirname(ta), exist_ok=True)
                if not os.path.exists(ta):
                    open(ta, "w").close()
                tb = os.path.splitext(c["audio_path"])[0]
                targets.append({"utt": tb.replace("/", "_"), "spk": c["speaker_id"], "audio": ta, "text": c["text"]})

        n_targets = len(targets)
        plan = {"split": "eval", "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "n_targets": n_targets, "refs": refs, "targets": targets}
        with open(os.path.join(tmpdir, "plan_eval.json"), "w", encoding="utf-8") as f:
            json.dump(plan, f, ensure_ascii=False, indent=2)
        assert n_targets == 12 and len(refs) == 6

        # dev plan
        dev_lines = ["audio_path|speaker_id|text|duracion"]
        for spk in [f"spk_{i}" for i in range(1, 8)]:
            for i in range(3):
                dev_lines.append(f"dev/{spk}/clip_{i}.wav|{spk}|Texto {i} para {spk}|{float(i+1)}")
        with open(os.path.join(tmpdir, "dev.csv"), "w", encoding="utf-8") as f:
            f.write("\n".join(dev_lines))

        dev_records = []
        with open(os.path.join(tmpdir, "dev.csv"), "r", encoding="utf-8") as f:
            f.readline()
            for line in f:
                parts = line.strip().split("|")
                if len(parts) == 4:
                    dev_records.append({"audio_path": parts[0], "speaker_id": parts[1], "text": parts[2], "duration": float(parts[3])})
        by_dev = {}
        for r in dev_records:
            by_dev.setdefault(r["speaker_id"], []).append(r)
        refs_dev = {}
        targets_dev = []
        for spk in sorted(by_dev.keys()):
            clips = sorted(by_dev[spk], key=lambda c: (-c["duration"], c["audio_path"]))
            longest = clips[0]
            base = os.path.splitext(longest["audio_path"])[0]
            utt = base.replace("/", "_")
            ra = os.path.abspath(os.path.join(tmpdir, longest["audio_path"]))
            os.makedirs(os.path.dirname(ra), exist_ok=True)
            if not os.path.exists(ra):
                open(ra, "w").close()
            refs_dev[spk] = {"audio": ra, "text": longest["text"], "duration": longest["duration"], "ref_prompt_text": longest["text"]}
            for c in clips[1:]:
                ta = os.path.abspath(os.path.join(tmpdir, c["audio_path"]))
                os.makedirs(os.path.dirname(ta), exist_ok=True)
                if not os.path.exists(ta):
                    open(ta, "w").close()
                tb = os.path.splitext(c["audio_path"])[0]
                targets_dev.append({"utt": tb.replace("/", "_"), "spk": c["speaker_id"], "audio": ta, "text": c["text"]})

        n_dev = len(targets_dev)
        plan_dev = {"split": "dev", "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "n_targets": n_dev, "refs": refs_dev, "targets": targets_dev}
        with open(os.path.join(tmpdir, "plan_dev.json"), "w", encoding="utf-8") as f:
            json.dump(plan_dev, f, ensure_ascii=False, indent=2)
        assert n_dev == 14 and len(refs_dev) == 7

        # El selftest debe ejercitar la MISMA funcion que decide el gate
        # (cmd_compare), no una copia: si la logica de decision cambia, esto
        # falla. Se generan tres escenarios con la estructura real de metrics.
        def write_metrics(path, sim_cp, sim_ec, wer):
            per = {}
            for i, spk in enumerate(speakers):
                per[spk] = {
                    "avg_sim_campplus": sim_cp[i],
                    "avg_sim_ecapa": None if sim_ec is None else sim_ec[i],
                    "avg_wer": wer[i],
                    "avg_dnsmos": None,
                    "avg_utmos": None,
                }
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"split": "eval", "per_speaker": per}, f, ensure_ascii=False, indent=2)

        base_cp = [0.65] * 6
        base_ec = [0.64] * 6
        base_wer = [0.30] * 6
        scenes = {
            "GO":         ([0.70] * 6, [0.69] * 6, [0.28] * 6),
            "NO-GO":      ([0.60] * 6, [0.59] * 6, [0.32] * 6),
            # 4 speakers suben y 2 bajan poco: el bootstrap dice "sube" pero el
            # sign-flip no (p = 22/64 = 0.34) -> discrepancia -> INCONCLUSO.
            "INCONCLUSO": ([0.85, 0.85, 0.85, 0.85, 0.64, 0.64], None, [0.30] * 6),
        }
        for expected, (sys_cp, sys_ec, sys_wer) in scenes.items():
            bpath = os.path.join(tmpdir, "base_%s.json" % expected)
            spath = os.path.join(tmpdir, "sys_%s.json" % expected)
            opath = os.path.join(tmpdir, "cmp_%s.json" % expected)
            write_metrics(bpath, base_cp, base_ec if sys_ec is not None else None, base_wer)
            write_metrics(spath, sys_cp, sys_ec, sys_wer)
            cmd_compare(argparse.Namespace(baseline=bpath, system=spath, out=opath))
            with open(opath, "r", encoding="utf-8") as f:
                got = json.load(f)["decision"]
            if got != expected:
                raise SystemExit("selftest: esperaba %s, obtuve %s" % (expected, got))
            print("  escenario %-10s -> %s OK" % (expected, got))

    print("=" * 60)
    print("SELFTEST OK")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(prog="eval_protocol.py", description="VozLatam TTS evaluation protocol")
    sub = parser.add_subparsers(dest="cmd")

    p = sub.add_parser("prepare", help="Prepare evaluation plan")
    p.add_argument("--split", choices=["dev", "eval"], required=True)
    p.add_argument("--data-root", default="data/raw/DTset_organizado")
    p.add_argument("--manifests", default="data/manifests")
    p.add_argument("--out", required=True)

    s = sub.add_parser("synthesize", help="Synthesize with CosyVoice3")
    s.add_argument("--plan", required=True)
    s.add_argument("--model-dir", required=True)
    s.add_argument("--out-dir", required=True)
    s.add_argument("--fp16", action="store_true")
    s.add_argument("--limit", type=int, default=None)
    s.add_argument("--seed", type=int, default=1986)
    s.add_argument("--instruct-prefix", default="You are a helpful assistant.<|endofprompt|>")

    sc = sub.add_parser("score", help="Score synthesized speech")
    sc.add_argument("--plan", required=True)
    sc.add_argument("--synth-dir", required=True)
    sc.add_argument("--model-dir", default=None)
    sc.add_argument("--asr-model", default="large-v3")
    sc.add_argument("--device", default="cuda")
    sc.add_argument("--skip", default="")
    sc.add_argument("--floor", action="store_true")

    c = sub.add_parser("compare", help="Compare two result files")
    c.add_argument("--baseline", required=True)
    c.add_argument("--system", required=True)
    c.add_argument("--out", required=True)

    parser.add_argument("--selftest", action="store_true",
                        help="Run self-test on synthetic data (no external deps)")

    args = parser.parse_args()

    if args.selftest:
        cmd_selftest(args)
        return

    if args.cmd is None:
        parser.print_help()
        sys.exit(1)

    if args.cmd == "prepare":
        cmd_prepare(args)
    elif args.cmd == "synthesize":
        cmd_synthesize(args)
    elif args.cmd == "score":
        cmd_score(args)
    elif args.cmd == "compare":
        cmd_compare(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()