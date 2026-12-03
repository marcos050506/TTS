import os, re, shutil, sys, subprocess, csv, unicodedata, wave, argparse, time, json
from collections import Counter, defaultdict
from pathlib import Path

import win32com.client

MAX_ATTEMPTS = 3
SHORT_NAME_UNIFY = {"cocina": "Coc"}
SEXO_CACHE_FILENAME = "sexo_participantes.csv"

def normalizar_nombre(nombre):
    nombre = unicodedata.normalize("NFD", nombre)
    nombre = "".join(c for c in nombre if unicodedata.category(c) != "Mn")
    return nombre.split()[0].lower()

def normalizar_nombre_completo(nombre):
    """Normaliza nombre completo para comparacion de infiltrados (sin acentos, lower, sin espacios)."""
    nombre = unicodedata.normalize("NFD", nombre)
    nombre = "".join(c for c in nombre if unicodedata.category(c) != "Mn")
    return nombre.lower().replace(" ", "")

def cargar_infiltrados(out_dir):
    """Carga lista de infiltrados desde JSON generado por parse_infiltrados_pdf.py"""
    path = os.path.join(out_dir, "infiltrados.json")
    if not os.path.isfile(path):
        return set(), {}
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    infiltrados_set = set()
    infiltrados_info = {}
    for inf in data.get("infiltrados", []):
        nombre_norm = inf.get("nombre_norm", "")
        if nombre_norm:
            infiltrados_set.add(nombre_norm)
            infiltrados_info[nombre_norm] = inf
    return infiltrados_set, infiltrados_info

def cargar_sexo_cache(transc_dir):
    cache = {}
    path = os.path.join(transc_dir, SEXO_CACHE_FILENAME)
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                cache[row["nombre"]] = row["sexo"]
    return cache

def abrir_word():
    word = win32com.client.Dispatch("Word.Application")
    try: word.Visible = False
    except: pass
    try: word.DisplayAlerts = False
    except: pass
    return word

def matar_word():
    try:
        subprocess.run(["taskkill", "/f", "/im", "WINWORD.EXE"], capture_output=True, timeout=5)
    except: pass

def cerrar_word(word):
    try: word.Quit(False)
    except: pass

def doc_to_txt(word, doc_path):
    doc = word.Documents.Open(doc_path, ConfirmConversions=False, ReadOnly=True,
                              AddToRecentFiles=False)
    try:
        return doc.Content.Text
    finally:
        doc.Close(False)

def get_doc_text(doc_path, cache_dir, word):
    cache_file = os.path.join(cache_dir, os.path.basename(doc_path) + ".txt")
    fresh = os.path.isfile(cache_file) and \
        os.path.getmtime(cache_file) >= os.path.getmtime(doc_path)
    if fresh:
        with open(cache_file, "r", encoding="utf-8") as f:
            return f.read()
    text = doc_to_txt(word, doc_path)
    os.makedirs(cache_dir, exist_ok=True)
    with open(cache_file, "w", encoding="utf-8") as f:
        f.write(text)
    return text

def parse_transcription(text, infiltrados_set=None, infiltrados_info=None):
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    short_name = None
    speakers = {}

    if infiltrados_set is None:
        infiltrados_set = set()
    if infiltrados_info is None:
        infiltrados_info = {}

    for line in lines:
        m = re.match(r"@ T\u00edtulo corto:\s*(\S+)", line)
        if m:
            short_name = m.group(1)
        m = re.match(r"@ Participante:\s*([A-Z\u00c1\u00c9\u00cd\u00d3\u00da\u00d1])\s*=\s*(.+?)\s*=\s*(\S+)\s*(?:=\s*([HMD]))?", line)
        if m:
            code = m.group(1)
            nombre = m.group(2).strip()
            valor_edad_str = m.group(3).strip()
            sexo = m.group(4) or "D"

            # Detectar infiltrado: nombre en lista O edad no es entero valido
            nombre_norm = normalizar_nombre_completo(nombre)
            es_infiltrado = nombre_norm in infiltrados_set
            valor_edad_original = m.group(3).strip()

            edad_int = None
            try:
                edad_int = int(valor_edad_original)
            except ValueError:
                es_infiltrado = True

            if es_infiltrado:
                edad = None
            else:
                edad = edad_int

            speakers[code] = {
                "edad": edad,
                "nombre": m.group(2).strip(),
                "sexo": m.group(4) or "D",
                "es_infiltrado": es_infiltrado,
                "valor_edad_original": valor_edad_original
            }

    utt_pattern = re.compile(r"\(\((\d+)\s+(.*?)\s*\)\)\1")
    utterances = []

    for line in lines:
        speaker = None
        m_sp = re.match(r"\s*([A-Z\u00c1\u00c9\u00cd\u00d3\u00da\u00d1])\s*(?:\([^)]*\))?\s*:", line)
        if m_sp:
            speaker = m_sp.group(1)

        for m in utt_pattern.finditer(line):
            utt_num = int(m.group(1))
            utt_text = m.group(2).strip()
            utt_text = re.sub(r"\[\d+\s*[^\]]*\]\d+", "", utt_text).strip()
            utt_text = re.sub(r"<\d+\s*[^>]*>", "", utt_text).strip()
            utt_text = re.sub(r"\s+", " ", utt_text).strip()
            if utt_text:
                utterances.append({
                    "num": utt_num,
                    "speaker": speaker,
                    "text": utt_text,
                })

    return short_name, speakers, utterances

