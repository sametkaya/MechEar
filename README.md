# MechEar

Acoustic awareness for machines: a compact edge device that listens from a moving
platform (drone, tracked vehicle, robot), suppresses the platform's own noise,
tells **what** the surrounding sound is and **where** it comes from.

Built for the **T3 Gemstone Challenge – Edge AI** category on the T3 Gemstone O1 board.

## What it does

- **Sound classification** under heavy platform noise — a small CNN over log-mel features,
  trained with on-the-fly noise mixing at SNRs from -12 to +12 dB.
- **Speech and language** — Turkish and English speech are separate classes, so the system
  reports not only "someone is speaking" but in which language.
- **Direction of arrival** — SRP-PHAT azimuth estimation over an 8-microphone ring
  (INMP441) mounted around a rigid cylinder, with free-field and rigid-cylinder delay models.
- **Live application** — PySide6 window on the board's HDMI output: compass, class bars,
  spectrogram; capture, classification and direction run in separate threads.

## Repository layout

| Path | Role |
|---|---|
| `mechear/` | library: audio I/O, features, model, ONNX inference engine, DOA, sources |
| `scripts/` | dataset preparation, feature cache, training, evaluation, ONNX export, board check |
| `app/` | PySide6 live application (see `app/README.md`) |
| `configs/` | dataset, training and live-run configuration (YAML) |
| `hardware/` | microphone array schematic, wiring diagram, pin map (see `hardware/README.md`) |
| `docs/` | project document |
| `runs/` | training runs: logs and metrics, plus the deployed ONNX model |

Datasets and the feature cache are not versioned; see below for how to rebuild them.

## Quick start

```bash
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt                   # training / evaluation on a PC
pip install -r requirements-board.txt             # live application (board or PC)
```

Dataset preparation, training and evaluation:

```bash
python scripts/prepare_dataset.py                 # manifests + fixed noise overlays
python scripts/build_cache.py                     # log-mel feature cache
python scripts/train.py --config configs/train.yaml --name my_run
python scripts/evaluate.py --run runs/my_run --split test
python scripts/export_onnx.py --run runs/my_run
```

Live application:

```bash
python app/main.py                                # PC, simulated source, no hardware
python app/main.py --source mic --autostart       # real microphones
QT_QPA_PLATFORM=linuxfb python app/main.py --fullscreen --source mic --autostart   # board over HDMI
```

## Data

Public sources, downloaded locally into `dataset/`:
ESC-50 and UrbanSound8K for environmental sounds, LibriSpeech (English) and
FLEURS (Turkish) for speech, DroneAudioset plus Creative-Commons tracked-vehicle
recordings for platform noise. `configs/dataset.yaml` holds the class mapping and
the overlay settings.

## Results

Current run (`runs/v2_online`, 11 classes, test split, 10 659 clips):

| Condition | Accuracy | Macro F1 |
|---|---|---|
| Raw clips, no platform noise | 0.83 | 0.84 |
| Mixed with drone noise | 0.76 | 0.77 |
| Mixed with tracked-vehicle noise | 0.67 | 0.67 |
| All conditions | 0.72 | 0.73 |

Speech detection: precision 0.97, recall 0.91. Language identification given detected
speech: 0.75. Per-class and per-SNR numbers are in `runs/v2_online/results_test.json`.

## Status

Training and evaluation run end to end on a PC. The microphone array is being built,
and the live application has not yet been validated on the board with real microphones;
`app/README.md` lists what is still unverified.
