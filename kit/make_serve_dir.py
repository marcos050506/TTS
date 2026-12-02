#!/usr/bin/env python3
"""VozLatam - construye un directorio de serving con un llm.pt concreto.

`CosyVoice3(model_dir)` espera un directorio con `cosyvoice.yaml`, `llm.pt`,
`flow.pt`, `hift.pt`, los ONNX y `CosyVoice-BlankEN/`. Entrenar produce solo un
`llm.pt` nuevo, asi que en lugar de copiar ~3 GB por variante se enlazan los
demas ficheros y se copia (o enlaza) el LLM elegido.

Uso:

    python kit/make_serve_dir.py \
        --model-dir /content/work/models/Fun-CosyVoice3-0.5B \
        --llm       /content/work/exp/lora_r32/llm_lora.pt \
        --out       /content/work/serve/lora_r32 \
        [--copy-llm]   # copia el LLM en vez de enlazarlo

No modifica el directorio del modelo base.
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys


def main():
    ap = argparse.ArgumentParser(description="directorio de serving con llm.pt propio")
    ap.add_argument("--model-dir", required=True)
    ap.add_argument("--llm", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--copy-llm", action="store_true")
    args = ap.parse_args()

    if not os.path.isdir(args.model_dir):
        raise SystemExit("no existe --model-dir: %s" % args.model_dir)
    if not os.path.isfile(args.llm):
        raise SystemExit("no existe --llm: %s" % args.llm)
    os.makedirs(args.out, exist_ok=True)

    linked, copied = [], []
    for name in os.listdir(args.model_dir):
        if name == "llm.pt":
            continue
        src = os.path.abspath(os.path.join(args.model_dir, name))
        dst = os.path.join(args.out, name)
        if os.path.islink(dst):
            if os.path.exists(dst):
                continue          # enlace valido ya presente
            os.remove(dst)        # enlace roto: se rehace
        elif os.path.exists(dst):
            continue
        try:
            os.symlink(src, dst)
            linked.append(name)
        except (OSError, NotImplementedError):
            if os.path.isdir(src):
                shutil.copytree(src, dst)
            else:
                shutil.copy2(src, dst)
            copied.append(name)

    dst_llm = os.path.join(args.out, "llm.pt")
    if os.path.exists(dst_llm) or os.path.islink(dst_llm):
        os.remove(dst_llm)
    if args.copy_llm:
        shutil.copyfile(args.llm, dst_llm)
    else:
        try:
            os.symlink(os.path.abspath(args.llm), dst_llm)
        except (OSError, NotImplementedError):
            shutil.copyfile(args.llm, dst_llm)

    required = ["cosyvoice.yaml", "llm.pt", "flow.pt", "hift.pt",
                "campplus.onnx", "speech_tokenizer_v3.onnx", "CosyVoice-BlankEN"]
    missing = [r for r in required if not os.path.exists(os.path.join(args.out, r))]
    print("enlazados: %d | copiados: %d | llm: %s (%.2f GB)" % (
        len(linked), len(copied), os.path.basename(args.llm), os.path.getsize(args.llm) / 1e9))
    if missing:
        print("FALTAN:", missing)
        return 1
    print("ok:", args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
