# Data Pipeline Audit Findings — VozLatam Kit

Below are all findings, formatted per the requested block structure. Line numbers refer to the version of the code read on 2026-12-02.

---

## DATA-01: UTF-8 BOM not handled in `read_manifest`
- **File + lines:** `build_dataset.py:58-61`
- **Snippet:**
  ```python
  with open(path, "r", encoding="utf-8") as f:
      header = f.readline()
      if header.strip() and "audio_path" not in header:
          f.seek(0)  # sin cabecera
  ```
- **What is wrong:** The file is opened with `encoding="utf-8"`, which does **not** strip a UTF-8 BOM. If a manifest has a BOM and no header, the BOM character (`\ufeff`) is included in the first field value (the audio path).
- **Why it matters:** Audio paths would contain a leading BOM character, causing `os.path.join(data_root, it["audio"])` in `normalize_audio` to produce a wrong path. The file would not be found, and the clip would be silently dropped (or raise FileNotFoundError). The doc says "UTF-8 sin BOM", but the code does not enforce or handle this robustly.
- **Suggested direction to fix:** Use `encoding="utf-8-sig"` (auto-strips BOM) or add explicit BOM detection/stripping before processing.

---

## DATA-02: No dithering when saving PCM16 audio
- **File + lines:** `build_dataset.py:158`
- **Snippet:**
  ```python
  torchaudio.save(tmp, wav, target_sr, encoding="PCM_S", bits_per_sample=16)
  ```
- **What is wrong:** `torchaudio.save` with `encoding="PCM_S"` and `bits_per_sample=16` converts float32 audio to int16 without applying dithering. Dithering is recommended when reducing bit depth to minimize quantization distortion, especially for audio that has been resampled.
- **Why it matters:** Without dithering, quantization noise can cause audible artifacts in the training data, particularly for clips that have been resampled from 44.1 kHz or higher to 24 kHz. The impact is subtle but can degrade model convergence or evaluation quality.
- **Suggested direction to fix:** Apply dithering (e.g., add triangular probability density noise) before saving, or use `torchaudio.functional.dither` if available in the installed version.

---

## DATA-03: Missing-file error crashes `build_parquet`
- **File + lines:** `build_dataset.py:365`
- **Snippet:**
  ```python
  df["audio_data"] = [open(utt2wav[u], "rb").read() for u in chunk]
  ```
- **What is wrong:** The list comprehension reads every wav file raw via `open(utt2wav[u], "rb").read()`. If any referenced wav file is missing (e.g., not yet normalized, or path typo), a `FileNotFoundError` is raised and the **entire parquet build aborts**, losing all previously generated chunks.
- **Why it matters:** In a pipeline that processes hunreds of clips, a single missing file stops the whole run. The user would need to manually inspect which file failed and rerun, or add manual recovery steps. No graceful degradation or skip logic exists.
- **Suggested direction to fix:** Wrap the `open(...).read()` in a try/except, log the missing utt, and either skip it or fill with a placeholder (e.g., empty bytes), then continue building the remaining parquet chunks.

---

## DATA-04: Dedupe logic keeps first occurrence on equal text length
- **File + lines:** `build_dataset.py:121-122`
- **Snippet:**
  ```python
  if len(r["text"]) > len(prev["text"]):
      prev.update({"text": r["text"], "dur": r["dur"]})
  continue
  ```
- **What is wrong:** The deduplication condition uses strict `>` (greater than). When two rows share the same `utt` (same audio path) and have **equal-length** text, the first one encountered is kept and the later one is discarded as duplicate. The later row's text is silently lost.
- **Why it matters:** If the corpus has duplicate audio entries with equally long transcriptions, the pipeline discards one arbitrarily. This can affect data completeness and reproducibility. The documented behavior ("conserva el texto más largo") is correct for the strict‑longer case, but the equal‑length case is unspecified.
- **Suggested direction to fix:** Change `>` to `>=` if the intent is to keep the **last** occurrence on ties, or add explicit tie‑breaking logic (e.g., by `dur` or by insertion order).

