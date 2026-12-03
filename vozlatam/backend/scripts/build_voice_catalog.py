#!/usr/bin/env python3
"""
Construye el catálogo de voces para VozLatam MVP.

Lee manifests/{train,dev,eval}.csv (formato pipe: audio_path|speaker_id|text|duracion)
y DTset_organizado/. Elige 1 referencia por speaker (clip 3-10s con texto no vacío,
prioridad split train; fallback al más largo). Copia el WAV tal cual (NO re-muestrea)
y lee sample_rate con stdlib wave. Escribe data/voices.json y data/refs/{voice_id}.wav.

voice_id = speaker_id saneado (minúsculas, [a-z0-9_]).
"""

import csv
import json
import re
import shutil
import wave
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Rutas base
ROOT = Path(__file__).resolve().parent.parent.parent.parent  # repo root
MANIFESTS_DIR = ROOT / "data" / "manifests"
DATASET_DIR = ROOT / "data" / "raw" / "DTset_organizado"
OUTPUT_DIR = ROOT / "vozlatam" / "backend" / "data"
REFS_DIR = OUTPUT_DIR / "refs"
VOICES_FILE = OUTPUT_DIR / "voices.json"

# Splits en orden de prioridad
SPLITS = ["train", "dev", "eval"]
SPLIT_FILES = {
    "train": MANIFESTS_DIR / "train.csv",
    "dev": MANIFESTS_DIR / "dev.csv",
    "eval": MANIFESTS_DIR / "eval.csv",
}

# Configuración de selección
MIN_DURATION = 3.0
MAX_DURATION = 10.0


def sanitize_voice_id(speaker_id: str) -> str:
    """Convierte speaker_id a voice_id válido: minúsculas, solo [a-z0-9_]."""
    # Reemplazar caracteres no alfanuméricos con _
    sanitized = re.sub(r"[^a-z0-9_]", "_", speaker_id.lower())
    # Colapsar múltiples _ en uno
    sanitized = re.sub(r"_+", "_", sanitized)
    # Quitar _ al inicio/final
    return sanitized.strip("_")


def read_manifest(csv_path: Path) -> List[Dict]:
    """Lee un CSV pipe-delimitado y retorna lista de dicts."""
    rows = []
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter="|")
        for row in reader:
            # Normalizar claves
            row = {k.strip(): v.strip() for k, v in row.items()}
            rows.append(row)
    return rows


def get_wav_info(wav_path: Path) -> Tuple[int, float]:
    """Lee sample_rate y duración de un WAV usando stdlib wave."""
    with wave.open(str(wav_path), "rb") as wf:
        sample_rate = wf.getframerate()
        n_frames = wf.getnframes()
        duration = n_frames / sample_rate if sample_rate > 0 else 0.0
    return sample_rate, duration


def select_best_reference(
    speaker_rows: List[Dict], split_priority: List[str]
) -> Optional[Dict]:
    """
    Selecciona la mejor referencia para un speaker.
    Criterios:
    1. Clip de 3-10s con texto no vacío, preferentemente de split train
    2. Fallback: clip más largo disponible con texto no vacío
    """
    # Filtrar filas con texto no vacío
    valid_rows = [r for r in speaker_rows if r.get("text", "").strip()]

    if not valid_rows:
        return None

    # Intentar por prioridad de split
    for split in split_priority:
        split_rows = [r for r in valid_rows if r.get("split") == split]
        # Filtrar por duración 3-10s
        duration_filtered = [
            r for r in split_rows
            if MIN_DURATION <= float(r.get("duracion", 0)) <= MAX_DURATION
        ]
        if duration_filtered:
            # Elegir el de duración más cercana a 5s (centro del rango)
            return min(duration_filtered, key=lambda r: abs(float(r["duracion"]) - 5.0))

    # Fallback: el clip más largo con texto no vacío (cualquier split)
    return max(valid_rows, key=lambda r: float(r.get("duracion", 0)))


