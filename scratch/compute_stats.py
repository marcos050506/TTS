import csv
import os

def read_manifest(path):
    rows = []
    with open(path, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        header = next(reader)
        for row in reader:
            if len(row) >= 4:
                rows.append({'audio_path': row[0], 'speaker_id': row[1], 'text': row[2], 'duracion': row[3]})
            elif len(row) >= 3:
                rows.append({'audio_path': row[0], 'speaker_id': row[1], 'text': row[2], 'duracion': ''})
            elif len(row) >= 2:
                rows.append({'audio_path': row[0], 'speaker_id': row[1], 'text': '', 'duracion': ''})
    return header, rows

header_train, train = read_manifest('D:/Marcos/Prog/Vozlatam/manifests/train.csv')
header_dev, dev = read_manifest('D:/Marcos/Prog/Vozlatam/manifests/dev.csv')
header_eval, eval_ = read_manifest('D:/Marcos/Prog/Vozlatam/manifests/eval.csv')

print("=== HEADER CONSISTENCY ===")
print(f"train header: {header_train}")
print(f"dev header: {header_dev}")
print(f"eval header: {header_eval}")
print()

print("=== ROW COUNTS ===")
print(f"train rows: {len(train)}")
print(f"dev rows: {len(dev)}")
print(f"eval rows: {len(eval_)}")
print()

print("=== UNIQUE CLIPS ===")
train_clips = set(r['audio_path'] for r in train)
dev_clips = set(r['audio_path'] for r in dev)
eval_clips = set(r['audio_path'] for r in eval_)
print(f"train unique clips: {len(train_clips)}")
print(f"dev unique clips: {len(dev_clips)}")
print(f"eval unique clips: {len(eval_clips)}")
print()

print("=== UNIQUE SPEAKERS ===")
train_spks = set(r['speaker_id'] for r in train)
dev_spks = set(r['speaker_id'] for r in dev)
eval_spks = set(r['speaker_id'] for r in eval_)
print(f"train unique speakers: {len(train_spks)} -> {sorted(train_spks)}")
print(f"dev unique speakers: {len(dev_spks)} -> {sorted(dev_spks)}")
print(f"eval unique speakers: {len(eval_spks)} -> {sorted(eval_spks)}")
print()

print("=== SPEAKER LEAKAGE ===")
all_spks = train_spks | dev_spks | eval_spks
print(f"All speakers across splits: {sorted(all_spks)}")
print(f"In train AND dev: {train_spks & dev_spks}")
print(f"In train AND eval: {train_spks & eval_spks}")
print(f"In dev AND eval: {dev_spks & eval_spks}")
print()

print("=== DUPLICATES IN dev.csv ===")
from collections import Counter
clip_counts = Counter(r['audio_path'] for r in dev)
dups = {k: v for k, v in clip_counts.items() if v > 1}
print(f"Duplicate audio_paths in dev.csv: {dups}")
print(f"Total duplicate rows (extra beyond first): {sum(v-1 for v in dups.values())}")
print()

print("=== DURATION CHECK - dev.csv AIFF clip ===")
for r in dev:
    if '.aiff' in r['audio_path'].lower() or 'AIFF' in r['audio_path'].upper():
        print(f"AIFF-related: {r}")
print()

print("=== dev_speakers.txt match ===")
dev_spk_set = set(r['speaker_id'] for r in dev)
txt_spk_set = set()
with open('D:/Marcos/Prog/Vozlatam/manifests/dev_speakers.txt', 'r') as f:
    for line in f:
        s = line.strip()
        if s:
            txt_spk_set.add(s)
print(f"Speakers in dev.csv: {sorted(dev_spk_set)}")
print(f"Speakers in dev_speakers.txt: {sorted(txt_spk_set)}")
print(f"In dev but not in txt: {dev_spk_set - txt_spk_set}")
print(f"In txt but not in dev: {txt_spk_set - dev_spk_set}")
print()

print("=== Encoding/BOM check ===")
for path, name in [
    ('D:/Marcos/Prog/Vozlatam/manifests/train.csv', 'train'),
    ('D:/Marcos/Prog/Vozlatam/manifests/dev.csv', 'dev'),
    ('D:/Marcos/Prog/Vozlatam/manifests/eval.csv', 'eval'),
]:
    with open(path, 'rb') as f:
        first_bytes = f.read(20)
    has_bom = first_bytes[:3] == b'\xef\xbb\xbf'
    has_crlf = b'\r\n' in first_bytes
    print(f"{name}: BOM={has_bom}, CRLF in first bytes={has_crlf}, size={os.path.getsize(path)}")

print("=== duracion parsing - check numeric ===")
for name, rows in [('train', train), ('dev', dev), ('eval', eval_)]:
    non_numeric = 0
    for r in rows:
        try:
            d = float(r['duracion'])
        except (ValueError, TypeError):
            non_numeric += 1
            print(f"  Non-numeric duracion in {name}: {r['audio_path']} = '{r['duracion']}'")
    print(f"{name}: {non_numeric} rows with non-numeric duracion out of {len(rows)}")