def duracion_wav(path):
    try:
        with wave.open(path, "rb") as w:
            return round(w.getnframes() / w.getframerate(), 4)
    except Exception:
        return None

def split_speakers(spk, frac, min_eval_speakers=5):
    """Split por persona: voces COMPLETAS a eval, nunca compartidas con train.

    - known_age: split por cercania a media, alternando sexos
    - unknown_age (infiltrados): split proporcional, alternando sexos
    Combina ambos manteniendo min_eval_speakers total.
    """
    # Separar known/unknown age
    known = {sid: s for sid, s in spk.items() if s.get("edad") is not None}
    unknown = {sid: s for sid, s in spk.items() if s.get("edad") is None}

    def split_group(group_spk, group_name):
        if not group_spk:
            return [], []
        total_clips = sum(s["n_clips"] for s in group_spk.values())
        n = len(group_spk)
        media = total_clips / max(n, 1)

        por_sexo = defaultdict(list)
        for sid in sorted(group_spk, key=lambda sid: (abs(group_spk[sid]["n_clips"] - media), sid)):
            por_sexo[group_spk[sid]["sexo"]].append(sid)

        order = []
        iterador = 0
        while any(por_sexo.values()):
            sexos = [sx for sx in ("M", "H", "D") if por_sexo[sx]]
            sx = sexos[iterador % len(sexos)]
            order.append(por_sexo[sx].pop(0))
            iterador += 1

        k = max(1, int(round(frac * n)))
        k = min(k, max(1, n - 1))
        eval_ids = order[:k]
        train_ids = sorted(sid for sid in group_spk if sid not in eval_ids)
        return train_ids, sorted(eval_ids)

    train_known, eval_known = split_group(known, "known")
    train_unknown, eval_unknown = split_group(unknown, "unknown")

    train_ids = sorted(train_known + train_unknown)
    eval_ids = sorted(eval_known + eval_unknown)

    # Garantizar min_eval_speakers total
    if len(eval_ids) < min_eval_speakers:
        # Mover de train a eval si hace falta
        needed = min_eval_speakers - len(eval_ids)
        candidates = [sid for sid in train_ids if sid not in eval_ids]
        for sid in candidates[:needed]:
            train_ids.remove(sid)
            eval_ids.append(sid)
        eval_ids.sort()
        train_ids.sort()

    return train_ids, sorted(eval_ids)

def scan_audios(audios_dir):
    audio_map = {}
    for fname in os.listdir(audios_dir):
        if not fname.endswith(".wav"):
            continue
        m = re.match(r"(\d+[a-z]?)\.(\w+)\.wav", fname)
        if not m:
            continue
        turn_str = m.group(1)
        short_raw = m.group(2)
        short_name = SHORT_NAME_UNIFY.get(short_raw.lower(), short_raw)
        turn_num = int(re.match(r"(\d+)", turn_str).group(1))
        audio_map[(short_name, turn_num)] = os.path.join(audios_dir, fname)
    return audio_map

def validar_audios_dir(path):
    if not os.path.isdir(path):
        return False, "La ruta no existe o no es una carpeta."
    wavs = [f for f in os.listdir(path) if f.endswith(".wav")]
    if not wavs:
        return False, "La carpeta no contiene archivos .wav."
    validos = sum(1 for f in wavs if re.match(r"\d+[a-z]?\.\w+\.wav", f))
    if validos == 0:
        return False, "Ningun archivo .wav sigue el formato esperado (ej: 1.Cam.wav)."
    return True, f"Ok: {len(wavs)} archivos .wav encontrados ({validos} con formato valido)."