def build_catalog():
    """Función principal para construir el catálogo."""
    print(f"[INFO] Leyendo manifests desde: {MANIFESTS_DIR}")
    print(f"[INFO] Dataset en: {DATASET_DIR}")
    print(f"[INFO] Salida en: {OUTPUT_DIR}")

    # Verificar que existen los archivos
    for split, path in SPLIT_FILES.items():
        if not path.exists():
            print(f"[WARN] Manifest no encontrado: {path}")
        else:
            print(f"[OK]  Manifest {split}: {path}")

    if not DATASET_DIR.exists():
        raise FileNotFoundError(f"Dataset no encontrado: {DATASET_DIR}")

    # Crear directorios de salida
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    REFS_DIR.mkdir(parents=True, exist_ok=True)

    # Leer todos los manifests y agrupar por speaker_id
    speaker_rows: Dict[str, List[Dict]] = {}

    for split in SPLITS:
        csv_path = SPLIT_FILES[split]
        if not csv_path.exists():
            continue
        rows = read_manifest(csv_path)
        for row in rows:
            row["split"] = split
            speaker_id = row.get("speaker_id", "").strip()
            if speaker_id:
                speaker_rows.setdefault(speaker_id, []).append(row)

    print(f"\n[INFO] Speakers unicos encontrados: {len(speaker_rows)}")

    # Procesar cada speaker
    voices = []
    copied = 0
    skipped = 0

    for speaker_id, rows in sorted(speaker_rows.items()):
        voice_id = sanitize_voice_id(speaker_id)

        # Seleccionar mejor referencia
        best = select_best_reference(rows, SPLITS)
        if not best:
            print(f"  [SKIP] {speaker_id} ({voice_id}): sin referencias válidas")
            skipped += 1
            continue

        # Ruta al archivo de audio original
        audio_rel_path = best["audio_path"]
        src_wav = DATASET_DIR / audio_rel_path

        if not src_wav.exists():
            print(f"  [ERR] {speaker_id} ({voice_id}): archivo no existe: {src_wav}")
            skipped += 1
            continue

        # Leer info del WAV
        try:
            sample_rate, duration = get_wav_info(src_wav)
        except Exception as e:
            print(f"  [ERR] {speaker_id} ({voice_id}): error leyendo WAV: {e}")
            skipped += 1
            continue

        # Copiar WAV a refs/
        dst_wav = REFS_DIR / f"{voice_id}.wav"
        try:
            shutil.copy2(src_wav, dst_wav)
        except Exception as e:
            print(f"  [ERR] {speaker_id} ({voice_id}): error copiando: {e}")
            skipped += 1
            continue

        # Crear entrada de voz
        voice = {
            "id": voice_id,
            "name": speaker_id,
            "split": best["split"],
            "duration_s": round(duration, 2),
            "ref_url": f"/api/v1/voices/{voice_id}/ref",
            "ref_text": best["text"],
            "lang": "es-CU",
            "tags": ["cubano"],
            "sample_rate": sample_rate,
        }
        voices.append(voice)
        copied += 1
        print(f"  [OK] {speaker_id} -> {voice_id} (split={best['split']}, dur={duration:.2f}s, sr={sample_rate}Hz)")

    # Escribir voices.json
    with open(VOICES_FILE, "w", encoding="utf-8") as f:
        json.dump(voices, f, ensure_ascii=False, indent=2)

    print(f"\n[INFO] Catalogo generado: {VOICES_FILE}")
    print(f"   Voces copiadas: {copied}")
    print(f"   Speakers omitidos: {skipped}")
    print(f"   Total speakers: {len(speaker_rows)}")

    # Verificar archivos de referencia
    ref_files = list(REFS_DIR.glob("*.wav"))
    print(f"   Archivos .wav en refs/: {len(ref_files)}")

    return voices


if __name__ == "__main__":
    build_catalog()