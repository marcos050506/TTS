#!/usr/bin/env python3
"""Smoke manual contra un backend VozLatam ya corriendo en :8000.

No es un test unitario (esos viven en tests/). Sirve para comprobar rápido un
servidor real (p. ej. con ENGINE=mock o apuntando a CosyVoice por ngrok).

Uso:
    python vozlatam/backend/scripts/manual_api_check.py [--base http://localhost:8000]

Todos los requests llevan timeout para no colgar el proceso si el server no responde.
"""

import argparse
import io
import sys
import wave

import httpx

TIMEOUT = 30.0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8000")
    args = ap.parse_args()
    base = args.base.rstrip("/") + "/api/v1"
    ok = True

    with httpx.Client(timeout=TIMEOUT) as c:
        r = c.get(f"{base}/health")
        print(f"1. health        : {r.status_code} {r.json()}")
        ok &= r.status_code == 200

        r = c.get(f"{base}/voices")
        voices = r.json()
        print(f"2. voices        : {r.status_code} ({len(voices)} voces)")
        ok &= r.status_code == 200 and len(voices) > 0
        if not voices:
            return 1
        vid = voices[0]["id"]

        r = c.get(f"{base}/voices/{vid}/ref")
        with wave.open(io.BytesIO(r.content), "rb") as wf:
            print(f"3. voice ref     : {r.status_code} WAV {wf.getnchannels()}ch "
                  f"{wf.getsampwidth() * 8}bit {wf.getframerate()}Hz {wf.getnframes()} frames")
        ok &= r.status_code == 200

        r = c.post(f"{base}/synthesize",
                   json={"voice_id": vid, "text": "Hola, prueba de VozLatam.", "speed": 1.0, "seed": 42})
        data = r.json()
        print(f"4. synthesize    : {r.status_code} job={data.get('job_id')} engine={data.get('engine')}")
        ok &= r.status_code == 200
        job = data.get("job_id")

        r = c.get(f"{base}/audio/{job}.wav")
        with wave.open(io.BytesIO(r.content), "rb") as wf:
            print(f"5. download wav  : {r.status_code} WAV {wf.getnchannels()}ch "
                  f"{wf.getsampwidth() * 8}bit {wf.getframerate()}Hz {wf.getnframes()} frames")
        ok &= r.status_code == 200

        r = c.post(f"{base}/synthesize", json={"voice_id": vid, "text": "", "speed": 1.0})
        print(f"6. empty text    : {r.status_code} (esperado 422)")
        ok &= r.status_code == 422

        r = c.post(f"{base}/synthesize", json={"voice_id": "no_existe", "text": "Hola"})
        print(f"7. unknown voice : {r.status_code} (esperado 404)")
        ok &= r.status_code == 404

    print("OK" if ok else "FALLÓ")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
