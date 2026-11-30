#!/usr/bin/env python3
"""Draw the MechEar microphone-array schematic and wiring diagram.

Usage:  python draw_diagrams.py [--lang en|tr] [--out DIR]
Requires: matplotlib, numpy
"""
import argparse, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch, Polygon, FancyArrowPatch

plt.rcParams["font.family"] = "DejaVu Sans"
INK, MUT, LINE = "#1F2933", "#52606D", "#9AA5B1"
NET = {"+3V3": "#C0392B", "GND": "#3B4651", "SCK": "#D9822B", "WS": "#8E5BD9",
       "SD0": "#2F9E62", "SD1": "#1F77B4", "SD2": "#C0398B", "SD3": "#8C6D1F"}
# signal -> (header pin, SoC ball, McASP0 function)
PINS = {"+3V3": (1, "-", "3.3 V"), "GND": (6, "-", "GND"), "SCK": (12, "D25", "MCASP0_ACLKX"),
        "WS": (35, "C26", "MCASP0_AFSX"), "SD0": (38, "F23", "MCASP0_AXR0"),
        "SD1": (40, "B25", "MCASP0_AXR1"), "SD2": (11, "A26", "MCASP0_AXR2"), "SD3": (36, "A25", "MCASP0_AXR3")}
MICS = [("M1", "SD0", 0), ("M2", "SD0", 1), ("M3", "SD1", 0), ("M4", "SD1", 1), ("M5", "SD2", 0), ("M6", "SD2", 1), ("M7", "SD3", 0), ("M8", "SD3", 1)]
SD = ("SD0", "SD1", "SD2", "SD3")
ORDER = ["+3V3", "GND", "SCK", "WS", *SD]

T = {
 "en": dict(
    sch_title="MechEar - 8-microphone I2S array", sch_sub="Schematic, rev B (2026-11-26). Not yet tested on hardware.",
    left="L/R = GND  ->  left slot", right="L/R = +3V3  ->  right slot", pair="pair", pulldown="pull-down",
    conn="J1 - T3 Gemstone O1, 40-pin header", pin="pin", notes_h="Notes",
    notes=["1. U1-U8: INMP441 breakout modules (I2S MEMS, bottom port). Supply 3.3 V, about 1.4 mA each.",
           "2. SCK and WS are common to all eight microphones, so all channels are sample-synchronous.",
           "3. Each SD line carries two microphones; the L/R strap selects the left or right I2S slot.",
           "4. R1-R4 (100 k) keep each SD line defined while both microphones are tri-stated.",
           "5. 100 nF decoupling per microphone is already on the breakout modules; add it for bare parts.",
           "6. The board is the I2S master: SCK = 64 x fs (1.024 MHz at 16 kHz). Keep wires under 20 cm."],
    wir_title="MechEar - wiring between microphone cylinder and 40-pin header",
    plate="Microphone cylinder (top view)", dia="cylinder Ø 110 mm, 45° spacing", fwd="0° (forward)",
    hdr="T3 Gemstone O1 - 40-pin header (Raspberry Pi compatible layout)", even="even", odd="odd",
    tbl=["Signal", "Header pin", "McASP0 function", "SoC ball", "Wire", "Goes to"],
    goes={"+3V3": "VDD of M1-M8; L/R of M2, M4, M6, M8", "GND": "GND of M1-M8; L/R of M1, M3, M5, M7", "SCK": "SCK of M1-M8",
          "WS": "WS of M1-M8", "SD0": "SD of M1 and M2", "SD1": "SD of M3 and M4", "SD2": "SD of M5 and M6", "SD3": "SD of M7 and M8"},
    lr0="L/R -> GND", lr1="L/R -> 3V3", cable="8-wire cable, under 20 cm"),
 "tr": dict(
    sch_title="MechEar - 8 mikrofonlu I2S dizisi", sch_sub="Devre şeması, rev B (2026-11-26). Henüz kart üzerinde denenmedi.",
    left="L/R = GND  ->  sol dilim", right="L/R = +3V3  ->  sağ dilim", pair="çifti", pulldown="aşağı çekme",
    conn="J1 - T3 Gemstone O1, 40 pinli başlık", pin="pin", notes_h="Notlar",
    notes=["1. U1-U8: INMP441 modülleri (I2S MEMS, alttan girişli). Besleme 3,3 V, her biri yaklaşık 1,4 mA.",
           "2. SCK ve WS sekiz mikrofona ortaktır; bu sayede tüm kanallar örnek düzeyinde eşzamanlıdır.",
           "3. Her SD hattı iki mikrofon taşır; L/R ucu mikrofonun sol ya da sağ I2S dilimini seçer.",
           "4. R1-R4 (100 k), iki mikrofon da hattı bıraktığında SD hattını tanımlı tutar.",
           "5. Mikrofon başına 100 nF dekuplaj modül üzerinde vardır; çıplak parça kullanılırsa eklenmelidir.",
           "6. Kart I2S yöneticisidir: SCK = 64 x fs (16 kHz'de 1,024 MHz). Kablolar 20 cm'den kısa tutulur."],
    wir_title="MechEar - mikrofon silindiri ile 40 pinli başlık arasındaki bağlantı",
    plate="Mikrofon silindiri (üstten)", dia="silindir Ø 110 mm, 45° aralık", fwd="0° (ileri)",
    hdr="T3 Gemstone O1 - 40 pinli başlık (Raspberry Pi uyumlu dizilim)", even="çift", odd="tek",
    tbl=["Sinyal", "Başlık pini", "McASP0 işlevi", "İşlemci topu", "Kablo", "Bağlandığı yer"],
    goes={"+3V3": "M1-M8 VDD; M2, M4, M6, M8 L/R", "GND": "M1-M8 GND; M1, M3, M5, M7 L/R", "SCK": "M1-M8 SCK",
          "WS": "M1-M8 WS", "SD0": "M1 ve M2 SD", "SD1": "M3 ve M4 SD", "SD2": "M5 ve M6 SD", "SD3": "M7 ve M8 SD"},
    lr0="L/R -> GND", lr1="L/R -> 3V3", cable="8 damarlı kablo, 20 cm'den kısa"),
}


