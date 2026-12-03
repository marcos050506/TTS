#!/usr/bin/env python3
"""VozLatam - fine-tuning LoRA de CosyVoice 3 (solo el LLM) sobre el corpus real.

Por que existe este script: `cosyvoice/bin/train.py` del repo oficial no tiene
LoRA (entrena `--model llm` completo con Adam) y guarda checkpoints de ~2 GB por
epoch. Este fork mantiene intacto el pipeline de datos, el Executor y el
bucle de entrenamiento oficial, y solo cambia:

  1. Inyeccion de adaptadores LoRA (peft) sobre el `Qwen2Model` interno del LLM
     (`model.llm.model.model`), con el resto del modelo congelado.
     NO se envuelve el `Qwen2ForCausalLM` (`model.llm.model`): `CosyVoice3LM`
     hereda de `Qwen2LM` y su `forward` accede a
     `self.llm.model.model.embed_tokens` (llm.py:366 y :390). Envolver el
     ForCausalLM inserta un nivel y desplaza esa cadena (AttributeError);
     envolviendo el Qwen2Model la cadena se mantiene.
     El checkpoint base se carga ANTES de inyectar: asi los nombres de las
     matrices originales (`...q_proj.weight`) coinciden y no se pierde nada.
  2. Checkpoints por epoch SOLO con pesos LoRA (~decenas de MB en vez de 2 GB):
     se reemplaza `save_model` dentro de `cosyvoice.utils.executor`.
  3. Export final `merge_and_unload()` con los nombres de parametros originales,
     de forma que el `llm.pt` resultante se puede servir con el repo sin peft.
  4. `--limit-batches` para el smoke test (S1) y `--max-epochs`, `--lr`,
     `--grad-accum` para no tener que editar el yaml en cada prueba.

Requiere torchrun (el modelo se envuelve en DDP aunque haya 1 GPU):

    torchrun --nproc_per_node=1 kit/train_lora.py \
        --model llm \
        --config kit/conf/cosyvoice3_lora.yaml \
        --train_data work/data/train/parquet/data.list \
        --cv_data    work/data/dev/parquet/data.list \
        --qwen_pretrain_path models/Fun-CosyVoice3-0.5B/CosyVoice-BlankEN \
        --checkpoint models/Fun-CosyVoice3-0.5B/llm.pt \
        --onnx_path  models/Fun-CosyVoice3-0.5B \
        --model_dir  work/exp/lora --tensorboard_dir work/tb \
        --lora_rank 32 --lora_alpha 64 --lora_targets q_proj,k_proj,v_proj,o_proj \
        --max_epochs 30 --lr 1e-5 --grad_accum 4 --dtype fp32

Notas de hardware (verificado en el codigo, no supuesto):
  * `--dtype bf16` solo en GPU Ampere+ (A100/L4/4090). En T4/P100 usar fp32 o
    fp16 (fp16 activa GradScaler y autocast fp16).
  * El pipeline oficial usa online feature extraction si `--onnx_path` esta
    definido. Si el parquet ya trae `utt_embedding`/`speech_token`
    (kit/build_dataset.py --precompute), se pueden usar directamente.
"""

from __future__ import annotations

import argparse
import copy
import datetime
import hashlib
import json
import logging
import os
import re
import sys

import torch
import torch.distributed as dist

logging.getLogger("matplotlib").setLevel(logging.WARNING)


