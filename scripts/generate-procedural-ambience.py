"""Deterministic procedural ambience WAV generator (standard library only)."""
import argparse
import json
import math
import pathlib
import random
import re
import struct
import wave

RATE = 22050
MODES = {"rain", "wind", "storm", "river", "waterfall", "fire", "cave", "ocean", "thunder"}

def generate(spec, output):
    ident = spec["id"]
    mode = spec["mode"]
    duration = float(spec.get("duration", 12))
    intensity = float(spec.get("intensity", 0.6))
    if not re.fullmatch(r"[A-Za-z0-9_-]+", ident) or mode not in MODES:
        raise ValueError("Invalid ID or mode")
    if not 2 <= duration <= 60 or not 0 <= intensity <= 1:
        raise ValueError("Invalid duration or intensity")
    rng = random.Random(int(spec.get("seed", 1)))
    n = int(RATE * duration)
    slow = fast = crackle = 0.0
    samples = []
    for i in range(n):
        t = i / RATE
        phase = 2 * math.pi * i / n
        white = rng.uniform(-1, 1)
        slow += 0.012 * (white - slow)
        fast += 0.18 * (white - fast)
        gust = 0.65 + 0.25 * math.sin(phase * 3) + 0.1 * math.sin(phase * 7)
        if mode == "rain":
            v = 0.5 * fast + 0.12 * white
        elif mode in ("wind", "storm", "cave"):
            v = gust * (slow * 3 + fast * (0.15 if mode == "cave" else 0.35))
        elif mode in ("river", "waterfall", "ocean"):
            envelope = 0.65 + 0.35 * math.sin(phase * 3) if mode == "ocean" else 0.9
            v = envelope * (fast * 0.65 + slow * 1.6 + white * (0.15 if mode == "waterfall" else 0.05))
        elif mode == "fire":
            if rng.random() < 0.0015:
                crackle = rng.uniform(-0.8, 0.8)
            v = slow * 1.8 + fast * 0.15 + crackle
            crackle *= 0.88
        else:
            v = (slow * 4 + fast * 0.3) * min(1, t * 8) * math.exp(-t * 0.8)
        samples.append(v * intensity)
    loop = bool(spec.get("loop", mode != "thunder"))
    if loop:
        # Overlap the tail with the head, removing the duplicated head segment.
        k = min(int(RATE * 0.25), n // 4)
        for i in range(k):
            a = i / max(1, k - 1)
            samples[n-k+i] = samples[n-k+i] * (1-a) + samples[i] * a
        samples = samples[k:]
    else:
        k = min(RATE // 20, n // 4)
        for i in range(k):
            samples[i] *= i / k
            samples[-1-i] *= i / k
    peak = max(abs(v) for v in samples) or 1
    scale = min(1, 0.9 / peak)
    output.mkdir(parents=True, exist_ok=True)
    path = output / (ident + ".wav")
    with wave.open(str(path), "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        w.writeframes(struct.pack("<" + "h" * len(samples), *(round(v * scale * 32767) for v in samples)))
    return {"id": ident, "file": path.name, "durationSeconds": len(samples)/RATE, "loop": loop, "sampleRate": RATE, "mode": mode, "source": "procedural"}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("manifest", type=pathlib.Path)
    p.add_argument("output", type=pathlib.Path)
    args = p.parse_args()
    specs = json.loads(args.manifest.read_text(encoding="utf-8"))
    ids = [s["id"] for s in specs]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate audio IDs")
    results = [generate(s, args.output) for s in specs]
    (args.output / "procedural-inventory.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Generated {len(results)} procedural ambience assets")

if __name__ == "__main__":
    main()