def tag(ax, x, y, net, side="right", fs=8.2):
    """Net label flag. side = which way the flag points away from the wire end."""
    w, h, c = 0.3 + 0.085 * len(net), 0.26, NET[net]
    x0 = x if side == "right" else x - w
    ax.add_patch(FancyBboxPatch((x0, y - h / 2), w, h, boxstyle="round,pad=0.0,rounding_size=0.05", fc="white", ec=c, lw=1.4, zorder=4))
    ax.text(x0 + w / 2, y, net, ha="center", va="center", fontsize=fs, color=c, fontweight="bold", zorder=5)


def gnd(ax, x, y):
    ax.plot([x, x], [y, y - 0.14], color=NET["GND"], lw=1.4)
    for i, w in enumerate((0.2, 0.13, 0.06)):
        ax.plot([x - w / 2, x + w / 2], [y - 0.14 - i * 0.06] * 2, color=NET["GND"], lw=1.4)


def schematic(L, path):
    fig, ax = plt.subplots(figsize=(18.4, 8.6)); ax.set_xlim(0, 18.4); ax.set_ylim(0, 8.6); ax.axis("off")
    ax.add_patch(Rectangle((0.12, 0.12), 18.16, 8.36, fc="none", ec=INK, lw=1.4))
    ax.text(0.4, 8.12, L["sch_title"], fontsize=14, fontweight="bold", color=INK, va="center")
    ax.text(0.4, 7.78, L["sch_sub"], fontsize=9, color=MUT, va="center")
    bw, bh = 1.35, 1.5
    for j, net in enumerate(SD):
        cx = 1.22 + j * 3.4
        ax.add_patch(FancyBboxPatch((cx - 1.02, 2.25), 3.3, 5.2, boxstyle="round,pad=0.0,rounding_size=0.1", fc="#F7F9FB", ec=LINE, lw=0.9, ls=(0, (4, 3)), zorder=0))
        ax.text(cx + bw / 2, 7.25, f"{net} {L['pair']}", ha="center", fontsize=9, color=NET[net], fontweight="bold")
        for r in range(2):
            k = 2 * j + r; y0 = 5.35 - r * 2.3
            ax.add_patch(Rectangle((cx, y0), bw, bh, fc="#FFFDF4", ec=INK, lw=1.5, zorder=2))
            ax.text(cx + bw / 2, y0 + bh + 0.13, f"U{k+1}  ({MICS[k][0]})", ha="center", fontsize=9, fontweight="bold", color=INK)
            ax.text(cx + bw / 2, y0 + bh / 2 + 0.52, "INMP441", ha="center", va="center", fontsize=8.2, color=MUT)
            ys = [y0 + 1.12, y0 + 0.74, y0 + 0.36]
            for nm, y in zip(("VDD", "GND", "L/R"), ys):
                ax.plot([cx - 0.3, cx], [y, y], color=INK, lw=1.3); ax.text(cx + 0.07, y, nm, fontsize=7.8, va="center", color=INK)
            for nm, y in zip(("SCK", "WS", "SD"), ys):
                ax.plot([cx + bw, cx + bw + 0.3], [y, y], color=INK, lw=1.3); ax.text(cx + bw - 0.07, y, nm, fontsize=7.8, va="center", ha="right", color=INK)
            tag(ax, cx - 0.3, ys[0], "+3V3", "left"); tag(ax, cx - 0.3, ys[1], "GND", "left")
            tag(ax, cx - 0.3, ys[2], "GND" if r == 0 else "+3V3", "left")
            tag(ax, cx + bw + 0.3, ys[0], "SCK"); tag(ax, cx + bw + 0.3, ys[1], "WS"); tag(ax, cx + bw + 0.3, ys[2], net)
            ax.text(cx + bw / 2, y0 - 0.17, L["left"] if r == 0 else L["right"], ha="center", fontsize=7.4, color=MUT)
        # pull-down
        y = 1.55; x = cx - 0.1
        tag(ax, x, y, net, "left"); ax.plot([x, x + 0.35], [y, y], color=INK, lw=1.3)
        ax.add_patch(Rectangle((x + 0.35, y - 0.1), 0.7, 0.2, fc="white", ec=INK, lw=1.4, zorder=3))
        ax.plot([x + 1.05, x + 1.4], [y, y], color=INK, lw=1.3); gnd(ax, x + 1.4, y)
        ax.text(x + 0.7, y + 0.24, f"R{j+1}  100 k", ha="center", fontsize=8, color=INK)
        ax.text(x + 0.7, y - 0.3, L["pulldown"], ha="center", fontsize=7.2, color=MUT)
    # connector
    jx, jy, jw = 15.3, 3.95, 1.0
    order = ORDER
    jh = 0.42 * len(order) + 0.2
    ax.add_patch(Rectangle((jx, jy), jw, jh, fc="#EEF3F8", ec=INK, lw=1.5, zorder=2))
    ax.text(jx - 0.95, jy + jh + 0.42, L["conn"], fontsize=9, fontweight="bold", color=INK)
    for i, net in enumerate(order):
        y = jy + jh - 0.31 - i * 0.42; p, ball, fn = PINS[net]
        ax.plot([jx - 0.3, jx], [y, y], color=INK, lw=1.3); tag(ax, jx - 0.3, y, net, "left")
        ax.text(jx + 0.1, y, f"{L['pin']} {p}", fontsize=8.4, va="center", color=INK, fontweight="bold")
        ax.text(jx + jw + 0.12, y, fn + (f"  ({ball})" if ball != "-" else ""), fontsize=7.6, va="center", color=MUT)
    # notes
    ax.add_patch(Rectangle((14.2, 0.35), 3.95, 3.35, fc="white", ec=LINE, lw=0.9))
    ax.text(14.35, 3.48, L["notes_h"], fontsize=9, fontweight="bold", color=INK, va="center")
    import textwrap
    y = 3.2
    for n in L["notes"]:
        for ln in textwrap.wrap(n, 58, subsequent_indent="    "):
            ax.text(14.35, y, ln, fontsize=6.9, color=INK, va="center"); y -= 0.185
        y -= 0.07
    for ext in ("png", "pdf"):
        fig.savefig(f"{path}.{ext}", dpi=200, facecolor="white", bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)