def sha256_file(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def count_trainable(model):
    total = sum(p.numel() for p in model.parameters())
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    return total, trainable


def lora_state_dict(state_dict):
    """Solo los tensores de los adaptadores (peft los nombra con `lora_`)."""
    return {k: v for k, v in state_dict.items() if "lora_" in k}


def unwrap(model):
    return model.module if hasattr(model, "module") else model


class LimitedLoader:
    """Corta un DataLoader tras N batches (smoke test sin tocar el Executor)."""

    def __init__(self, loader, limit):
        self.loader, self.limit = loader, limit

    def __iter__(self):
        for i, batch in enumerate(self.loader):
            if i >= self.limit:
                return
            yield batch

    def __len__(self):
        return min(self.limit, len(self.loader))


def parse_epoch_from_path(path):
    """Extrae el número de epoch del nombre del archivo: epoch_123.lora.pt -> 123"""
    m = re.search(r"epoch_(\d+)", os.path.basename(path))
    return int(m.group(1)) if m else -1


def get_args():
    parser = argparse.ArgumentParser(description="VozLatam LoRA SFT para CosyVoice3")
    parser.add_argument("--train_engine", default="torch_ddp", choices=["torch_ddp"],
                        help="solo torch_ddp: peft + deepspeed no esta soportado")
    parser.add_argument("--model", default="llm", choices=["llm"])
    parser.add_argument("--config", required=True)
    parser.add_argument("--train_data", required=True)
    parser.add_argument("--cv_data", required=True)
    parser.add_argument("--qwen_pretrain_path", default=None)
    parser.add_argument("--onnx_path", default=None)
    parser.add_argument("--checkpoint", required=True, help="llm.pt base de Fun-CosyVoice3-0.5B")
    parser.add_argument("--resume_lora", default=None, help="adapter/checkpoint LoRA previo")
    parser.add_argument("--model_dir", required=True)
    parser.add_argument("--tensorboard_dir", default="tensorboard")
    parser.add_argument("--ddp.dist_backend", dest="dist_backend", default="nccl", choices=["nccl", "gloo"])
    parser.add_argument("--num_workers", default=2, type=int)
    parser.add_argument("--prefetch", default=50, type=int)
    parser.add_argument("--pin_memory", action="store_true", default=True)
    parser.add_argument("--use_amp", action="store_true", default=False,
                        help="compatibilidad; el dtype real lo fija --dtype")
    parser.add_argument("--dtype", default="fp32", choices=["fp32", "fp16", "bf16"])
    parser.add_argument("--timeout", default=60, type=int)
    # LoRA
    parser.add_argument("--lora_rank", type=int, default=32)
    parser.add_argument("--lora_alpha", type=int, default=64)
    parser.add_argument("--lora_dropout", type=float, default=0.05)
    parser.add_argument("--lora_targets", default="q_proj,k_proj,v_proj,o_proj")
    # overrides de entrenamiento
    parser.add_argument("--max_epochs", type=int, default=-1)
    parser.add_argument("--lr", type=float, default=-1.0)
    parser.add_argument("--grad_accum", type=int, default=-1)
    parser.add_argument("--limit_batches", type=int, default=-1, help="smoke test: batches por epoch")
    parser.add_argument("--max_frames", type=int, default=-1, help="override de batch.max_frames_in_batch (OOM en T4)")
    parser.add_argument("--min_frames", type=int, default=-1, help="override de filter.min_length (frames de 10 ms)")
    parser.add_argument("--merge_out", default="", help="ruta del llm.pt fusionado")
    parser.add_argument("--save_init", action="store_true", default=False)
    return parser.parse_args()


def main():
    from hyperpyyaml import load_hyperpyyaml

    from cosyvoice.utils.executor import Executor
    from cosyvoice.utils import train_utils
    from cosyvoice.utils.train_utils import (
        init_distributed, init_dataset_and_dataloader, init_optimizer_and_scheduler,
        init_summarywriter, check_modify_and_save_config, wrap_cuda_model,
    )

    args = get_args()
    if args.onnx_path:
        os.environ["onnx_path"] = args.onnx_path
    else:
        os.environ.pop("onnx_path", None)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    os.makedirs(args.model_dir, exist_ok=True)

    override_dict = {k: None for k in ["llm", "flow", "hift", "hifigan"] if k != args.model}
    if args.qwen_pretrain_path is not None:
        override_dict["qwen_pretrain_path"] = args.qwen_pretrain_path
    with open(args.config, "r", encoding="utf-8") as f:
        configs = load_hyperpyyaml(f, overrides=override_dict)
    configs["train_conf"].update(vars(args))
    if args.max_epochs > 0:
        configs["train_conf"]["max_epoch"] = args.max_epochs
    if args.lr > 0:
        configs["train_conf"]["optim_conf"]["lr"] = args.lr
    if args.grad_accum > 0:
        configs["train_conf"]["accum_grad"] = args.grad_accum
    # `batch` y `filter` son functools.partial dentro de data_pipeline: mutar
    # `keywords` afecta a la misma instancia que consume el Dataset.
    try:
        if args.max_frames > 0:
            configs["batch"].keywords["max_frames_in_batch"] = args.max_frames
        if args.min_frames > 0:
            configs["filter"].keywords["min_length"] = args.min_frames
    except AttributeError as exc:
        logging.warning("no se pudieron aplicar overrides de batch/filter: %r", exc)

    init_distributed(args)
    rank = int(os.environ.get("RANK", 0))
    train_dataset, cv_dataset, train_loader, cv_loader = init_dataset_and_dataloader(
        args, configs, gan=False, dpo=False)
    configs = check_modify_and_save_config(args, configs)
    configs["train_conf"]["dtype"] = args.dtype  # override explicito (T4 != bf16)

    model = configs[args.model]

    # 1) checkpoint base ANTES de inyectar LoRA: los nombres coinciden exactamente
    base_sha = ""
    if args.checkpoint and os.path.exists(args.checkpoint):
        state = torch.load(args.checkpoint, map_location="cpu")
        missing, unexpected = model.load_state_dict(state, strict=False)
        if rank == 0:
            logging.info("checkpoint base cargado: %d missing / %d unexpected", len(missing), len(unexpected))
            if len(missing) > 4:
                logging.warning("faltan %d claves; revisa que --checkpoint sea llm.pt de CosyVoice3", len(missing))
        base_sha = sha256_file(args.checkpoint)
    else:
        raise SystemExit("checkpoint base no encontrado: %s" % args.checkpoint)

    # 2) inyeccion LoRA
    from peft import LoraConfig, get_peft_model
    targets = [t.strip() for t in args.lora_targets.split(",") if t.strip()]
    lora_cfg = LoraConfig(
        r=args.lora_rank,
        lora_alpha=args.lora_alpha,
        lora_dropout=args.lora_dropout,
        bias="none",
        target_modules=targets,
        task_type="CAUSAL_LM",
    )
    # Se envuelve el Qwen2Model interno, NO el Qwen2ForCausalLM: Qwen2LM.forward
    # usa `self.llm.model.model.embed_tokens` y PeftModel inserta un nivel de
    # forwarding (`PeftModel.model` -> ForCausalLM). Con el Qwen2Model envuelto,
    # `self.llm.model` sigue siendo el ForCausalLM y `.model` es el PeftModel,
    # de modo que `.embed_tokens` se resuelve por forwarding a Qwen2Model.
    inner = model.llm.model.model  # Qwen2Model (contiene q/k/v/o_proj)
    model.llm.model.model = get_peft_model(inner, lora_cfg)
    for name, p in model.named_parameters():
        p.requires_grad = "lora_" in name
    total, trainable = count_trainable(model)
    if rank == 0:
        logging.info("LoRA r=%d alpha=%d dropout=%.2f targets=%s", args.lora_rank, args.lora_alpha,
                     args.lora_dropout, targets)
        logging.info("parametros: %.2fM totales, %.3fM entrenables (%.3f %%)",
                     total / 1e6, trainable / 1e6, 100.0 * trainable / max(total, 1))
        # sanity: la cadena de atributos que usa el forward de CosyVoice3LM
        assert callable(model.llm.model.model.embed_tokens)

    # 3) Resume real: restaurar pesos LoRA + optimizer + scheduler + epoch + step
    start_epoch = 0
    resume_step = 0
    if args.resume_lora:
        state = torch.load(args.resume_lora, map_location="cpu")
        # Cargar pesos LoRA
        model.load_state_dict(state, strict=False)
        # Restaurar optimizer, scheduler, epoch, step si están en el checkpoint
        if "optimizer" in state and "scheduler" in state and "epoch" in state and "step" in state:
            # Estos se restaurarán después de crear optimizer/scheduler
            resume_step = state["step"]
            start_epoch = state["epoch"] + 1  # siguiente epoch
            logging.info("resume completo desde %s: epoch=%d, step=%d", args.resume_lora, state["epoch"], state["step"])
        else:
            logging.info("reanudado solo pesos desde %s (sin optimizer/scheduler/epoch)", args.resume_lora)

    model = wrap_cuda_model(args, model)
    model, optimizer, scheduler, _, _ = init_optimizer_and_scheduler(args, configs, model, gan=False)

    # Restaurar optimizer y scheduler si hay resume completo
    if args.resume_lora and "optimizer" in state and "scheduler" in state:
        optimizer.load_state_dict(state["optimizer"])
        scheduler.load_state_dict(state["scheduler"])
        scheduler.set_step(resume_step)
        logging.info("optimizer y scheduler restaurados, step=%d", resume_step)
    else:
        scheduler.set_step(0)

    def save_adapter_only(m, model_name, info_dict):
        """Reemplaza train_utils.save_model: guarda solo los pesos LoRA + optimizer + scheduler + epoch + step."""
        if int(os.environ.get("RANK", 0)) != 0:
            return
        sd = lora_state_dict(unwrap(m).state_dict())
        # Incluir optimizer, scheduler, epoch, step para resume real
        save_dict = {
            **sd,
            "epoch": info_dict["epoch"],
            "step": info_dict["step"],
            "optimizer": optimizer.state_dict(),
            "scheduler": scheduler.state_dict(),
        }
        path = os.path.join(info_dict["model_dir"], "%s.lora.pt" % model_name)
        torch.save(save_dict, path)
        logging.info("adaptador guardado: %s (%.1f MB)", path, os.path.getsize(path) / 1e6)

    import cosyvoice.utils.executor as executor_mod
    executor_mod.save_model = save_adapter_only

    info = copy.deepcopy(configs["train_conf"])
    info["step"] = resume_step
    info["epoch"] = start_epoch - 1  # se incrementa al inicio del bucle
    if args.save_init and start_epoch == 0:
        save_adapter_only(model, "init", info)

    writer = init_summarywriter(args)
    executor = Executor(gan=False, ref_model=None, dpo_loss=None)
    executor.step = resume_step

    # GradScaler: API nueva torch.amp.GradScaler("cuda") con fallback a la vieja
    scaler = None
    if args.dtype == "fp16":
        try:
            scaler = torch.amp.GradScaler("cuda")
        except AttributeError:
            # Fallback para torch < 2.0
            scaler = torch.cuda.amp.GradScaler()

    if args.limit_batches > 0:
        train_loader = LimitedLoader(train_loader, args.limit_batches)
        cv_loader = LimitedLoader(cv_loader, args.limit_batches)

    try:
        batch_frames = configs["batch"].keywords.get("max_frames_in_batch")
    except AttributeError:
        batch_frames = None
    meta = {
        "created": datetime.datetime.now().isoformat(timespec="seconds"),
        "base_checkpoint": os.path.abspath(args.checkpoint),
        "base_checkpoint_sha256": base_sha,
        "train_data": os.path.abspath(args.train_data),
        "train_data_sha256": sha256_file(args.train_data),
        "cv_data": os.path.abspath(args.cv_data),
        "cv_data_sha256": sha256_file(args.cv_data),
        "lora": {"rank": args.lora_rank, "alpha": args.lora_alpha,
                 "dropout": args.lora_dropout, "targets": targets},
        "dtype": args.dtype,
        "lr": configs["train_conf"]["optim_conf"]["lr"],
        "accum_grad": configs["train_conf"]["accum_grad"],
        "max_epoch": info["max_epoch"],
        "batch_frames": batch_frames,
        "torch": torch.__version__,
        "cuda": torch.version.cuda,
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        "trainable_params": trainable,
        "total_params": total,
    }
    with open(os.path.join(args.model_dir, "train_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    # 4) bucle de entrenamiento (identico al oficial, con limpieza de adaptadores)
    # Track best dev loss for checkpoint selection
    best_dev_loss = float("inf")
    best_dev_epoch = -1

    for epoch in range(start_epoch, info["max_epoch"]):
        executor.epoch = epoch
        train_dataset.set_epoch(epoch)
        dist.barrier()
        group_join = dist.new_group(backend="gloo", timeout=datetime.timedelta(seconds=args.timeout))
        executor.train_one_epoc(model, optimizer, scheduler, train_loader, cv_loader,
                                writer, info, scaler, group_join)
        dist.destroy_process_group(group_join)

        # Conservar checkpoints: (a) mejor en dev si hay cv-loss, (b) último epoch
        # El Executor llama a save_model al final de cada epoch (on_batch_end=True)
        # con model_name = 'epoch_{}_whole'.format(self.epoch)
        # El cv-loss se loguea en log_per_save (train_utils.py:352-367)
        # pero no se expone directamente en info_dict. Intentamos leerlo del TensorBoard
        # o del log. Si no está disponible, conservamos los 2 de mayor epoch.
        if int(os.environ.get("RANK", 0)) == 0:
            adapters = [os.path.join(args.model_dir, f) for f in os.listdir(args.model_dir)
                        if f.startswith("epoch_") and f.endswith(".lora.pt")]
            # Parsear epoch de cada archivo
            adapters_with_epoch = [(parse_epoch_from_path(p), p) for p in adapters]
            adapters_with_epoch.sort(key=lambda x: x[0])  # ordenar por epoch

            # Intentar determinar el mejor en dev leyendo el cv-loss del TensorBoard
            # (requiere que el writer haya logueado 'CV/loss' en log_per_save)
            # Nota: el Executor oficial no expone cv-loss en info_dict tras cv().
            # Si se necesita "mejor en dev", hay que exponerlo en executor.py o leerlo del TB.
            # Por ahora: conservar el último (mayor epoch) y el penúltimo.
            # TODO: si se expone cv-loss en info_dict['loss_dict'] tras cv(), usar ese.
            # Comentario: "mejor en dev" requiere exponer el cv-loss en el Executor.

            # Mantener solo los 2 de mayor epoch
            for old_epoch, old_path in adapters_with_epoch[:-2]:
                try:
                    os.remove(old_path)
                    logging.info("checkpoint antiguo eliminado: %s", old_path)
                except OSError:
                    pass

        if args.limit_batches > 0:
            break

    # 5) export fusionado (nombres originales, sin peft)
    model.eval()
    peft_model = unwrap(model).llm.model.model
    merged = peft_model.merge_and_unload()
    unwrap(model).llm.model.model = merged
    out = args.merge_out or os.path.join(args.model_dir, "llm_lora.pt")
    sd = {k: v.detach().cpu() for k, v in unwrap(model).state_dict().items()}
    assert not any("lora_" in k for k in sd), "quedaron claves LoRA en el state dict fusionado"
    torch.save(sd, out)
    meta["merged_checkpoint"] = os.path.abspath(out)
    meta["merged_checkpoint_sha256"] = sha256_file(out)
    meta["merged_params"] = len(sd)
    with open(os.path.join(args.model_dir, "train_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    if int(os.environ.get("RANK", 0)) == 0:
        logging.info("modelo fusionado: %s (%.2f GB)", out, os.path.getsize(out) / 1e9)
    return 0


if __name__ == "__main__":
    sys.exit(main())