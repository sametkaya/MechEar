#!/usr/bin/env python3
"""Draw the MechEar single-microphone bring-up wiring diagram.

One INMP441 on the first McASP0 data line, used to prove clocks, format and driver
before the eight-microphone cylinder is built.

Usage:  python draw_1mic_diagram.py [--lang en|tr] [--out DIR]
Requires: matplotlib
"""
import argparse, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch

plt.rcParams["font.family"] = "DejaVu Sans"
INK, MUT, LINE = "#1F2933", "#52606D", "#9AA5B1"
NET = {"+3V3": "#C0392B", "GND": "#3B4651", "SCK": "#D9822B", "WS": "#8E5BD9", "SD0": "#2F9E62"}
PINS = {"+3V3": (1, "-", "3.3 V"), "GND": (6, "-", "GND"), "SCK": (12, "D25", "MCASP0_ACLKX"),
        "WS": (35, "C26", "MCASP0_AFSX"), "SD0": (38, "F23", "MCASP0_AXR0")}

T = {
 "en": dict(
   title="MechEar - single-microphone bring-up",
   sub="One INMP441 on data line SD0. Proves pinmux, clocks, I2S format and the capture path before the array is built. Not yet tested on hardware.",
   module="INMP441 module", port="sound port", hdr="T3 Gemstone O1 - 40-pin header (Raspberry Pi compatible layout)",
   even="even", odd="odd", res="100 kΩ pull-down",
   tbl=["Signal", "Header pin", "McASP0 function", "SoC ball", "Wire", "Goes to"],
   goes={"+3V3": "VDD of the module", "GND": "GND and L/R of the module", "SCK": "SCK (bit clock, 1.024 MHz at 16 kHz)",
         "WS": "WS (word select, 16 kHz)", "SD0": "SD (serial data, 24 bit in a 32 bit slot)"},
   notes_h="Notes",
   notes=["1. L/R tied to GND puts the microphone in slot 0, so it arrives as channel 0. Tied to 3.3 V it becomes channel 1.",
          "2. The I2S frame always carries two slots. The second one stays empty here; R1 holds the line at zero while nobody drives it.",
          "3. Overlay: hardware/overlays/k3-am67a-t3-gem-o1-mechear-mic-2ch.dts  (build with dtc -@, copy the .dtbo to /boot/overlays, add it to uEnv.txt).",
          "4. Settings: configs/live_1mic.yaml opens two channels and keeps channel 0. Direction finding stays off with a single microphone.",
          "5. Test: python3 scripts/board_check.py record --config configs/live_1mic.yaml --seconds 10",
          "6. Keep the wires under 20 cm. Crossing lines are not connected; a dot marks a connection."]),
 "tr": dict(
   title="MechEar - tek mikrofonlu devreye alma",
   sub="SD0 veri hattında tek INMP441. Dizi kurulmadan önce pinmux, saatler, I2S biçimi ve kayıt yolu sınanır. Henüz kart üzerinde denenmedi.",
   module="INMP441 modülü", port="ses girişi", hdr="T3 Gemstone O1 - 40 pinli başlık (Raspberry Pi uyumlu dizilim)",
   even="çift", odd="tek", res="100 kΩ aşağı çekme",
   tbl=["Sinyal", "Başlık pini", "McASP0 işlevi", "İşlemci topu", "Kablo", "Bağlandığı yer"],
   goes={"+3V3": "Modülün VDD ucu", "GND": "Modülün GND ve L/R uçları", "SCK": "SCK (bit saati, 16 kHz'de 1,024 MHz)",
         "WS": "WS (kelime seçme, 16 kHz)", "SD0": "SD (seri veri, 32 bitlik dilimde 24 bit)"},
   notes_h="Notlar",
   notes=["1. L/R ucu GND'ye bağlanırsa mikrofon 0. dilime, yani 0. kanala düşer; 3,3 V'a bağlanırsa 1. kanal olur.",
          "2. I2S çerçevesi her zaman iki dilim taşır. İkincisi boş kalır; R1 o hattı sıfırda tutar.",
          "3. Overlay: hardware/overlays/...-mechear-mic-2ch.dts - dtc -@ ile derle, .dtbo'yu uEnv.txt'ye ekle.",
          "4. Ayar: configs/live_1mic.yaml iki kanal açar, 0. kanalı alır; yön kestirimi kapalı kalır.",
          "5. Deneme: python3 scripts/board_check.py record --config configs/live_1mic.yaml --seconds 10",
          "6. Kabloları 20 cm'den kısa tut. Kesişen çizgiler bağlı değildir; bağlantı nokta ile gösterilir."]),
}

