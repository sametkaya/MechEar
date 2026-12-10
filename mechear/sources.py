"""Audio sources for the live application. Every source yields float32 blocks of shape (block, channels).

  MicSource   ALSA capture through sounddevice (the INMP441 array on McASP0, or any USB microphone),
              with a high-pass that removes the microphones' sub-30 Hz rumble
  FileSource  plays a wav file in a loop at real-time speed (mono or multi-channel)
  SimSource   builds a multi-channel scene (one channel per microphone) from mono dataset clips: each clip arrives from a new
              azimuth, optionally mixed with platform noise that is identical on all channels
"""
from __future__ import annotations

import glob
import math
import os
import queue
import random
import time

import numpy as np

from .doa import simulate_array


def read_wav(path: str, sample_rate: int) -> np.ndarray:
    """Returns float32 (n, channels). The file must already be at sample_rate."""
    import soundfile as sf

    x, sr = sf.read(path, dtype="float32", always_2d=True)
    if sr != sample_rate:
        raise ValueError(f"{path}: {sr} Hz, expected {sample_rate} Hz")
    return x


class _Paced:
    """Hands out blocks from a generator of long arrays at real-time speed."""

    def __init__(self, sample_rate: int, block: int):
        self.sr, self.block = sample_rate, block
        self._buf = np.zeros((0, 1), np.float32)
        self._next = None

    def _more(self) -> np.ndarray:
        raise NotImplementedError

    def start(self):
        self._next = time.monotonic()

    def stop(self):
        pass

    def read(self) -> np.ndarray:
        while len(self._buf) < self.block:
            more = self._more()
            self._buf = more if len(self._buf) == 0 else np.concatenate([self._buf, more])
        out, self._buf = self._buf[:self.block], self._buf[self.block:]
        self._next += self.block / self.sr
        delay = self._next - time.monotonic()
        if delay > 0:
            time.sleep(delay)
        else:
            self._next = time.monotonic()                 # fell behind; do not try to catch up
        return out


class FileSource(_Paced):
    def __init__(self, path: str, sample_rate: int, block: int):
        super().__init__(sample_rate, block)
        self.data = read_wav(path, sample_rate)
        self.channels = self.data.shape[1]
        self.truth = None

    def _more(self):
        return self.data


class SimSource(_Paced):
    def __init__(self, clips_dir: str, sample_rate: int, block: int, mic_angles_deg, radius_m: float, model: str = "cylinder",
                 noise_file: str | None = None, snr_db: float = 0.0, azimuth_step_deg: float = 45.0, seed: int = 0):
        super().__init__(sample_rate, block)
        self.files = sorted(glob.glob(os.path.join(clips_dir, "*.wav")))
        if not self.files:
            raise FileNotFoundError(f"no wav files in {clips_dir}")
        self.rng = random.Random(seed)
        self.mics, self.radius, self.model = list(mic_angles_deg), radius_m, model
        self.channels = len(self.mics)
        self.noise = read_wav(noise_file, sample_rate)[:, 0] if noise_file else None
        self.snr_db, self.step = snr_db, azimuth_step_deg
        self.azimuth, self._npos = 0.0, 0
        self.truth = None                                  # (file name, azimuth) of the clip now playing

    def _more(self):
        path = self.rng.choice(self.files)
        mono = read_wav(path, self.sr)[:, 0]
        self.azimuth = (self.azimuth + self.step) % 360.0
        x = simulate_array(mono, self.azimuth, self.mics, self.radius, self.sr, self.model)
        if self.noise is not None:
            idx = (self._npos + np.arange(len(mono))) % len(self.noise)
            self._npos = int((self._npos + len(mono)) % len(self.noise))
            n = self.noise[idx]
            gain = np.sqrt(np.mean(mono ** 2) + 1e-12) / (np.sqrt(np.mean(n ** 2) + 1e-12) * 10 ** (self.snr_db / 20.0))
            x = x + (gain * n)[:, None]                    # platform noise: same signal on every microphone
            x = x / max(1.0, float(np.abs(x).max()))
        self.truth = (os.path.basename(path), self.azimuth)
        return x.astype(np.float32)