---

## DATA-05: `make_utt_id` limited to specific audio extensions
- **File + lines:** `build_dataset.py:83-86`
- **Snippet:**
  ```python
  for ext in (".wav", ".WAV", ".flac", ".mp3", ".m4a"):
      if stem.endswith(ext):
          stem = stem[: -len(ext)]
          break
  ```
- **What is wrong:** The function only strips the five listed extensions (.wav, .WAV, .flac, .mp3, .m4a). Any other extension (e.g., .ogg, .oga, .raw) would **not** be removed, so the utterance ID would include the extension string. This can cause ID collisions or IDs that do not match the expected pattern.
- **Why it matters:** If the corpus contains audio files with uncommon extensions, `make_utt_id` would produce incorrect utterance IDs, which would then mismatch the IDs written in `wav.scp`, `utt2spk`, etc., breaking the Kaldi-formatted data files downstream.
- **Suggested direction to fix:** Either extend the tuple with common audio extensions, or make the function generic by stripping everything after the last `.` in the stem (e.g., `stem = os.path.splitext(stem)[0]`).

---

## DATA-06: Pipe character in text breaks manifest parsing
- **File + lines:** `build_dataset.py:66`
- **Snippet:**
  ```python
  parts = line.split("|")
  if len(parts) != 4:
      raise ValueError(...)
  ```
- **What is wrong:** The manifest format uses `|` as delimiter, and the split produces exactly 4 parts. If the `text` field contains a literal `|` character, the split produces ≥5 parts, triggering the `ValueError` "tiene X campos, se esperaban 4".
- **Why it matters:** Any Spanish text containing a pipe (e.g., rare, but possible in special notations) would cause the entire manifest to be rejected. The pipeline has no mechanism to quote or escape the delimiter within field values.
- **Suggested direction to fix:** Adopt CSV-style quoting for fields containing the delimiter, or switch to a CSV format with proper escaping. Alternatively, validate that no `|` appears in the text field before splitting, or preprocess text to replace `|` with another character.

---

## DATA-07: Exception swallowing in `normalize_audio` causes silent row drops
- **File + lines:** `build_dataset.py:161-162`
- **Snippet:**
  ```python
  except Exception as exc:  # noqa: BLE001 - se reporta y se sigue
      failures.append({"utt": it["utt"], "audio": it["audio"], "error": repr(exc)})
  ```
- **What is wrong:** All exceptions during audio normalization are caught, recorded in a `failures` list, and processing continues. The caller (`main`) then filters rows with `rows = [r for r in rows if r["utt"] in durations]` (line 446). If a clip failed normalization, its utterance ID is **not** added to the `durations` dict, and the row is silently dropped from the output.
- **Why it matters:** The user may see a reduced clip count in the final report without understanding that audio normalization errors caused the drops. No warning or summary is printed about how many clips were lost to normalization failures, making it hard to diagnose data quality issues.
- **Suggested direction to fix:** After the main loop, compare `len(rows)` before and after the `durations` filter and print a warning such as "X clips dropped due to prior audio normalization failures". Or, re‑try normalization for failed clips before dropping them.

---

## DATA-08: `make_serve_dir.py` broken symlink handling
- **File + lines:** `make_serve_dir.py:48-49`
- **Snippet:**
  ```python
  if os.path.exists(dst) or os.path.islink(dst):
      continue
  ```
- **What is wrong:** The check `os.path.islink(dst)` returns `True` for **broken** symlinks. When `dst` is a broken symlink, the condition is True and the code `continue`s, leaving the broken symlink in place instead of replacing it with a valid one (or a copy).
- **Why it matters:** If the output serve directory already contains a broken symlink (e.g., from a previous run where the source was moved), the pipeline silently skips re‑creating it. When `CosyVoice3` later tries to load that file, it will fail with `FileNotFoundError` or similar, and the serving infrastructure may crash or silently produce no audio.
- **Suggested direction to fix:** Remove or replace broken symlinks before deciding to skip. For example: `if os.path.islink(dst) and not os.path.exists(dst): os.remove(dst)` before the `continue`.