def wiring(L, path):
    fig, ax = plt.subplots(figsize=(13.4, 8.2)); ax.set_xlim(0, 13.4); ax.set_ylim(0, 8.2); ax.axis("off")
    ax.text(0.3, 7.9, L["wir_title"], fontsize=13.5, fontweight="bold", color=INK, va="center")
    # plate
    mx, my, R = 2.45, 5.35, 1.25
    ax.add_patch(Circle((mx, my), R + 0.5, fc="#E9EDF2", ec="#7B8794", lw=1.4, zorder=1))
    ax.text(mx, my + R + 0.95, L["plate"], ha="center", fontsize=10, fontweight="bold", color=INK)
    ax.text(mx, my - R - 0.78, L["dia"], ha="center", fontsize=8.2, color=MUT)
    ax.text(mx, my - R - 1.02, "L: " + L["lr0"] + "    R: " + L["lr1"] + "    " + L["cable"], ha="center", fontsize=7.6, color=MUT)
    ax.add_patch(FancyArrowPatch((mx, my - 0.05), (mx, my + 0.42), arrowstyle="-|>", mutation_scale=10, lw=1, color=MUT, ls="--", zorder=2))
    ax.text(mx, my - 0.2, L["fwd"], ha="center", fontsize=7.4, color=MUT)
    for k, (name, net, lr) in enumerate(MICS):
        a = np.deg2rad(90 - 360.0 / len(MICS) * k); x, y = mx + R * np.cos(a), my + R * np.sin(a)
        ax.add_patch(Rectangle((x - 0.2, y - 0.2), 0.4, 0.4, fc="#5B3A8C", ec=NET[net], lw=3, zorder=3))
        ax.add_patch(Circle((x, y), 0.07, fc="#F5F1FA", ec="none", zorder=4))
        ix, iy = mx + (R - 0.5) * np.cos(a), my + (R - 0.5) * np.sin(a)
        ax.text(ix, iy, f"{name}·{'R' if lr else 'L'}", ha="center", va="center", fontsize=7.4, fontweight="bold", color=INK, zorder=4)
    # header map
    gx, cw, ch, ye, yo = 5.45, 0.37, 0.36, 5.6, 5.2
    ax.text(gx, 7.45, L["hdr"], fontsize=10, fontweight="bold", color=INK, va="center")
    used = {v[0]: k for k, v in PINS.items()}
    ax.add_patch(FancyBboxPatch((gx - 0.1, yo - 0.1), 20 * cw + 0.16, 2 * ch + 0.24, boxstyle="round,pad=0.0,rounding_size=0.06", fc="#0E1620", ec="#0B0F14", zorder=1.5))
    pos = {}
    for c in range(20):
        for y, n in ((yo, 2 * c + 1), (ye, 2 * c + 2)):
            net = used.get(n)
            ax.add_patch(Rectangle((gx + c * cw, y), cw - 0.05, ch - 0.05, fc=NET[net] if net else "#DDE3EA", ec="#0B0F14", lw=0.6, zorder=2))
            ax.text(gx + c * cw + (cw - 0.05) / 2, y + (ch - 0.05) / 2, str(n), fontsize=6.8, ha="center", va="center",
                    color="white" if net else "#6B7785", fontweight="bold" if net else "normal", zorder=3)
            if net: pos[net] = (gx + c * cw + (cw - 0.05) / 2, y + (ch - 0.05 if n % 2 == 0 else 0), n % 2 == 0)
    ax.text(gx + 20 * cw + 0.15, ye + 0.15, L["even"], fontsize=7.4, color=MUT, ha="left", va="center"); ax.text(gx + 20 * cw + 0.15, yo + 0.15, L["odd"], fontsize=7.4, color=MUT, ha="left", va="center")
    # wires: plate connector -> tracks -> pins
    px = mx + R + 0.5
    ax.add_patch(Rectangle((px - 0.06, my - 0.5), 0.22, 1.0, fc="#0E1620", ec="#0B0F14", zorder=3))
    # routing chosen so that no two wires overlap or cross: (track height, bend x offset), listed top to bottom
    route = [("SD1", 7.05, 0.40), ("SD0", 6.86, 0.50), ("SD3", 6.67, 0.60), ("SCK", 6.48, 0.70), ("GND", 6.29, 0.80),
             ("+3V3", 4.86, 0.70), ("SD2", 4.64, 0.58), ("WS", 4.42, 0.46)]
    for i, (net, ty, dx) in enumerate(route):
        x, y, even = pos[net]; sy = my + 0.4 - i * 0.114; kx = px + dx
        ax.plot([px + 0.16, kx, kx, x, x], [sy, sy, ty, ty, y], color=NET[net], lw=2.1, zorder=2.5, solid_joinstyle="round")
        far = x > gx + 15 * cw
        ax.text(x + (-0.12 if far else 0.12), ty + (0.13 if even else -0.13), net, fontsize=7.6, color=NET[net], ha="right" if far else "left", va="center", fontweight="bold")
    # table
    cols = [0.3, 1.7, 3.2, 5.7, 7.2, 8.6]; y0 = 2.7
    ax.add_patch(Rectangle((0.2, y0 - 0.18), 13.0, 0.36, fc="#E8EEF4", ec="none"))
    for cx, h in zip(cols, L["tbl"]): ax.text(cx, y0, h, fontsize=8.8, fontweight="bold", color=INK, va="center")
    for i, net in enumerate(ORDER):
        y = y0 - 0.3 * (i + 1); p, ball, fn = PINS[net]
        ax.plot([0.2, 13.2], [y - 0.15] * 2, color="#DDE3EA", lw=0.7)
        ax.text(cols[0], y, net, fontsize=8.6, fontweight="bold", color=NET[net], va="center"); ax.text(cols[1], y, str(p), fontsize=8.6, color=INK, va="center")
        ax.text(cols[2], y, fn, fontsize=8.4, color=INK, va="center", family="DejaVu Sans Mono"); ax.text(cols[3], y, ball, fontsize=8.4, color=INK, va="center")
        ax.add_patch(Rectangle((cols[4], y - 0.07), 0.9, 0.14, fc=NET[net], ec="none")); ax.text(cols[5], y, L["goes"][net], fontsize=8.4, color=INK, va="center")
    for ext in ("png", "pdf"):
        fig.savefig(f"{path}.{ext}", dpi=200, facecolor="white", bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--lang", default="en", choices=["en", "tr"]); ap.add_argument("--out", default=os.path.dirname(os.path.abspath(__file__)))
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    schematic(T[a.lang], os.path.join(a.out, "mic_array_schematic")); wiring(T[a.lang], os.path.join(a.out, "wiring_diagram"))
    print("written to", a.out)