class _HighPass:
    """Removes the rumble the MEMS microphones put out below about 30 Hz.

    That rumble is DC drift and 1/f noise, not sound: in a quiet room it measured -41 dBFS
    with 94 percent of its energy under 10 Hz. It dominates the window RMS, so the level
    normalisation in engine.normalise_level ends up driven by the rumble instead of by the
    sound, and it fills the lowest mel bands. The feature front end starts at 50 Hz, so
    cutting below that costs the network nothing.

    The filter is x minus a moving average applied twice, which is a linear-phase FIR
    high-pass. Both averages are computed with cumulative sums, so there is no per-sample
    Python loop and the cost does not grow with the filter length - the capture thread on
    the board has to keep up in Python. Group delay is L - 1 samples (about 11 ms at the
    default cutoff) and is identical on every channel, so direction finding is unaffected.
    """

    def __init__(self, cutoff_hz: float, sample_rate: int, channels: int):
        self.L = max(3, int(round(0.42 * sample_rate / cutoff_hz)))
        self.pad = 2 * (self.L - 1)
        self.hist = np.zeros((self.pad, channels), dtype=np.float64)

    def _box(self, v: np.ndarray) -> np.ndarray:
        c = np.cumsum(np.concatenate([np.zeros((1, v.shape[1])), v]), axis=0)
        return (c[self.L:] - c[:-self.L]) / self.L

    def __call__(self, x: np.ndarray) -> np.ndarray:
        x = np.asarray(x, dtype=np.float64)
        v = np.concatenate([self.hist, x])
        self.hist = v[-self.pad:].copy()
        smooth = self._box(self._box(v))                  # length len(x)
        return (v[self.L - 1:self.L - 1 + len(x)] - smooth).astype(np.float32)


class MicSource:
    def __init__(self, device, channels: int, sample_rate: int, block: int, channel_map=None, highpass_hz: float = 30.0):
        self.device, self.channels_in, self.sr, self.block = device, channels, sample_rate, block
        self.map = list(channel_map) if channel_map else list(range(channels))
        self.channels = len(self.map)
        self.highpass = _HighPass(highpass_hz, sample_rate, self.channels) if highpass_hz and highpass_hz > 0 else None
        self.truth = None
        self._q: queue.Queue = queue.Queue(maxsize=50)
        self._stream = None
        self.overflows = 0

    def _callback(self, indata, frames, t, status):
        if status:
            self.overflows += 1
        try:
            self._q.put_nowait(indata.copy())
        except queue.Full:
            self.overflows += 1

    def start(self):
        import sounddevice as sd

        self._stream = sd.InputStream(device=self.device, channels=self.channels_in, samplerate=self.sr, blocksize=self.block,
                                      dtype="float32", callback=self._callback)
        self._stream.start()

    def stop(self):
        if self._stream is not None:
            self._stream.stop(); self._stream.close(); self._stream = None

    def read(self) -> np.ndarray:
        x = self._q.get(timeout=2.0)[:, self.map]
        return x if self.highpass is None else self.highpass(x)


def make_source(cfg: dict, kind: str, root: str):
    a, d, s = cfg["audio"], cfg["doa"], cfg["sim"]
    block = int(a["sample_rate"] * a["block_ms"] / 1000)
    full = lambda p: p if (p is None or os.path.isabs(p)) else os.path.join(root, p)
    if kind == "mic":
        return MicSource(a["device"], a["channels"], a["sample_rate"], block, a.get("channel_map"),
                         a.get("highpass_hz", 30.0))
    if kind == "file":
        return FileSource(full(a["file"]), a["sample_rate"], block)
    if kind == "sim":
        return SimSource(full(s["clips_dir"]), a["sample_rate"], block, d["mic_angles_deg"], d["radius_m"], s.get("model", "cylinder"),
                         full(s.get("noise_file")), s.get("snr_db", 0.0), s.get("azimuth_step_deg", 45.0))
    raise ValueError(kind)