def validar_transc_dir(path):
    if not os.path.isdir(path):
        return False, "La ruta no existe o no es una carpeta."
    docs = [f for f in os.listdir(path) if f.endswith(".doc")]
    if not docs:
        return False, "La carpeta no contiene archivos .doc."
    return True, f"Ok: {len(docs)} archivos .doc encontrados."

def pedir_ruta(mensaje, validador):
    for intento in range(MAX_ATTEMPTS):
        ruta = input(mensaje).strip()
        if not ruta:
            ruta = "."
        valida, msg = validador(ruta)
        if valida:
            print(f"  {msg}")
            return ruta
        restantes = MAX_ATTEMPTS - intento - 1
        print(f"  ERROR: {msg}")
        if restantes > 0:
            print(f"  Intentos restantes: {restantes}")
        else:
            print("  Demasiados intentos fallidos. Saliendo.")
            sys.exit(1)

def organize(eval_frac=0.1, min_eval_speakers=5):
    print("=== ORGANIZADOR DE DATASET TTS ===\n")

    audios_dir = pedir_ruta(
        "Ingrese ruta de la carpeta de AUDIOS (.wav): ",
        validar_audios_dir
    )
    print()

    transc_dir = pedir_ruta(
        "Ingrese ruta de la carpeta de TRANSCRIPCIONES (.doc): ",
        validar_transc_dir
    )
    print()

    out_dir = os.path.join(os.getcwd(), "DTset_organizado")
    os.makedirs(out_dir, exist_ok=True)

    # Generar lista de infiltrados desde PDF (se regenera cada corrida)
    print("Extrayendo lista de infiltrados del PDF...", flush=True)
    infiltrados_path = os.path.join(out_dir, "infiltrados.json")
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "scripts"))
    from parse_infiltrados_pdf import parse_pdf
    data_inf = parse_pdf(Path("Identificac-gral-grabaciones.pdf"))
    with open(infiltrados_path, "w", encoding="utf-8") as f:
        json.dump(data_inf, f, ensure_ascii=False, indent=2)
    print(f"  {len(data_inf['infiltrados'])} infiltrados extraidos -> {infiltrados_path}", flush=True)

    print("Escaneando archivos de audio...", flush=True)
    audio_map = scan_audios(audios_dir)
    print(f"  {len(audio_map)} audios mapeados por (short_name, num)\n", flush=True)

    print("Procesando transcripciones...", flush=True)
    doc_files = sorted([f for f in os.listdir(transc_dir) if f.endswith(".doc")])

    cache_dir = os.path.join(out_dir, "_cache_text")

    # Cargar lista de infiltrados (se regenera cada corrida)
    infiltrados_path = os.path.join(out_dir, "infiltrados.json")
    infiltrados_set = set()
    infiltrados_info = {}
    if os.path.isfile(infiltrados_path):
        with open(infiltrados_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for inf in data.get("infiltrados", []):
            nombre_norm = inf.get("nombre_norm", "")
            if nombre_norm:
                infiltrados_set.add(nombre_norm)
                infiltrados_info[nombre_norm] = inf

    docs_data = []
    total_utterances = 0

    word = None
    t_inicio = time.time()
    for fname in doc_files:
        doc_path = os.path.join(transc_dir, fname)
        print(f"  {fname}...", end=" ", flush=True)

        text = None
        for intento in range(2):
            try:
                if word is None:
                    word = abrir_word()
                text = get_doc_text(doc_path, cache_dir, word)
                break
            except Exception as e:
                matar_word()
                word = None
                time.sleep(2)
                if intento == 1:
                    print(f"ERROR: {e}", flush=True)
        if text is None:
            continue

        short_name, speakers, utterances = parse_transcription(text, infiltrados_set, infiltrados_info)
        if not short_name:
            print("sin titulo corto, se omite", flush=True)
            continue

        docs_data.append((short_name, speakers, utterances))
        total_utterances += len(utterances)
        print(f"{len(utterances)} utterances, {len(speakers)} hablantes", flush=True)

    if word is not None:
        cerrar_word(word)
    print(f"  Extraccion de {len(doc_files)} .doc en {time.time() - t_inicio:.1f} s", flush=True)

    sexo_cache = cargar_sexo_cache(transc_dir)
    if sexo_cache:
        print(f"  Cache de sexo: {len(sexo_cache)} nombres (fallback para docs sin sexo)", flush=True)
    # resolver sexo del doc; si falta, usar cache por nombre
    for short_name, speakers, utterances in docs_data:
        for info in speakers.values():
            if info.get("sexo", "D") == "D":
                norm = normalizar_nombre(info["nombre"])
                if norm in sexo_cache:
                    info["sexo"] = sexo_cache[norm]

    print("\nOrganizando pares audio+texto...", flush=True)
    matched = 0
    metadata_rows = []
    ages_por_persona = defaultdict(set)

    for short_name, speakers, utterances in docs_data:
        for utt in utterances:
            utt_num = utt["num"]
            speaker = utt["speaker"]
            utt_text = utt["text"]

            audio_path = audio_map.get((short_name, utt_num))
            if not audio_path:
                continue

            info = speakers.get(speaker) if speaker else None
            if not info:
                continue

            age = info["edad"]
            sexo = info.get("sexo", "D")
            nombre = info["nombre"]
            speaker_id = normalizar_nombre(nombre)
            if age is not None:
                ages_por_persona[speaker_id].add(age)
            dur = duracion_wav(audio_path)

            age_str = str(age)
            out_folder = os.path.join(out_dir, age_str)
            os.makedirs(out_folder, exist_ok=True)

            new_audio_name = f"{short_name}_{utt_num}.wav"
            shutil.copy2(audio_path, os.path.join(out_folder, new_audio_name))

            txt_path = os.path.join(out_folder, f"{short_name}_{utt_num}.txt")
            with open(txt_path, "w", encoding="utf-8") as f:
                f.write(utt_text)

            es_infiltrado = info.get("es_infiltrado", False)
            valor_edad_original = info.get("valor_edad_original", "")
            
            # Para infiltrados: edad=None, carpeta "unknown"
            if age is None:
                age_str = "unknown"
                edad_csv = ""
            else:
                age_str = str(age)
            
            out_folder = os.path.join(out_dir, age_str)
            os.makedirs(out_folder, exist_ok=True)

            new_audio_name = f"{short_name}_{utt_num}.wav"
            shutil.copy2(audio_path, os.path.join(out_folder, new_audio_name))

            txt_path = os.path.join(out_folder, f"{short_name}_{utt_num}.txt")
            with open(txt_path, "w", encoding="utf-8") as f:
                f.write(utt_text)

            metadata_rows.append({
                "short_name": short_name,
                "utt_num": utt_num,
                "speaker_id": speaker_id,
                "speaker_code": speaker,
                "nombre": nombre,
                "edad": age,  # None para infiltrados
                "sexo": sexo,
                "es_infiltrado": es_infiltrado,
                "valor_edad_original": valor_edad_original,
                "texto": utt_text,
                "archivo": f"{age_str}/{new_audio_name}",
                "duracion": dur if dur is not None else "",
            })
            matched += 1

    # personas con el mismo nombre pero edades distintas = personas distintas:
    # se separan por doc para no fusionar voces de referencia diferentes
    for base, ages in ages_por_persona.items():
        if len(ages) > 1:
            for r in metadata_rows:
                if r["speaker_id"] == base:
                    r["speaker_id"] = f"{base}@{r['short_name']}"

    metadata_fieldnames = ["short_name", "utt_num", "speaker_id", "speaker_code",
                           "nombre", "edad", "sexo", "es_infiltrado", "valor_edad_original",
                           "texto", "archivo", "duracion"]
    csv_path = os.path.join(out_dir, "metadata.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=metadata_fieldnames)
        writer.writeheader()
        writer.writerows(metadata_rows)
    print(f"  Metadata: {csv_path} ({len(metadata_rows)} filas)", flush=True)

    # Agregado por persona (voces de referencia)
    spk = {}
    for r in metadata_rows:
        sid = r["speaker_id"]
        s = spk.setdefault(sid, {"nombre": r["nombre"], "edades": [], "sexos": [],
                                 "n_clips": 0, "duracion_total": 0.0,
                                 "es_infiltrado": False, "valor_edad_original": ""})
        s["n_clips"] += 1
        s["duracion_total"] += float(r["duracion"] or 0)
        s["edades"].append(r["edad"])
        s["sexos"].append(r["sexo"])
        if r.get("es_infiltrado"):
            s["es_infiltrado"] = True
            s["valor_edad_original"] = r.get("valor_edad_original", "")
    for s in spk.values():
        # Para infiltrados, edad = None (most_common devolveria None)
        edades_validas = [e for e in s["edades"] if e is not None]
        if edades_validas:
            s["edad"] = Counter(edades_validas).most_common(1)[0][0]
        else:
            s["edad"] = None
        s["sexo"] = Counter(s["sexos"]).most_common(1)[0][0]
        s["duracion_total"] = round(s["duracion_total"], 3)

    # edades inconsistentes por persona entre docs
    conflictos = 0
    for sid, ages in sorted(ages_por_persona.items()):
        if len(ages) > 1:
            conflictos += 1
            print(f"  AVISO: '{sid}' aparece con edades distintas {sorted(ages)}", flush=True)
    if conflictos:
        print(f"  {conflictos} persona(s) con edades inconsistentes entre docs.", flush=True)

    spk_path = os.path.join(out_dir, "speakers.csv")
    with open(spk_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["speaker_id", "nombre", "edad", "sexo",
                                               "n_clips", "duracion_total",
                                               "es_infiltrado", "valor_edad_original"])
        writer.writeheader()
        for sid in sorted(spk):
            s = spk[sid]
            writer.writerow({"speaker_id": sid, "nombre": s["nombre"], "edad": s["edad"],
                             "sexo": s["sexo"], "n_clips": s["n_clips"],
                             "duracion_total": s["duracion_total"],
                             "es_infiltrado": s["es_infiltrado"],
                             "valor_edad_original": s["valor_edad_original"]})
    print(f"  Speakers: {spk_path} ({len(spk)} voces-referencia)", flush=True)

    # combos (edad, sexo) con poca cobertura de referencia (solo edad conocida)
    por_combo = defaultdict(lambda: {"clips": 0, "personas": set()})
    for sid, s in spk.items():
        if s.get("edad") is not None:
            c = por_combo[(s["edad"], s["sexo"])]
            c["clips"] += s["n_clips"]
            c["personas"].add(sid)
    print("  Referencias debiles:", flush=True)
    for combo, v in sorted(por_combo.items()):
        if v["clips"] <= 10:
            print(f"    - {combo[0]} anos ({combo[1]}): {v['clips']} clips, "
                  f"{len(v['personas'])} voz(es)", flush=True)
        elif len(v["personas"]) == 1:
            print(f"    - {combo[0]} anos ({combo[1]}): 1 sola voz de referencia "
                  f"({v['clips']} clips)", flush=True)

    # splits por persona (hablantes completos)
    eval_frac = max(0.0, min(1.0, eval_frac))
    train_ids, eval_ids = split_speakers(spk, eval_frac, min_eval_speakers)
    eval_sids = set(eval_ids)
    train_lines, eval_lines = [], []

    for r in metadata_rows:
        sid = r["speaker_id"]
        text = r["texto"].replace("|", " ").replace("\n", " ").strip()
        edad_str = "" if r["edad"] is None else str(r["edad"])
        line = f"{r['archivo']}|{text}|{sid}|{edad_str}|{r['sexo']}"
        (eval_lines if sid in eval_sids else train_lines).append(line)

    def write_filelist(path, lines):
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

    write_filelist(os.path.join(out_dir, "train.txt"), train_lines)
    write_filelist(os.path.join(out_dir, "eval.txt"), eval_lines)
    print(f"  Splits por persona: train {len(train_ids)} voces / "
          f"eval {len(eval_ids)} voces ({len(eval_lines)} clips)", flush=True)

    try:
        subprocess.run(["taskkill", "/f", "/im", "WINWORD.EXE"], capture_output=True, timeout=5)
    except: pass

    edades_unicas = sorted(set(r["edad"] for r in metadata_rows if r["edad"] is not None))
    por_sexo = {}
    for r in metadata_rows:
        por_sexo[r["sexo"]] = por_sexo.get(r["sexo"], 0) + 1
    print(f"\n=== RESUMEN ===", flush=True)
    print(f"  Total utterances encontrados: {total_utterances}", flush=True)
    print(f"  Pares audio+texto generados:  {matched}", flush=True)
    print(f"  Edades unicas representadas:  {len(edades_unicas)}", flush=True)
    print(f"  Por sexo: {por_sexo}", flush=True)
    print(f"  Output: {out_dir}", flush=True)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Organizador de dataset TTS")
    parser.add_argument("--eval-frac", type=float, default=0.1,
                        help="Fraccion objetivo de clips para eval. Default 0.1")
    parser.add_argument("--min-eval-speakers", type=int, default=5,
                        help="Minimo de voces COMPLETAS reservadas para eval. Default 5")
    args = parser.parse_args()
    organize(eval_frac=args.eval_frac, min_eval_speakers=args.min_eval_speakers)