---

## DATA-09: `test_build_dataset.py` has limited stdlib-only coverage
- **File + lines:** `test_build_dataset.py` (entire file)
- **What is wrong:** The test file explicitly avoids importing torch/onnxruntime and only tests stdlib functions (`make_utt_id`, `clean_text`, `dedupe_rows`, `read_manifest`, `write_refs`, `write_kaldi`). Several critical functions are **not tested at all**: `normalize_audio`, `precompute_features`, `build_parquet`, and the `main()` orchestration flow. The existing tests also do not cover edge cases such as UTF-8 BOM, CRLF line endings, pipe characters in text, or missing wav files.
- **Why it matters:** Bugs in the untested code paths (e.g., PCM16 conversion, resampling, parquet writing) can go undetected for releases. The stdlib‑only constraint is a design choice, but the test suite should still exercise the functions that are most likely to introduce pipeline corruption.
- **Suggested direction to fix:** Add tests for `normalize_audio` using mock torchaudio objects, test `build_parquet` with missing‑file scenarios, and add at least one test per function that exercises the error‑branching logic. Consider a separate test file that imports the full module (with torch) for end‑to‑end integration.

---

## DATA-10: `write_kaldi` rejects audio dirs with spaces (intentional but potentially surprising)
- **File + lines:** `build_dataset.py:172-175`
- **Snippet:**
  ```python
  if " " in os.path.abspath(audio_dir):
      raise ValueError(
          "la ruta del audio contiene espacios (%r): wav.scp se parsea con "
          "split() en el pipeline oficial" % audio_dir)
  ```
- **What is wrong:** The check is correct for Kaldi compatibility (wav.scp parsed with `split()`), but it **unconditionally raises** if the absolute path of `audio_dir` contains any space character. On Windows, many users have paths with spaces (e.g., `C:\Users\Name\Documents\...`). The check does not distinguish between "the audio_dir itself has spaces" vs. "some component path has spaces".
- **Why it matters:** Users on Windows with spaced directory names will get a hard `SystemExit` and must rename or symlink their data to a path without spaces. The error message is accurate but offers no workaround (e.g., using `--reuse-audio` or creating a symlink).
- **Suggested direction to fix:** Document the Kaldi space restriction clearly, or add an option to auto‑symlink into a temporary space‑free path. Do not modify the code itself (the constraint is intentional for Kaldi interop).

---

# Top 5 Most Serious Findings

1. **DATA-03: Missing-file error crashes `build_parquet` (High)** — A single missing wav file aborts the entire parquet build, potentially losing all progress on that split. This is the highest‑impact bug because it stops the pipeline cold with no graceful degradation.

2. **DATA-06: Pipe character in text breaks manifest parsing (Medium‑High)** — Any text containing a `|` causes the manifest to be rejected with a ValueError. Since the manifest is the single source of truth for the pipeline, this can silently halt the entire data preparation if the corpus includes such text.

3. **DATA-01: UTF-8 BOM not handled in `read_manifest` (Medium)** — If a manifest file has a UTF-8 BOM (common on Windows editors), the BOM character can end up in audio paths, causing file-not-found errors downstream. The code’s header‑detection logic happens to work when a header is present, but fails when there is no header.

4. **DATA-07: Exception swallowing in `normalize_audio` causes silent row drops (Medium)** — Normalization errors are caught and recorded, but the downstream filter silently drops rows whose utterances have no duration entry. Users may lose clips without knowing why, leading to mysterious reductions in the final dataset size.

5. **DATA-08: `make_serve_dir.py` broken symlink handling (Low‑Medium)** — Broken symlinks in the serve directory are left in place, and when CosyVoice3 later tries to load those files, it will fail. This can cause serving failures that are hard to diagnose because the symlink appears "set up" but is non‑functional.