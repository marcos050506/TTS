import os, sys, csv, argparse

DEFAULT_OUT = "DTset_organizado"

def leer_split(path):
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            archivo, texto, sid, edad, sexo = line.split("|", 4)
            rows.append((archivo, texto, sid, edad, sexo))
    return rows

def escribir_f5(path, rows, out_dir, root):
    faltantes = []
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="|", lineterminator="\n")
        w.writerow(["audio_file", "text"])
        for archivo, texto, sid, edad, sexo in rows:
            wav = os.path.join(root, out_dir, archivo)
            if not os.path.isfile(wav):
                faltantes.append(archivo)
                continue
            w.writerow([os.path.abspath(wav), texto])
    return faltantes

def main():
    ap = argparse.ArgumentParser(description="Convierte DTset_organizado al formato F5-TTS (audio_file|text)")
    ap.add_argument("--out", default=DEFAULT_OUT, help="carpeta con DTset_organizado (default: %(default)s)")
    ap.add_argument("--root", default=os.getcwd(),
                    help="ruta base donde vivira DTset_organizado en la maquina destino "
                         "(default: cwd). En Colab, la ruta del dataset montado.")
    args = ap.parse_args()
    out_dir = args.out

    specs = []
    for split in ("train", "eval"):
        split_path = os.path.join(out_dir, split + ".txt")
        if not os.path.isfile(split_path):
            sys.stderr.write(f"AVISO: no existe {split_path}; se omite {split}.csv\n")
            continue
        rows = leer_split(split_path)
        faltantes = escribir_f5(os.path.join(out_dir, split + ".csv"), rows, out_dir, args.root)
        specs.append((split, len(rows), len(faltantes)))
        if faltantes:
            sys.stderr.write(f"AVISO: {len(faltantes)} wav inexistentes en {split}:\n")
            for a in faltantes[:10]:
                sys.stderr.write(f"  {a}\n")

    for split, total, falt in specs:
        print(f"{split}.csv: {total - falt} filas" + (f" ({falt} wav faltantes)" if falt else ""))

    total = 0
    for split in ("train", "eval"):
        p = os.path.join(out_dir, split + ".csv")
        if not os.path.isfile(p):
            continue
        with open(p, "r", encoding="utf-8") as f:
            total += sum(1 for _ in f) - 1
    print(f"clips totales: {total}")

if __name__ == "__main__":
    main()