W = 2.2          # wire width
def wire(ax, pts, net):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=NET[net], lw=W, solid_capstyle="round", solid_joinstyle="round", zorder=3)

def dot(ax, x, y, net):
    ax.add_patch(Circle((x, y), 0.055, fc=NET[net], ec=NET[net], zorder=5))

def tag(ax, x, y, net, fs=8.5):
    w, h = 0.30 + 0.095 * len(net), 0.28
    ax.add_patch(FancyBboxPatch((x, y - h / 2), w, h, boxstyle="round,pad=0,rounding_size=0.05",
                                fc="white", ec=NET[net], lw=1.4, zorder=4))
    ax.text(x + w / 2, y, net, ha="center", va="center", fontsize=fs, color=NET[net], fontweight="bold", zorder=5)

def draw(lang, out):
    t = T[lang]
    fig = plt.figure(figsize=(14.6, 8.4), dpi=150)
    fig.patch.set_facecolor("white")
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 17.3); ax.set_ylim(0, 9.8); ax.axis("off")

    ax.text(0.55, 9.35, t["title"], fontsize=17, fontweight="bold", color=INK, va="center")
    ax.text(0.55, 8.95, t["sub"], fontsize=9, color=MUT, va="center")

    # ---- module ----
    mx0, mx1, my0, my1 = 1.5, 4.3, 4.55, 7.45
    ax.add_patch(FancyBboxPatch((mx0, my0), mx1 - mx0, my1 - my0, boxstyle="round,pad=0,rounding_size=0.12",
                                fc="#EEF2F6", ec=INK, lw=1.6, zorder=2))
    ax.text(mx0, my1 + 0.22, t["module"], fontsize=10.5, fontweight="bold", color=INK, ha="left", va="center")
    ax.add_patch(Circle((mx0 + 0.72, my0 + 1.05), 0.3, fc="#CBD4DD", ec=INK, lw=1.2, zorder=3))
    ax.add_patch(Circle((mx0 + 0.72, my0 + 1.05), 0.11, fc=INK, ec=INK, zorder=4))
    ax.text(mx0 + 0.72, my0 + 0.52, t["port"], fontsize=8, color=MUT, ha="center", va="center")

    pads = [("VDD", 7.10), ("GND", 6.70), ("L/R", 6.30), ("SCK", 5.90), ("WS", 5.50), ("SD", 5.10)]
    for name, y in pads:
        ax.add_patch(Rectangle((mx1 - 0.30, y - 0.10), 0.30, 0.20, fc="#C9A227", ec=INK, lw=0.8, zorder=3))
        ax.text(mx1 - 0.42, y, name, fontsize=9.5, color=INK, ha="right", va="center", zorder=3)

    # ---- header ----
    hx0, hy_even, hy_odd, cw, ch = 7.70, 5.75, 5.15, 0.41, 0.40
    ax.add_patch(FancyBboxPatch((hx0 - 0.22, hy_odd - 0.30), 20 * cw + 0.44, 1.52,
                                boxstyle="round,pad=0,rounding_size=0.10", fc="#2B3440", ec="#2B3440", zorder=1))
    ax.text(hx0, 7.95, t["hdr"], fontsize=10, fontweight="bold", color=INK, va="center")
    used = {p: n for n, (p, _, _) in PINS.items()}
    def cell(pin):
        col = pin // 2 - 1 if pin % 2 == 0 else (pin - 1) // 2
        return hx0 + col * cw + cw / 2, (hy_even if pin % 2 == 0 else hy_odd) + ch / 2
    for pin in range(1, 41):
        cx, cy = cell(pin)
        net = used.get(pin)
        fc = NET[net] if net else "#E7ECF1"
        ax.add_patch(Rectangle((cx - cw / 2 + 0.035, cy - ch / 2 + 0.03), cw - 0.07, ch - 0.06,
                               fc=fc, ec="none", zorder=2))
        ax.text(cx, cy, str(pin), fontsize=7.6, color="white" if net else MUT,
                fontweight="bold" if net else "normal", ha="center", va="center", zorder=3)
    ax.text(hx0 + 20 * cw + 0.35, hy_even + ch / 2, t["even"], fontsize=8.5, color=MUT, va="center")
    ax.text(hx0 + 20 * cw + 0.35, hy_odd + ch / 2, t["odd"], fontsize=8.5, color=MUT, va="center")

    top_y, bot_y = hy_even + ch, hy_odd
    # GND: module GND pad and L/R both go up to the GND rail
    gx, gy = cell(6)
    wire(ax, [(mx1, 6.70), (4.80, 6.70), (4.80, 7.60), (11.30, 7.60)], "GND")
    wire(ax, [(gx, 7.60), (gx, top_y)], "GND")
    dot(ax, gx, 7.60, "GND")
    wire(ax, [(mx1, 6.30), (5.20, 6.30), (5.20, 7.60)], "GND")
    dot(ax, 5.20, 7.60, "GND")
    tag(ax, 5.45, 7.78, "GND")
    # SCK
    sx, sy = cell(12)
    wire(ax, [(mx1, 5.90), (5.60, 5.90), (5.60, 7.05), (sx, 7.05), (sx, top_y)], "SCK")
    tag(ax, 5.85, 7.23, "SCK")
    # SD0
    dx, dy = cell(38)
    wire(ax, [(mx1, 5.10), (6.00, 5.10), (6.00, 6.60), (dx, 6.60), (dx, top_y)], "SD0")
    tag(ax, 6.25, 6.78, "SD0")
    # R1 pull-down from the SD0 rail up to the GND rail
    rx = 11.00
    wire(ax, [(rx, 6.60), (rx, 6.90)], "SD0"); wire(ax, [(rx, 7.30), (rx, 7.60)], "GND")
    ax.add_patch(Rectangle((rx - 0.17, 6.90), 0.34, 0.40, fc="white", ec=INK, lw=1.3, zorder=4))
    dot(ax, rx, 6.60, "SD0"); dot(ax, rx, 7.60, "GND")
    ax.text(rx + 0.30, 7.18, "R1", fontsize=9, fontweight="bold", color=INK, va="center", zorder=5)
    ax.text(rx + 0.30, 6.97, t["res"], fontsize=8, color=MUT, va="center", zorder=5)
    # +3V3 goes around under the module
    px, py = cell(1)
    wire(ax, [(mx1, 7.10), (4.55, 7.10), (4.55, 8.35), (0.95, 8.35), (0.95, 4.40), (px, 4.40), (px, bot_y)], "+3V3")
    tag(ax, 0.14, 5.60, "+3V3")
    # WS
    wx, wy = cell(35)
    wire(ax, [(mx1, 5.50), (6.40, 5.50), (6.40, 4.05), (wx, 4.05), (wx, bot_y)], "WS")
    tag(ax, 6.65, 4.25, "WS")

    # ---- table ----
    cols = [0.55, 2.35, 3.95, 6.55, 8.45, 9.85]
    y0 = 3.70
    ax.add_patch(Rectangle((0.45, y0 - 0.33), 16.4, 0.46, fc="#EEF2F6", ec="none"))
    for x, h in zip(cols, t["tbl"]):
        ax.text(x, y0 - 0.10, h, fontsize=9.5, fontweight="bold", color=INK, va="center")
    for i, net in enumerate(["+3V3", "GND", "SCK", "WS", "SD0"]):
        pin, ball, func = PINS[net]
        y = y0 - 0.80 - i * 0.42
        ax.text(cols[0], y, net, fontsize=9.5, color=NET[net], fontweight="bold", va="center")
        ax.text(cols[1], y, str(pin), fontsize=9.5, color=INK, va="center")
        ax.text(cols[2], y, func, fontsize=9.5, color=INK, va="center", family="DejaVu Sans Mono")
        ax.text(cols[3], y, ball, fontsize=9.5, color=INK, va="center")
        ax.add_patch(Rectangle((cols[4], y - 0.07), 0.95, 0.14, fc=NET[net], ec="none"))
        ax.text(cols[5], y, t["goes"][net], fontsize=9.5, color=INK, va="center")
        ax.plot([0.45, 16.85], [y - 0.21, y - 0.21], color="#E3E8ED", lw=0.8)

    ax.text(0.55, 0.92, t["notes_h"], fontsize=10, fontweight="bold", color=INK, va="center")
    for i, n in enumerate(t["notes"]):
        cx = 0.55 if i < 3 else 8.90
        ax.text(cx, 0.68 - (i % 3) * 0.20, n, fontsize=8, color=MUT, va="center")

    os.makedirs(out, exist_ok=True)
    base = os.path.join(out, "mic_single_wiring" + ("_tr" if lang == "tr" else ""))
    fig.savefig(base + ".png", dpi=150, facecolor="white")
    fig.savefig(base + ".pdf", facecolor="white")
    plt.close(fig)
    return base + ".png"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=["en", "tr"], default="en")
    ap.add_argument("--out", default=os.path.dirname(os.path.abspath(__file__)))
    a = ap.parse_args()
    print(draw(a.lang, a.out))
