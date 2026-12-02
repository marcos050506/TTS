#!/usr/bin/env python3
"""Pruebas de las funciones puras de kit/build_dataset.py.

No importa torch/onnxruntime: build_dataset los importa dentro de las funciones
de audio/features, asi que este test corre en cualquier Python 3.10+ (aqui, el
de LibreOffice). Comprueba lo que de verdad puede corromper un split:

  * ids de utterance estables y sin espacios
  * limpieza de texto (marcas < >)
  * deduplicacion por audio conservando la transcripcion mas larga
  * lectura estricta de los manifiestos
  * refs.csv (clip mas largo por speaker)
  * wav.scp rechaza rutas con espacios

Uso:  python kit/test_build_dataset.py
"""

import os
import tempfile
import unittest

import build_dataset as bd


class TestUttId(unittest.TestCase):
    def test_path_to_id(self):
        self.assertEqual(bd.make_utt_id("73/Deje_18.wav"), "73_Deje_18")
        self.assertEqual(bd.make_utt_id("unknown/Chisme_69.wav"), "unknown_Chisme_69")

    def test_no_extension_left(self):
        utt = bd.make_utt_id("44/Dat_2.wav")
        self.assertFalse(utt.endswith(".wav"))
        self.assertNotIn("/", utt)

    def test_spaces_become_underscores(self):
        self.assertEqual(bd.make_utt_id("a b/c d.wav"), "a_b_c_d")

    def test_stable(self):
        self.assertEqual(bd.make_utt_id("x/ y.wav"), bd.make_utt_id("x/ y.wav"))


class TestCleanText(unittest.TestCase):
    def test_collapses_whitespace(self):
        self.assertEqual(bd.clean_text("  hola \n mundo  "), "hola mundo")

    def test_strip_angle_default(self):
        self.assertEqual(bd.clean_text("< MINFAR > dijo >3 veces"), "MINFAR dijo 3 veces")

    def test_raw_keeps_angle(self):
        self.assertEqual(bd.clean_text("< x >", policy="raw"), "< x >")

    def test_preserves_accents(self):
        self.assertEqual(bd.clean_text("¿Cuántas páginas?"), "¿Cuántas páginas?")


class TestDedupe(unittest.TestCase):
    def test_keeps_longest_text(self):
        rows = [
            {"audio": "a/b.wav", "spk": "s", "text": "OK.", "dur": 0.4},
            {"audio": "a/b.wav", "spk": "s", "text": "Yo si tengo, pero en mi oficina.", "dur": 0.4},
        ]
        out, n_dup = bd.dedupe_rows(rows)
        self.assertEqual(n_dup, 1)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["text"], "Yo si tengo, pero en mi oficina.")
        self.assertEqual(out[0]["utt"], "a_b")

    def test_distinct_audio_kept(self):
        rows = [
            {"audio": "a/1.wav", "spk": "s", "text": "uno", "dur": 1.0},
            {"audio": "a/2.wav", "spk": "s", "text": "dos", "dur": 1.0},
        ]
        out, n_dup = bd.dedupe_rows(rows)
        self.assertEqual((len(out), n_dup), (2, 0))


class TestReadManifest(unittest.TestCase):
    def _write(self, text):
        fd, path = tempfile.mkstemp(suffix=".csv")
        os.close(fd)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        self.addCleanup(os.remove, path)
        return path

    def test_with_header(self):
        p = self._write("audio_path|speaker_id|text|duracion\na/b.wav|s|hola|1.5\n")
        rows = bd.read_manifest(p)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["audio"], "a/b.wav")
        self.assertAlmostEqual(rows[0]["dur"], 1.5)

    def test_without_header(self):
        p = self._write("a/b.wav|s|hola|1.5\n")
        rows = bd.read_manifest(p)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["spk"], "s")

    def test_malformed_raises(self):
        p = self._write("audio_path|speaker_id|text|duracion\na/b.wav|s|hola\n")
        with self.assertRaises(ValueError):
            bd.read_manifest(p)

    def test_empty_field_raises(self):
        p = self._write("audio_path|speaker_id|text|duracion\na/b.wav||hola|1.5\n")
        with self.assertRaises(ValueError):
            bd.read_manifest(p)


class TestRefsAndKaldi(unittest.TestCase):
    def setUp(self):
        # ruta sin espacios (write_kaldi rechaza espacios, a proposito)
        self.tmp = tempfile.mkdtemp(dir=os.getcwd())
        self.addCleanup(lambda: __import__("shutil").rmtree(self.tmp, ignore_errors=True))

    def test_refs_picks_longest_and_marks_quality(self):
        rows = [
            {"utt": "a", "spk": "s1", "text": "corto", "audio": "s1/a.wav"},
            {"utt": "b", "spk": "s1", "text": "largo", "audio": "s1/b.wav"},
            {"utt": "c", "spk": "s2", "text": "unico", "audio": "s2/c.wav"},
        ]
        durations = {"a": 1.0, "b": 5.0, "c": 2.0}
        _, refs = bd.write_refs(self.tmp, rows, durations)
        by = {r["speaker_id"]: r for r in refs}
        self.assertEqual(by["s1"]["utt"], "b")
        self.assertEqual(by["s1"]["quality"], "ok")
        self.assertEqual(by["s2"]["quality"], "low")

    def test_kaldi_rejects_space_in_audio_dir(self):
        with self.assertRaises(ValueError):
            bd.write_kaldi(os.path.join(self.tmp, "out"),
                           [{"utt": "a", "spk": "s", "text": "x"}],
                           "C:/con espacio/audio", "instr")

    def test_kaldi_writes_all_files(self):
        rows = [
            {"utt": "a", "spk": "s1", "text": "uno"},
            {"utt": "b", "spk": "s1", "text": "dos"},
        ]
        out = os.path.join(self.tmp, "kaldi")
        spk2utt = bd.write_kaldi(out, rows, os.path.join(self.tmp, "audio"), "INSTR")
        for name in ("wav.scp", "text", "utt2spk", "spk2utt", "instruct"):
            self.assertTrue(os.path.exists(os.path.join(out, name)), name)
        self.assertEqual(list(spk2utt), ["s1"])
        self.assertEqual(len(spk2utt["s1"]), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)