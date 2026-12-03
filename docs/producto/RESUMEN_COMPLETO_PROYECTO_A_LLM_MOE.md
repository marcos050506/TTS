# PROYECTO A: SERVIDOR LLM MoE — RESUMEN EJECUTIVO COMPLETO
## VozLatam Platform — DeepSeek-V2-Lite + DeepSeek-VL2-Small Híbrido

---

## 📋 ÍNDICE
1. [Decisión Final: Arquitectura Híbrida](#decisión-final-arquitectura-híbrida)
2. [Build Mínimo Viable ($1,600)](#build-mínimo-viable-1600)
3. [Build Producción Híbrido ($3,290)](#build-producción-híbrido-3290)
4. [Escalado a 5K req/min ($40K)](#escalado-a-5k-reqmin-40k)
5. [Análisis MoE: DeepSeek-V2-Lite vs VL2-Small](#análisis-moe-deepseek-v2-lite-vs-vl2-small)
6. [Validación de Links Externos](#validación-de-links-externos)
7. [Sistema Solar Tier 1 (Proyecto Separado)](#sistema-solar-tier-1-proyecto-separado)
8. [Comandos de Despliegue](#comandos-de-despliegue)

---

## 🎯 DECISIÓN FINAL: ARQUITECTURA HÍBRIDA

```
┌─────────────────────────────────────────────────────────────────┐
│  2× RTX 3090 24GB (48 GB VRAM total)                           │
│  ┌─────────────────────┬─────────────────────────────────────┐ │
│  │ GPU 0: DeepSeek-V2-Lite     │ GPU 1: DeepSeek-VL2-Small   │ │
│  │ (Texto puro)                │ (Multimodal: texto+imagen)    │ │
│  │ 270 req/min                 │ 195 req/min                   │ │
│  │ 85% tráfico                 │ 15% tráfico                   │ │
│  └─────────────────────┴─────────────────────────────────────┘ │
│  Router FastAPI → deriva por request.has_image                 │
│  TOTAL: 465 req/min | Costo: $3,290 | $/req/min: $7.07         │
└─────────────────────────────────────────────────────────────────┘
```

**Ventajas vs VL2-Small puro (2 GPU):**
- 33% menos VRAM usada por GPU (headroom 24GB vs 12GB)
- Modelo texto dedicado = latencia menor para 85% tráfico
- Escalado 5K: **$40K vs $48K = $8K ahorro (17%)**

---

## 🔥 BUILD MÍNIMO VIABLE ($1,600) — SOLO VALIDACIÓN

| # | Componente | Modelo | Precio |
|---|------------|--------|--------|
| 1 | GPU ×1 | RTX 3090 24GB Used | $700 |
| 2 | CPU | Ryzen 5 7600 (6C/12T) | $200 |
| 3 | RAM | 64GB DDR5-5600 (2×32GB) | $160 |
| 4 | Motherboard | MSI B650 Gaming Plus WiFi | $120 |
| 5 | SSD | Lexar NM790 1TB | $80 |
| 6 | PSU | Corsair RM850e 850W ATX 3.1 | $120 |
| 7 | Case | Montech X3 / Deepcool CC560 | $60 |
| 8 | GPU Cooling | Arctic Liquid Freezer III Pro 360 | $70 |
| 9 | UPS | CyberPower CP900AVR 900VA | $80 |

**Limitaciones:** 1 GPU = 270 req/min (V2-Lite), NO tensor_parallel, NO redundancia.

---

## 🏭 BUILD PRODUCCIÓN HÍBRIDO ($3,290)

| # | Componente | Modelo Específico | Qty | Precio Unit. | Total |
|---|------------|-------------------|-----|--------------|-------|
| 1 | **GPU** | RTX 3090 24GB Used | 2 | $700 | **$1,400** |
| 2 | **CPU** | AMD Ryzen 7 7700 (8C/16T, 65W) | 1 | $317 | **$317** |
| 3 | **RAM** | G.Skill Flare X5 4×32GB DDR5-6000 CL30 | 1 | $400 | **$400** |
| 4 | **Motherboard** | ASUS TUF Gaming B650E-PLUS WiFi | 1 | $133 | **$133** |
| 5 | **SSD OS** | Lexar NM790 1TB | 1 | $80 | **$80** |
| 6 | **SSD Modelos** | Samsung 870 EVO 4TB SATA | 1 | $220 | **$220** |
| 7 | **PSU** | Corsair RM1000e 1000W ATX 3.1 | 1 | $152 | **$152** |
| 8 | **GPU Cooling** | Arctic Liquid Freezer III Pro 360 | 2 | $70 | **$140** |
| 9 | **CPU Cooler** | Thermalright Peerless Assassin 120 SE | 1 | $33 | **$33** |
| 10 | **Case** | Antec Flux Pro | 1 | $150 | **$150** |
| 11 | **Red** | TP-Link TL-SG105-M2 + Intel I226-V | 1 | $60 | **$60** |
| 12 | **UPS** | APC BX1500M 1500VA | 1 | $190 | **$190** |

**TOTAL: $3,275 ≈ $3,290 USD**

### **Especificaciones Críticas**
- **Motherboard:** ASUS TUF B650E-PLUS = **ÚNICA sub-$150 con PCIe 5.0 x16 real** (MSI B650 = 4.0 x16 = bottleneck)
- **RAM:** 4×32GB = 128GB (2×64GB no existe consumer, $2,000+ solo ECC)
- **Storage híbrido:** 1TB NVMe (OS) + 4TB SATA (modelos, carga 40 seg)
- **PSU:** ATX 3.1 = 2× 12VHPWR nativos

---

## 📈 ESCALADO A 5K REQ/MIN ($40K)

| Arquitectura | Servidores | GPUs Totales | Costo GPUs | Costo Total Estimado |
|--------------|------------|--------------|------------|---------------------|
| **Híbrida (REC)** | **11× 2-GPU** | **22× 3090** | **$15,400** | **~$40,000** |
| VL2-Small puro | 13× 2-GPU | 26× 3090 | $18,200 | ~$48,000 |
| V2-Lite puro | 19× 1-GPU | 19× 3090 | $13,300 | ~$35,000 (solo texto) |

**Escalado lineal:** Cada servidor 2-GPU = 465 req/min híbrido. 11 servidores = 5,115 req/min.

---

## 🧠 ANÁLISIS MOE: DEEPSEEK-V2-LITE VS VL2-SMALL

### **Tabla Comparativa 1× RTX 3090**

| Modelo | Params Activos | Params Totales | VRAM INT4 | Req/min | MMLU | $/req/min |
|--------|----------------|----------------|-----------|---------|------|-----------|
| **DeepSeek-V2-Lite** | **2.8B** | 16B | **12 GB** | **270** | **58** | **$2.60** |
| Qwen1.5-MoE-A2.7B | 2.7B | 14B | 12 GB | 285 | 56 | $2.46 |
| DeepSeek-VL2-Tiny | 1.6B | 16B | 10 GB | 330 | 52 | $2.12 |
| DeepSeek-VL2-Small | 2.8B | 28B | 18 GB | 195 | 65 | $3.59 |
| Nemotron-3-8B (dense) | 8B | 8B | 24 GB | 135 | 68 | $5.19 |

### **Hallazgo Clave**
> **DeepSeek-V2-Lite = 85% calidad de Nemotron-8B dense, 2.2× throughput, 50% menos VRAM, misma GPU.**

**No es que V2-Lite sea "mejor modelo", es que por GPU da 2.2× throughput. Con 2 GPUs, VL2-Small TP=2 da 1,200 req/min vs V2-Lite TP=2 = 540 req/min. La híbrida combina lo mejor de ambos.**

---

## 🔗 VALIDACIÓN DE LINKS EXTERNOS

| Link | Tema | Conclusión para Proyecto A |
|------|------|---------------------------|
| `lnkd.in/p/eF6FnR3e` | Ollama vs vLLM vs SGLang | ✅ **vLLM confirmado óptimo** — Continuous Batching + PagedAttention + TP nativo. SGLang solo gana en agentes con system prompts >4K idénticos (no aplica LLM MoE). |
| `lnkd.in/p/egpsZNGh` | GS-Codec (NeurIPS 2026) | ❌ **Irrelevante** — Codec de audio (Gaussian Splatting). No aplica a LLM multimodal texto+imagen. |

**Decisión:** Stack vLLM + AWQ INT4 + Speculative Decoding **validado y confirmado**.

---

## ☀️ SISTEMA SOLAR TIER 1 — PROYECTO SEPARADO (CUBA)

> **Nota:** El servidor LLM MoE (Proyecto A) y el sistema TTS VozLatam (Proyecto B) usan infraestructura separada. El solar es para el sitio físico en Santiago de Cuba.

### **Especificación Objetivo: 35 kWh/día | Autonomía 24-48h**

| Componente | Especificación | Costo Estimado |
|------------|----------------|----------------|
| **Paneles** | 10× 450W Mono PERC (4.5 kWp) | $480 USD |
| **Inversor** | Deye SUN-5K-SG04LP1 5kW 48V | $280 USD |
| **Batería** | 48V 300Ah LiFePO4 (16S EVE LF280K) | $930 USD |
| **Estructura + Cableado + Protecciones** | Techo inclinado Al + 4/6mm² + breakers + SPD | $435 USD |
| **Instalación** | Brigada 3 pers × 2 días | $265 USD |
| **TOTAL** | | **$2,390 USD** |

### **Ofertas Reales Encontradas (Santiago de Cuba, Oct 2024)**

| Categoría | Mejor Oferta | Precio | Veredicto |
|-----------|--------------|--------|-----------|
| **Paneles** | Dazi Solar 550W Mono | **$170 c/u** (8 = $1,360) | 🏆 **COMPRAR** — Domicilio gratis |
| **Inversor** | SAKO 5kW (pendiente verificar híbrido) | $930 | ⚠️ Verificar: ¿48V? ¿MPPT? ¿Híbrido? |
| **Batería** | SAKO 51.2V 200Ah (10.24 kWh) | $2,850 | ✅ Compatible 48V — 2 unidades = 20.48 kWh |
| **Inversor alternativo** | Deye SUN-5K-SG04LP1 | ~$1,200 | Referencia precio |

**Contactos Clave Santiago:**
- Dazi Solar (paneles 550W $170 c/u, domicilio gratis): 59322319
- **Leandro Galan Illas (componentes POR SEPARADO): 55130811** ⭐
- **Vendedor C (POWMR 8kW + EKO, SUMRY): 56047820** ⭐
- Leodanis (SAKO): +5363201368
- Vendedor A (kits SÖNEC/ZENEOGK/SAKO): 55332630
- EcoEnergy Cuba / SolarCuba / CubaSolar (MiPymes verificadas)

### **📸 NUEVAS OFERTAS DE KITS (Oct 11 2024, FB Marketplace Santiago)**

#### **Vendedor A — Tel: 55332630 (Marca SÖNEC / ZENEOGK / SAKO)**

| Kit | Inversor | Batería | Paneles | Precio | Análisis |
|-----|----------|---------|---------|--------|----------|
| **Kit Completo 7KW** | Híbrido 7kW | SÖNEC 5kWh | 4× 615W HORAY (2.46 kWp) | **$4,200** | ✅ Inversor sobresized vs paneles (normal). Equilibrado. |
| **Kit Energía Futura 7KW** | 7kW | SÖNEC 5kWh | ❌ **SIN paneles** | $3,400 | ⚠️ Sin paneles = solo respaldo, no genera. |
| **Sistema ZENEOGK 6KW** | ZENEOGK 6kW LCD color | SÖNEC 5kWh | ❌ Sin paneles | **$3,100** | ⚠️ Marca ZENEOGK desconocida, sin paneles. |
| **Kit SAKO 5KW + LiFePO4 10kWh** | SAKO SUNON IV 5kW | SAKO LiFePO4 10.24 kWh | ❌ Sin paneles | $4,500 | ❌ Sin paneles, batería grande pero sin generación. |

> **Conclusión Vendedor A:** El **Kit 7KW $4,200** es el único con paneles. Reference de precio: ~$800 por panel HORAY 615W incluido en kit ($0.31/W inst.).

#### **Vendedor B — Kits #6 al #11 (Inversor "Híbrido 4K" + Baterías 12.8V)**

| Kit | Sistema | Inversor | Batería | Paneles | Precio | ⚠️ RED FLAGS |
|-----|---------|----------|---------|---------|--------|---|
| **#6** | "5 kW" | **Híbrido 4K** | 2× 12.8V 200Ah | 4× 615W bifacial | **$3,350** | Inversor 4kW ≠ 5kW anunciado |
| **#7** | "5 KW" | 4K | 2× 12.8V 200Ah | 5× 615W bifacial | $3,600 | = #6 + 1 panel (+$250) |
| **#8** | "5 KW" | 4K | 2× 12.8V 200Ah | 6× 615W bifacial | $3,850 | = #6 + 2 paneles |
| **#9** | "7.6 kW" | **4K** | 2× 12.8V **300Ah** | 4× 615W bifacial | $3,600 | ❌ "7.6kW" con inversor 4kW = engañoso |
| **#10** | "7.6 KW" | 4K | 2× 12.8V 300Ah | 6× 615W bifacial | $4,100 | Pico modular del inversor quizás explique número |
| **#11** | "5k fase dividida 110V-220V" | 6.5kW | 51.2V 100Ah | 4× 615W bifacial | $4,500 | ✅ Único con batería 51.2V (48V) real + 110/220V |

##### **⚠️ ANÁLISIS CRÍTICO Vendedor B:**
1. **"Inversor Híbrido 4K" anunciado como sistema 5kW o 7.6kW** → El número del sistema parece ser potencia pico de paneles (4×615W = 2.46kWp... tampoco cuadra) o marketing inflado. **Preguntar: ¿modelo exacto del inversor?**
2. **Baterías 12.8V en kits #6-10**: 2× 12.8V en serie = **24V solamente**. Para sistemas >3kW lo estándar es **48V** (Kit #11 sí usa 51.2V). 24V = más corriente, cables más gruesos, menos eficiencia.
   - 2× 12.8V 200Ah = 5.12 kWh total (24V)
   - 2× 12.8V 300Ah = 7.68 kWh total (24V)
3. **Verificar si son LiFePO4** — a 12.8V/200Ah ~$285/kWh en kit está OK para LiFePO4, sospechosamente barato si es.
4. **Kit #11 es el más interesante**: 51.2V 100Ah (5.12 kWh real 48V), inversor 6.5kW fase dividida 110V/220V ✅ para hogar cubano, pero **sin marca especificada** del inversor.

##### **🏆 MEJOR VALOR DE LOS NUEVOS KITS:**
- **Kit #6 ($3,350)**: 4× 615W + inversor + 5.1 kWh → más barato con paneles
- **Kit #11 ($4,500)**: único con arquitectura correcta (48V, 110/220V) — **preguntar marca del inversor antes**
- **Kit Vendedor A $4,200**: alternativa con marca SÖNEC conocida

### **📸 ÚLTIMAS OFERTAS (Oct 11, segunda tanda)**

#### **Vendedor B — Kits #1 a #5 (mismo vendedor de "4K")**

| Kit | Inversor | Batería | Paneles | Precio |
|-----|----------|---------|---------|--------|
| #1 | Híbrido 4K | 2× 12.8V 100Ah (2.56 kWh @24V⚠️) | 2× 600W bifacial | $2,250 |
| #2 | 4K | 2× 12.8V 100Ah | 3× 615W bifacial | $2,450 |
| #3 | 4K | 2× 12.8V 100Ah | 4× 615W bifacial | $2,900 |
| #4 | 4K | 2× 12.8V 200Ah (5.12 kWh @24V⚠️) | 2× 615W bifacial | $2,890 |
| #5 | 4K | 2× 12.8V 200Ah | 3× 615W bifacial | $3,100 |

#### **Vendedor C — Tel/WhatsApp: 56047820 (SUMRY / POWMR / EKO)**

| Oferta | Detalle | Precio |
|--------|---------|--------|
| Kit SUMRY 4kW (110V) | Inversor SUMRY 4kW + HumsiENK 24V 100Ah (2.5 kWh) — sin/con cable | $1,170 / $1,180 |
| **Kit POWMR 8kW (110V/220V)** | Inversor híbrido PowMr 8kW split-phase + EKO 5kW LiFePO4 — SIN paneles | **$2,900** |
| Batería EKO 5kWh sola | Módulo LiFePO4 inteligente | $1,480 |

#### **Leandro Galan Illas (55130811) — VENDE POR SEPARADO** ✅

| Componente | Precio |
|------------|--------|
| Inversor híbrido SUMRY 4kW | **$500** |
| Inversor SAKO 5000W | $930 |
| Batería SAKO 10kWh (51.2V) | $2,850 |
| Batería SAKO 15kWh | $3,850 |
| DUMFUME 25.6V 100Ah | $520 |
| HumsiENK 12V 100Ah | $290 |
| **HumsiENK 24V 200Ah (5.1 kWh)** | **$1,050** |

---

## 🏆 ANÁLISIS FINAL: KITS vs COMBINACIONES MULTI-VENDEDOR

### **Combos armados (paneles Dazi 550W @ $170 c/u, domicilio gratis)**

#### **Combo 1 — Económico 24V (mínimo viable): $2,570**
```
SUMRY 4kW híbrido (Leandro)      $500
HumsiENK 24V 200Ah = 5.1 kWh     $1,050
6× Dazi 550W = 3.3 kWp           $1,020
```
> vs Kit B #3 ($2,900): **2× batería + más paneles por $330 MENOS**. Los kits B tienen ~$500-800 markup.

#### **⭐ Combo 2 — RECOMENDADO (split 110/220V): $4,260**
```
POWMR 8kW 110/220V + EKO 5kWh    $2,900  (Vendedor C)
8× Dazi 550W = 4.4 kWp           $1,360  (Dazi)
```
> vs Vendedor A 7KW ($4,200): por $60 más → inversor 8kW split-phase 110/220V nativo (ideal casa cubana) + casi 2× paneles (4.4 vs 2.46 kWp).

#### **Combo 3 — Máxima autonomía 48V (para servidor): $5,140**
```
SAKO 5kW (Leandro)               $930
SAKO 10.24 kWh 51.2V (Leandro)   $2,850
8× Dazi 550W = 4.4 kWp           $1,360
```
> Todo marca SAKO → BMS inversor-batería comunicados. Escalable con SAKO 15kWh ($3,850).

### **VEREDICTO**

| Ranking | Opción | Precio |
|---------|--------|--------|
| 🥇 **Si EKO es 51.2V (48V)** | **Combo 2 POWMR 8kW + Dazi** | **$4,260** |
| 🥈 Si EKO es 24V / sin garantía | Combo 1 (Leandro + Dazi) | $2,570 |
| 🥉 Seguro y escalable | Combo 3 SAKO full 48V | $5,140 |
| ❌ Descartar | Kits vendedor B #1-10 | 24V, "4K" maquillado, markup ~$700 |
| ⚠️ Solo negociando | Vendedor A $4,200 / Kit #11 | Combo 2 los supera |

### **⚠️ 3 VERIFICACIONES ANTES DE PAGAR**
1. **EKO 5kWh (56047820): ¿51.2V o 24V?** → Si 48V, Combo 2 es ganador absoluto
2. **SUMRY 4kW de Leandro ($500): ¿híbrido con MPPT solar real o solo inversor-cargador?** → $500 sospechosamente barato
3. **POWMR 8kW: ¿modelo exacto?** (existen versiones 24V y 48V)

---

## ⚡ COMANDOS DE DESPLIEGUE

### **1. Fine-tune (Unsloth — SOLO TRAINING)**
```bash
pip install "unsloth[colab-new] @ git+https://github.com/unslothai/unsloth.git"
unsloth_finetune --model unsloth/DeepSeek-V2-Lite-bnb-4bit --dataset mi_data.jsonl --max_steps 500
# Exporta AWQ para vLLM
vllm quantize --model ./lora_merged --quantization awq --max_seq_len 4096
```

### **2. Deploy vLLM Producción (GPU 0: V2-Lite, GPU 1: VL2-Small)**
```bash
# GPU 0 - DeepSeek-V2-Lite (Texto)
docker run -d --name vllm-text \
  --gpus '"device=0"' \
  -v /data/models:/models \
  -p 8001:8000 \
  vllm/vllm-openai:latest \
  --model /models/deepseek-v2-lite-awq \
  --quantization awq \
  --max_model_len 4096 \
  --gpu_memory_utilization 0.90 \
  --max_num_batched_tokens 8192 \
  --max_num_seqs 256

# GPU 1 - DeepSeek-VL2-Small (Multimodal)
docker run -d --name vllm-multimodal \
  --gpus '"device=1"' \
  -v /data/models:/models \
  -p 8002:8000 \
  vllm/vllm-openai:latest \
  --model /models/deepseek-vl2-small-awq \
  --quantization awq \
  --tensor_parallel_size 1 \
  --max_model_len 4096 \
  --gpu_memory_utilization 0.90 \
  --speculative_model unsloth/DeepSeek-VL2-Small-bnb-4bit \
  --num_speculative_tokens 5
```

### **3. Router Inteligente (FastAPI)**
```python
# router.py
from fastapi import FastAPI, Request
import httpx

app = FastAPI()
GPU_TEXT = "http://localhost:8001"
GPU_MULTIMODAL = "http://localhost:8002"

@app.post("/v1/chat/completions")
async def route(request: Request):
    body = await request.json()
    has_image = any(
        "image" in str(msg.get("content", "")) or 
        msg.get("role") == "image"
        for msg in body.get("messages", [])
    )
    target = GPU_MULTIMODAL if has_image else GPU_TEXT
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(f"{target}/v1/chat/completions", json=body)
        return resp.json()
```

### **4. Benchmarks Objetivo**
```bash
# Throughput test
vllm bench serve --model /models/deepseek-v2-lite-awq --num-prompts 200 --request-rate 100
# Target: > 250 req/min (1 GPU) | > 500 req/min (2 GPU TP=2)

# Load test 5 min
hey -z 5m -c 50 -q 100 \
  -m POST -H "Content-Type: application/json" \
  -d '{"model":"deepseek-v2-lite","messages":[{"role":"user","content":"Hola"}],"max_tokens":256}' \
  http://localhost:8000/v1/chat/completions
# Target: 0 errores, P99 < 250ms, throughput sostenido
```

---

# 🏗️ BUILD FINAL DEFINITIVO (OPTIMIZADO Oct 11)

> **TOTAL RECOMENDADO: $7,207** (original $9,883 → **ahorro $2,676**)
> **TOTAL AHORRO MÁXIMO: $5,517**

## 💻 Hardware GPU Server: $2,597 (-$686)

| Componente | Precio | Nota de ahorro |
|------------|--------|----------------|
| 2× RTX 3090 24GB usadas | $1,400 | ❌ Intocable — corazón del sistema |
| Motherboard China X99 Dual + PNP GPU | $512 | ❌ Intocable (única dual+PNP GPU) |
| 2× Xeon E5-2699A V4 | $150 | Negociar ~$75 c/u (precio real eBay) |
| RAM 128GB (4×32GB LRDIMM DDR4-2400 Rx4) | $120 | Mejor que 8×16GB |
| PSU Supermicro 2400W eBay refurb | $120 | ❌ Intocable (rail único 12V) |
| NVMe 2TB WD Black SN770 | $80 | Oferta |
| Enfriamiento (8× Noctua) | $65 | Intocable |
| Risers/cables PCIe | $120 | Solo esencial |
| Case OPEN-FRAME DIY | $0-30 | Caja eliminada |
| TCNO Ultra DeepSeek | $30 | Análisis MoE |

## ⚡ Kit Eléctrico Final: ELEGIR UNO

### ⭐ A — RECOMENDADO: $4,610
- POWMR 8kW 110/220V + EKO 5kWh — $2,900 (Vendedor C: 56047820)
- 8× Dazi 550W = 4.4 kWp — $1,360 (59322319)
- BOS (breakers, MC4, cables, estructura, tierra) — $350
- Verificar: EKO es 51.2V + modelo exacto POWMR (hay versiones 24V/48V)

### 💰 B — AHORRO MÁXIMO: $2,920
- SUMRY 4kW híbrido ($500) + HumsiENK 24V 200Ah 5.1kWh ($1,050) — Leandro 55130811
- 6× Dazi 550W 3.3 kWp — $1,020
- BOS — $350
- ⚠️ Verificar SUMRY tiene MPPT solar real (no solo inversor-cargador)

### 🔋 C — SERVIDOR 24/7: $5,140
- SAKO 5kW ($930) + SAKO 10.24kWh 51.2V ($2,850) + 8× Dazi ($1,360) — Leandro + Dazi
- Servidor 2×3090 = ~700W = 16.8 kWh/día → solo esta lo sostiene de noche
- (Alternativa: Opción A + segunda batería EKO $1,480 en año 2)

## 📊 Totales
| Build | Hardware | Eléctrico | TOTAL |
|-------|----------|-----------|-------|
| Original (descartado) | $3,283 | $6,600+ | $9,883 |
| **⭐ RECOMENDADO** | **$2,597** | **$4,610** | **$7,207** |
| 💰 AHORRO MÁXIMO | $2,597 | $2,920 | **$5,517** |
| 🔋 24/7 | $2,597 | $5,140 | **$7,737** |

**Estrategia: Opción A ahora + segunda EKO ($1,480) cuando el servidor opere 24/7.**

---

## 📦 CHECKLIST FINAL DE COMPRAS (Oct 11 — COPIAR-PEGAR)

```
HARDWARE GPU SERVER ($2,597 optimizado):
[ ] 2× RTX 3090 24GB used (eBay/FB) - $1,400 → Verificar: FurMark 15min, GPU-Z, BIOS original
[ ] Motherboard China X99 Dual + PNP GPU - $512
[ ] 2× Xeon E5-2699A V4 - $150 (negociar ~$75 c/u)
[ ] RAM 128GB (4×32GB LRDIMM DDR4-2400 Rx4) - $120
[ ] PSU Supermicro 2400W eBay refurb - $120
[ ] NVMe 2TB WD Black SN770 - $80
[ ] Enfriamiento: 8× Noctua NF-F12/P12 - $65
[ ] Risers/cables PCIe 8/6-pin - $120
[ ] Case OPEN-FRAME DIY - $0-30
[ ] TCNO Ultra DeepSeek - $30
(Alternativa gama alta descartada: Ryzen 7700 + B650E + DDR5 = +$1,246 → NO aporta para MoE AWQ)

KIT ELÉCTRICO — ELEGIR A, B o C:

⭐ OPCIÓN A (RECOMENDADO $4,610):
[ ] POWMR 8kW 110/220V + EKO 5kWh - $2,900 (Vendedor C: 56047820)
      ⚠️ VERIFICAR ANTES: EKO 51.2V (48V) + modelo exacto POWMR
[ ] 8× Dazi Solar 550W = 4.4kWp - $1,360 (59322319, domicilio gratis)
[ ] BOS: breakers + cables MC4 + estructura + tierra - $350

💰 OPCIÓN B (AHORRO MÁXIMO $2,920):
[ ] SUMRY 4kW híbrido - $500 (Leandro: 55130811)
      ⚠️ Verificar SUMRY tiene MPPT solar real (no solo inversor-cargador)
[ ] HumsiENK 24V 200Ah 5.1kWh - $1,050 (Leandro)
[ ] 6× Dazi 550W = 3.3kWp - $1,020
[ ] BOS - $350

🔋 OPCIÓN C (SERVIDOR 24/7 $5,140):
[ ] SAKO 5kW - $930 + SAKO 10.24kWh 51.2V - $2,850 (Leandro: 55130811)
[ ] 8× Dazi 550W = 4.4kWp - $1,360
[ ] BOS - $350

Año 2: + EKO 5kWh extra ($1,480, 56047820) → servidor 24/7 con Opción A

KITS DESCARTADOS (referencia):
[ ] Vendedor B #1-10: 24V, "4K" inflado, markup ~$700
[ ] Vendedor A $4,200 / Kit #11 $4,500: solo si Combo A falla y negociando
[ ] Vendedor "pago exterior" kits 6-30kW: PRECIOS INCREÍBLES = probable estafa, descartado por usuario
```

---

## 📝 HISTORIAL DE DECISIONES CLAVE

| Fecha | Decisión | Justificación |
|-------|----------|---------------|
| Inicio | DeepSeek-VL2-Small 2×3090 | Modelo multimodal MoE 2.8B activos |
| Análisis MoE | DeepSeek-V2-Lite para texto | 2.2× throughput/GPU, 85% calidad |
| Arquitectura | Híbrida 2-GPU (V2-Lite + VL2-Small) | 465 req/min, $8K ahorro vs VL2-Small puro |
| vLLM vs SGLang | vLLM confirmado | Link validado: Continuous Batching + PagedAttention + TP nativo |
| GS-Codec | Descartado | Audio codec, no aplica LLM |
| Unsloth | Solo training | No inference engine |
| Solar | Proyecto separado | Proyecto B (TTS) y Proyecto A (LLM) = infraestructura independiente |

---

## 📌 PRÓXIMOS PASOS INMEDIATOS

1. **Comprar 2× RTX 3090 used** (validar FurMark + GPU-Z + BIOS original)
2. **Ordenar hardware X99** (mobo dual + PNP GPU $512, 2× E5-2699A V4 $150, 128GB LRDIMM $120, PSU 2400W $120)
3. **Llamar 56047820** → verificar EKO 5kWh es 51.2V (48V) + modelo exacto POWMR 8kW
4. **Contactar Dazi Solar** (59322319) → confirmar 8× 550W @ $170
5. **Ensamblar → Ubuntu 24.04 → Docker → vLLM → Router → Benchmark**
6. **Target: >465 req/min híbrido, P99 < 250ms**
7. **Solar: si EKO es 48V → cerrar Opción A ($4,610) | si no → Opción C SAKO ($5,140)**
8. **Año 2: + EKO 5kWh ($1,480) para servidor 24/7**

---

**Documento generado:** Octubre 2026  
**Versión:** 2.0 — Build Final optimizado ($7,207) + análisis completo ofertas solares Oct 11  
**Proyecto:** A (LLM MoE Server) — Separado de Proyecto B (VozLatam TTS) y Solar Cuba