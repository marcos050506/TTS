#!/usr/bin/env python3
"""VozLatam - convierte los manifiestos al formato de datos de CosyVoice 3.

Pipeline (equivalente al `run.sh` oficial de `examples/libritts/cosyvoice3`,
pero adaptado a nuestro corpus y sin depender de descargas):

    manifests/{train,dev}.csv
        -> data/{split}/wav.scp, text, utt2spk, spk2utt, instruct
        -> (opcional) data/{split}/utt2embedding.pt, spk2embedding.pt,
           utt2speech_token.pt          [precalculo, evita online feature extraction]
        -> data/{split}/parquet/parquet_000000000.tar + data.list

Formato de entrada (pipe, UTF-8 sin BOM, rutas relativas a --data-root):
    audio_path|speaker_id|text|duration_seconds

Decisiones de diseno (ver kit/README.md):
  * Todo el audio se normaliza a 24 kHz, mono, PCM 16 bits. Asi el filtro del
    pipeline (`num_frames = samples / sr * 100`) es exacto y no se repite el
    resampleo de 44.1 kHz en cada epoch. Un clip del corpus es AIFF-C con
    extension .wav; normalizar resuelve ese caso de forma definitiva.
  * El texto se guarda en una sola linea (se colapsan saltos de linea y
    espacios multiples). Se preservan tildes y signos de apertura.
  * `instruct` es obligatorio en CosyVoice 3: `CosyVoice3LM.forward` hace
    `batch['instruct_token']` sin comprobar si existe. Se usa el mismo prefijo
    que el run.sh oficial y que la inferencia zero-shot.
  * El id de utterance se deriva de la ruta relativa (`73/Deje_18.wav` ->
    `73_Deje_18`) y se valida que no colisione ni contenga espacios.

Uso tipico (Colab/Kaggle):

    python kit/build_dataset.py --out /content/work/data --splits train,dev \
        --parquet --precompute --onnx-path /content/models/Fun-CosyVoice3-0.5B

Sin `--precompute` el entrenamiento funciona igual (online feature extraction)
pero cada epoch vuelve a pasar campplus y el tokenizer por todo el corpus.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from collections import OrderedDict

INSTRUCT_DEFAULT = "You are a helpful assistant.<|endofprompt|>"


# --------------------------------------------------------------------------
# entrada
# --------------------------------------------------------------------------
def read_manifest(path):
    """Lee un manifiesto pipe-delimitado y devuelve lista de dicts."""
    rows = []
    with open(path, "r", encoding="utf-8-sig") as f:
        header = f.readline()
        if header.strip() and "audio_path" not in header:
            f.seek(0)  # sin cabecera
        for lineno, line in enumerate(f, start=2):
            line = line.rstrip("\r\n")
            if not line.strip():
                continue
            parts = line.split("|")
            if len(parts) != 4:
                raise ValueError("%s:%d tiene %d campos, se esperaban 4" % (path, lineno, len(parts)))
            audio, spk, text, dur = (p.strip() for p in parts)
            if not audio or not spk or not text:
                raise ValueError("%s:%d tiene campos vacios" % (path, lineno))
            try:
                dur = float(dur)
            except ValueError:
                raise ValueError("%s:%d duracion no numerica: %r" % (path, lineno, dur))
            rows.append({"audio": audio.replace("\\", "/"), "spk": spk, "text": text, "dur": dur})
    return rows


def make_utt_id(rel_path):
    """`73/Deje_18.wav` -> `73_Deje_18` (estable, sin espacios)."""
    stem = rel_path
    for ext in (".wav", ".WAV", ".flac", ".mp3", ".m4a"):
        if stem.endswith(ext):
            stem = stem[: -len(ext)]
            break
    utt = stem.replace("/", "_").replace("\\", "_").replace(" ", "_")
    return utt


def clean_text(text, policy="strip_angle"):
    """Normaliza el texto de entrenamiento.

    policy='raw': solo colapsa espacios.
    policy='strip_angle': ademas elimina '<' y '>' (marcas de interrupcion de la
    transcripcion: `< MINFAR >`, `>3`, `< que va a >`). Decision documentada en
    DATA_QC_REPORT.md 8 y kit/README.md: son artefactos del transcriptor, no
    contenido linguistico, y solo aparecen en un 3,1 % de los clips.
    """
    text = " ".join(text.replace("\r", " ").replace("\n", " ").split())
    if policy == "strip_angle":
        text = text.replace("<", " ").replace(">", " ")
        text = " ".join(text.split())
    return text


def dedupe_rows(rows):
    """Asigna `utt` y elimina filas que apuntan al mismo audio.

    Devuelve (filas_unicas, n_duplicadas). Si hay duplicados se conserva el
    texto mas largo (pasa 1 vez en metadata.csv: 44/Dat_2.wav).
    """
    seen, out, n_dup = {}, [], 0
    for r in rows:
        r["utt"] = make_utt_id(r["audio"])
        if " " in r["utt"]:
            raise ValueError("utt con espacios: %r" % r["utt"])
        if r["utt"] in seen:
            n_dup += 1
            prev = seen[r["utt"]]
            if len(r["text"]) > len(prev["text"]):
                prev.update({"text": r["text"], "dur": r["dur"]})
            continue
        seen[r["utt"]] = r
        out.append(r)
    return out, n_dup


# --------------------------------------------------------------------------
# audio
# --------------------------------------------------------------------------
def normalize_audio(items, data_root, audio_dir, target_sr, log_every=200):
    """Decodifica, mezcla a mono, resamplea y reescribe en PCM16 24 kHz.

    Devuelve dict utt -> duracion real (s) y lista de fallos.
    """
    import torch
    import torchaudio

    os.makedirs(audio_dir, exist_ok=True)
    durations, failures = {}, []
    t0 = time.time()
    for i, it in enumerate(items, start=1):
        src = os.path.join(data_root, it["audio"])
        dst = os.path.join(audio_dir, it["utt"] + ".wav")
        if os.path.exists(dst) and os.path.getsize(dst) > 44:
            info = torchaudio.info(dst)
            durations[it["utt"]] = info.num_frames / float(info.sample_rate)
            continue
        try:
            wav, sr = torchaudio.load(src)
            if wav.shape[0] > 1:
                wav = wav.mean(dim=0, keepdim=True)
            if sr != target_sr:
                wav = torchaudio.transforms.Resample(orig_freq=sr, new_freq=target_sr)(wav)
            wav = wav.clamp(-1.0, 1.0)
            tmp = dst + ".tmp"
            torchaudio.save(tmp, wav, target_sr, encoding="PCM_S", bits_per_sample=16)
            os.replace(tmp, dst)
            durations[it["utt"]] = wav.shape[1] / float(target_sr)
        except Exception as exc:  # noqa: BLE001 - se reporta y se sigue
            failures.append({"utt": it["utt"], "audio": it["audio"], "error": repr(exc)})
        if i % log_every == 0:
            print("  audio %d/%d (%.1fs)" % (i, len(items), time.time() - t0), flush=True)
    return durations, failures


# --------------------------------------------------------------------------
# ficheros Kaldi
# --------------------------------------------------------------------------
def write_kaldi(split_dir, rows, audio_dir, instruct):
    if " " in os.path.abspath(audio_dir):
        raise ValueError(
            "la ruta del audio contiene espacios (%r): wav.scp se parsea con "
            "split() en el pipeline oficial" % audio_dir)
    os.makedirs(split_dir, exist_ok=True)
    with open(os.path.join(split_dir, "wav.scp"), "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write("%s %s\n" % (r["utt"], os.path.join(audio_dir, r["utt"] + ".wav")))
    with open(os.path.join(split_dir, "text"), "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write("%s %s\n" % (r["utt"], r["text"]))
    with open(os.path.join(split_dir, "utt2spk"), "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write("%s %s\n" % (r["utt"], r["spk"]))
    spk2utt = OrderedDict()
    for r in rows:
        spk2utt.setdefault(r["spk"], []).append(r["utt"])
    with open(os.path.join(split_dir, "spk2utt"), "w", encoding="utf-8", newline="\n") as f:
        for spk, utts in spk2utt.items():
            f.write("%s %s\n" % (spk, " ".join(utts)))
    with open(os.path.join(split_dir, "instruct"), "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write("%s %s\n" % (r["utt"], instruct))
    return spk2utt


def write_refs(split_dir, rows, durations, min_ok=3.0):
    """Escribe refs.csv: clip de referencia por speaker (el mas largo).

    Regla fija y reproducible. `quality` = ok si dura >= 3 s (rango recomendado
    por el plan, 3-10 s); si no, low (se marca, no se inventa audio).
    """
    by_spk = OrderedDict()
    for r in rows:
        by_spk.setdefault(r["spk"], []).append(r)
    out = []
    for spk, items in by_spk.items():
        best = max(items, key=lambda r: (durations[r["utt"]], r["utt"]))
        dur = durations[best["utt"]]
        out.append({
            "speaker_id": spk,
            "utt": best["utt"],
            "audio": os.path.join(split_dir, "audio", best["utt"] + ".wav"),
            "text": best["text"],
            "duration": round(dur, 3),
            "quality": "ok" if dur >= min_ok else "low",
        })
    path = os.path.join(split_dir, "refs.csv")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("speaker_id|utt|audio|text|duration|quality\n")
        for r in out:
            f.write("%s|%s|%s|%s|%s|%s\n" % (r["speaker_id"], r["utt"], r["audio"],
                                             r["text"], r["duration"], r["quality"]))
    return path, out


# --------------------------------------------------------------------------
# precalculo de features (campplus + speech tokenizer)
# --------------------------------------------------------------------------
def precompute_features(split_dir, onnx_dir, num_thread=8):
    """Extrae embeddings y speech tokens sin depender del backend CUDA.

    Los scripts oficiales (`tools/extract_*.py`) fijan el provider CUDA para el
    tokenizer; aqui se elige CUDA si esta disponible y CPU si no. Mismo
    preproceso exacto que el pipeline online (`EmbeddingExtractor` y
    `whisper.log_mel_spectrogram`).
    """
    import numpy as np
    import onnxruntime
    import torch
    import torchaudio
    import torchaudio.compliance.kaldi as kaldi
    from concurrent.futures import ThreadPoolExecutor, as_completed
    from tqdm import tqdm

    utt2wav, utt2spk = {}, {}
    with open(os.path.join(split_dir, "wav.scp"), "r", encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split()
            utt2wav[parts[0]] = parts[1]
    with open(os.path.join(split_dir, "utt2spk"), "r", encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split()
            utt2spk[parts[0]] = parts[1]

    available = onnxruntime.get_available_providers()
    tok_providers = ["CUDAExecutionProvider"] if "CUDAExecutionProvider" in available else ["CPUExecutionProvider"]
    print("  onnx providers tokenizer:", tok_providers, flush=True)

    def session(path, providers):
        opt = onnxruntime.SessionOptions()
        opt.graph_optimization_level = onnxruntime.GraphOptimizationLevel.ORT_ENABLE_ALL
        opt.intra_op_num_threads = 1
        return onnxruntime.InferenceSession(path, sess_options=opt, providers=providers)

    emb_sess = session(os.path.join(onnx_dir, "campplus.onnx"), ["CPUExecutionProvider"])
    tok_sess = session(os.path.join(onnx_dir, "speech_tokenizer_v3.onnx"), tok_providers)

    import whisper  # import local: es pesado y solo se necesita aqui

    def job(utt):
        audio, sr = torchaudio.load(utt2wav[utt], backend="soundfile")
        if audio.shape[0] > 1:
            audio = audio.mean(dim=0, keepdim=True)
        if sr != 16000:
            audio = torchaudio.transforms.Resample(orig_freq=sr, new_freq=16000)(audio)
        feat = kaldi.fbank(audio, num_mel_bins=80, dither=0, sample_frequency=16000)
        feat = feat - feat.mean(dim=0, keepdim=True)
        emb = emb_sess.run(None, {emb_sess.get_inputs()[0].name: feat.unsqueeze(0).numpy()})[0].flatten().tolist()

        mel = whisper.log_mel_spectrogram(audio, n_mels=128)
        if audio.shape[1] / 16000.0 > 30.0:
            tokens = []
        else:
            tokens = tok_sess.run(
                None,
                {
                    tok_sess.get_inputs()[0].name: mel.detach().cpu().numpy(),
                    tok_sess.get_inputs()[1].name: np.array([mel.shape[2]], dtype=np.int32),
                },
            )[0].flatten().tolist()
        return utt, emb, tokens

    utt2emb, spk2acc, utt2tok, failed = {}, OrderedDict(), {}, []
    with ThreadPoolExecutor(max_workers=num_thread) as pool:
        futures = [pool.submit(job, u) for u in utt2wav]
        for fut in tqdm(as_completed(futures), total=len(futures), desc="features"):
            try:
                utt, emb, tokens = fut.result()
            except Exception as exc:  # noqa: BLE001
                failed.append(repr(exc))
                continue
            utt2emb[utt] = emb
            utt2tok[utt] = tokens
            spk2acc.setdefault(utt2spk[utt], []).append(emb)

    spk2emb = {k: torch.tensor(v).mean(dim=0).tolist() for k, v in spk2acc.items()}
    torch.save(utt2emb, os.path.join(split_dir, "utt2embedding.pt"))
    torch.save(spk2emb, os.path.join(split_dir, "spk2embedding.pt"))
    torch.save(utt2tok, os.path.join(split_dir, "utt2speech_token.pt"))
    empty_tokens = [u for u, t in utt2tok.items() if len(t) == 0]
    return {
        "n_embedding": len(utt2emb),
        "n_speech_token": len(utt2tok),
        "empty_speech_token": empty_tokens,
        "failures": failed,
    }


# --------------------------------------------------------------------------
# parquet
# --------------------------------------------------------------------------
def build_parquet(split_dir, per_parquet=1000):
    """Replica tools/make_parquet_list.py pero determinista y sin multiprocessing.

    Columnas: utt, audio_data (bytes del wav), wav, text, spk, instruct y,
    si existen los .pt del precalculo, utt_embedding/spk_embedding/speech_token
    (mismos nombres que consume cosyvoice/dataset/processor.py).
    """
    import pandas as pd
    import torch

    def read2(path, n=2):
        out = {}
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                parts = line.rstrip("\n").split(None, n - 1)
                if len(parts) >= n:
                    out[parts[0]] = parts[1]
        return out

    utt2wav = read2(os.path.join(split_dir, "wav.scp"))
    utt2spk = read2(os.path.join(split_dir, "utt2spk"))
    utt2text = read2(os.path.join(split_dir, "text"), n=2)
    utt2instruct = read2(os.path.join(split_dir, "instruct"), n=2) if os.path.exists(os.path.join(split_dir, "instruct")) else {}

    def maybe_pt(name):
        path = os.path.join(split_dir, name)
        return torch.load(path) if os.path.exists(path) else None

    utt2emb, spk2emb, utt2tok = maybe_pt("utt2embedding.pt"), maybe_pt("spk2embedding.pt"), maybe_pt("utt2speech_token.pt")

    utts = list(utt2wav.keys())

    # D-01/D-02: no abortar el parquet entero por un audio/feature ausente. Se
    # omite la utterance, se cuenta el motivo y se informa. Las que queden sin
    # speech_token tambien se omiten: el filtro del pipeline las descartaria y
    # con token vacio romperian el batch.
    skipped = {"missing_audio": [], "missing_embedding": [],
               "missing_speech_token": [], "empty_speech_token": []}
    kept = []
    for u in utts:
        if not os.path.exists(utt2wav[u]):
            skipped["missing_audio"].append(u)
            continue
        if utt2emb is not None and u not in utt2emb:
            skipped["missing_embedding"].append(u)
            continue
        if spk2emb is not None and utt2spk.get(u) not in spk2emb:
            skipped["missing_embedding"].append(u)
            continue
        if utt2tok is not None:
            tok = utt2tok.get(u)
            if tok is None:
                skipped["missing_speech_token"].append(u)
                continue
            if len(tok) == 0:
                skipped["empty_speech_token"].append(u)
                continue
        kept.append(u)
    dropped = {k: len(v) for k, v in skipped.items()}
    if any(dropped.values()):
        print("  [parquet] utts omitidas:", dropped, flush=True)
    utts = kept
    if not utts:
        return {"data_list": None, "n_parquet": 0, "has_features": utt2emb is not None,
                "skipped": dropped}

    pq_dir = os.path.join(split_dir, "parquet")
    if os.path.isdir(pq_dir):
        shutil.rmtree(pq_dir)
    os.makedirs(pq_dir, exist_ok=True)

    data_list = []
    for i, start in enumerate(range(0, len(utts), per_parquet)):
        chunk = utts[start:start + per_parquet]
        df = pd.DataFrame()
        df["utt"] = chunk
        df["audio_data"] = [open(utt2wav[u], "rb").read() for u in chunk]
        df["wav"] = [utt2wav[u] for u in chunk]
        df["text"] = [utt2text[u] for u in chunk]
        df["spk"] = [utt2spk[u] for u in chunk]
        if utt2instruct:
            df["instruct"] = [utt2instruct[u] for u in chunk]
        if utt2emb is not None:
            df["utt_embedding"] = [utt2emb[u] for u in chunk]
        if spk2emb is not None:
            df["spk_embedding"] = [spk2emb[utt2spk[u]] for u in chunk]
        if utt2tok is not None:
            df["speech_token"] = [utt2tok[u] for u in chunk]
        path = os.path.join(pq_dir, "parquet_%09d.tar" % i)
        df.to_parquet(path)
        data_list.append(path)
        print("  parquet %s (%d utts)" % (os.path.basename(path), len(chunk)), flush=True)

    list_path = os.path.join(pq_dir, "data.list")
    with open(list_path, "w", encoding="utf-8", newline="\n") as f:
        for p in data_list:
            f.write(p + "\n")
    return {"data_list": list_path, "n_parquet": len(data_list), "has_features": utt2emb is not None,
            "skipped": dropped}


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="manifests VozLatam -> formato de entrenamiento CosyVoice3")
    ap.add_argument("--manifests", default="data/manifests", help="dir con train.csv/dev.csv")
    ap.add_argument("--data-root", default="data/raw/DTset_organizado", help="raiz de los audios originales")
    ap.add_argument("--out", required=True, help="dir de salida (p.ej. /content/work/data)")
    ap.add_argument("--splits", default="train,dev")
    ap.add_argument("--target-sr", type=int, default=24000)
    ap.add_argument("--instruct", default=INSTRUCT_DEFAULT)
    ap.add_argument("--parquet", action="store_true", help="construir parquet + data.list")
    ap.add_argument("--refs", action="store_true", help="escribir refs.csv (clip mas largo por speaker)")
    ap.add_argument("--precompute", action="store_true", help="precalcular embeddings y speech tokens")
    ap.add_argument("--onnx-path", default="", help="dir con campplus.onnx y speech_tokenizer_v3.onnx")
    ap.add_argument("--num-utts-per-parquet", type=int, default=1000)
    ap.add_argument("--num-thread", type=int, default=8)
    ap.add_argument("--min-frames", type=int, default=25,
                    help="min_length del filtro CV3 para el reporte (frames de 10 ms); debe coincidir con conf/cosyvoice3_lora.yaml")
    ap.add_argument("--text-policy", default="strip_angle", choices=["raw", "strip_angle"],
                    help="limpieza del texto de entrenamiento (ver DATA_QC_REPORT 8)")
    ap.add_argument("--reuse-audio", action="store_true", help="no reescribir audios ya normalizados")
    ap.add_argument("--report", default="", help="ruta del JSON de resumen (por defecto <out>/dataset_report.json)")
    args = ap.parse_args()

    splits = [s.strip() for s in args.splits.split(",") if s.strip()]
    report = {"created": time.strftime("%Y-%m-%dT%H:%M:%S"), "instruct": args.instruct,
              "target_sr": args.target_sr, "splits": {}}

    for split in splits:
        t_split = time.time()
        man = os.path.join(args.manifests, split + ".csv")
        if not os.path.exists(man):
            raise FileNotFoundError(man)
        rows = read_manifest(man)
        n_angle = 0
        for r in rows:
            raw_text = r["text"]
            r["text"] = clean_text(raw_text, args.text_policy)
            if "<" in raw_text or ">" in raw_text:
                n_angle += 1
        rows, n_dup = dedupe_rows(rows)

        split_dir = os.path.join(args.out, split)
        audio_dir = os.path.join(split_dir, "audio")
        durations, failures = {}, []
        if args.reuse_audio:
            for r in rows:
                p = os.path.join(audio_dir, r["utt"] + ".wav")
                if os.path.exists(p):
                    import torchaudio
                    info = torchaudio.info(p)
                    durations[r["utt"]] = info.num_frames / float(info.sample_rate)
        if not args.reuse_audio or len(durations) < len(rows):
            durations, failures = normalize_audio(rows, args.data_root, audio_dir, args.target_sr)
        n_empty_text = sum(1 for r in rows if not r["text"])
        rows = [r for r in rows if r["text"]]
        rows = [r for r in rows if r["utt"] in durations]

        spk2utt = write_kaldi(split_dir, rows, audio_dir, args.instruct)

        durs = [durations[r["utt"]] for r in rows]
        short = [r["utt"] for r in rows if durations[r["utt"]] * 100.0 < args.min_frames]
        stats = {
            "n_clips": len(rows),
            "n_speakers": len(spk2utt),
            "text_policy": args.text_policy,
            "clips_with_angle_marks": n_angle,
            "dropped_duplicate_rows": n_dup,
            "dropped_empty_text": n_empty_text,
            "min": round(min(durs), 3) if durs else None,
            "p50": round(sorted(durs)[len(durs) // 2], 3) if durs else None,
            "max": round(max(durs), 3) if durs else None,
            "total_minutes": round(sum(durs) / 60.0, 3) if durs else 0.0,
            "dropped_by_filter": len(short),
            "dropped_utts": short[:50],
            "audio_failures": failures,
        }

        if args.precompute:
            if not args.onnx_path:
                raise SystemExit("--precompute requiere --onnx-path")
            print("[%s] precalculando features..." % split, flush=True)
            stats["precompute"] = precompute_features(split_dir, args.onnx_path, args.num_thread)

        if args.refs:
            refs_path, refs = write_refs(split_dir, rows, durations)
            stats["refs"] = {"path": refs_path, "n": len(refs),
                             "low_quality": [r["speaker_id"] for r in refs if r["quality"] == "low"]}

        if args.parquet:
            print("[%s] construyendo parquet..." % split, flush=True)
            stats["parquet"] = build_parquet(split_dir, args.num_utts_per_parquet)

        stats["seconds"] = round(time.time() - t_split, 1)
        report["splits"][split] = stats
        print("[%s] %d clips / %d speakers / %.2f min / %d caen bajo el filtro (%.1fs)" % (
            split, stats["n_clips"], stats["n_speakers"], stats["total_minutes"],
            stats["dropped_by_filter"], stats["seconds"]), flush=True)

    report_path = args.report or os.path.join(args.out, "dataset_report.json")
    os.makedirs(os.path.dirname(os.path.abspath(report_path)), exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print("reporte:", report_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
