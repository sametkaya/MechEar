#!/usr/bin/env python3
"""First checks on the board, no display needed.

    python3 scripts/board_check.py bench                      model latency on the CPU
    python3 scripts/board_check.py bench --engine tidl        the same through the accelerator
    python3 scripts/board_check.py devices                    list audio capture devices
    python3 scripts/board_check.py levels --seconds 5         record and print the level of every channel
                                                              (tap one microphone at a time to find the channel order)
    python3 scripts/board_check.py classify --wav clip.wav    classify one 16 kHz wav file
"""
import argparse
import os
import sys
import time

import numpy as np
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from mechear.engine import Classifier, level_dbfs, normalise_level  # noqa: E402


def load(cfg, engine):
    full = lambda p: p if os.path.isabs(p) else os.path.join(ROOT, p)
    tidl = {k: (full(v) if k == "artifacts_folder" else v) for k, v in (cfg["engine"].get("tidl_options") or {}).items()}
    c = Classifier(full(cfg["model"]), engine, cfg["engine"].get("threads", 2), tidl)
    print(f"provider in use: {c.provider}" + (f"   ({c.note})" if c.note else ""))
    return c


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["bench", "devices", "levels", "classify"])
    ap.add_argument("--config", default=os.path.join(ROOT, "configs", "live.yaml"))
    ap.add_argument("--engine", choices=["cpu", "tidl"], default="cpu")
    ap.add_argument("--runs", type=int, default=30)
    ap.add_argument("--seconds", type=float, default=5.0)
    ap.add_argument("--wav")
    a = ap.parse_args()
    cfg = yaml.safe_load(open(a.config, encoding="utf-8"))

    if a.command == "devices":
        import sounddevice as sd
        print(sd.query_devices())

    elif a.command == "levels":
        import sounddevice as sd
        au = cfg["audio"]
        print(f"recording {a.seconds:.0f} s from device {au['device']!r}, {au['channels']} channel(s) at {au['sample_rate']} Hz ...")
        x = sd.rec(int(a.seconds * au["sample_rate"]), samplerate=au["sample_rate"], channels=au["channels"], device=au["device"], dtype="float32")
        sd.wait()
        for ch in range(x.shape[1]):
            v = x[:, ch] - x[:, ch].mean()
            print(f"  channel {ch}: level {level_dbfs(v):6.1f} dBFS   peak {np.abs(v).max():.3f}   DC offset {x[:, ch].mean():+.4f}")

    elif a.command == "bench":
        c = load(cfg, a.engine)
        wave = (0.05 * np.random.default_rng(0).standard_normal(c.n_samples)).astype(np.float32)
        c.predict(wave)                                           # warm-up
        f, n = zip(*[c.predict(wave)[2:] for _ in range(a.runs)])
        print(f"features: median {np.median(f):.1f} ms    network: median {np.median(n):.1f} ms, worst {np.max(n):.1f} ms    ({a.runs} runs)")

    elif a.command == "classify":
        import soundfile as sf
        c = load(cfg, a.engine)
        x, sr = sf.read(a.wav, dtype="float32", always_2d=True)
        assert sr == c.cfg.sample_rate, f"{sr} Hz file, the model expects {c.cfg.sample_rate} Hz"
        mono = x.mean(axis=1)
        mono = np.pad(mono, (0, max(0, c.n_samples - len(mono))))[:c.n_samples]
        t = time.perf_counter()
        p = c.predict(normalise_level(mono))[0]
        print(f"{(time.perf_counter() - t) * 1e3:.0f} ms")
        for k in np.argsort(p)[::-1][:3]:
            print(f"  {c.classes[k]:<18}{100 * p[k]:5.1f}%")


if __name__ == "__main__":
    main()
