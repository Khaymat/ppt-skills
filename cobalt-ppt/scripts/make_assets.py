#!/usr/bin/env python3
"""Generate the bundled assets: flat blue illustrations and flow diagrams. No downloads, no stock photos.

    python scripts/make_assets.py              # everything into assets/
    python scripts/make_assets.py --only flows

Illustrations (assets/illus/*.png, 1200x1200) are meant for the diamond frames. Flow diagrams
(assets/flows/*.png, wide, transparent) are meant for the `figure` layout. Every drawing uses only the
theme colours, so it matches the deck. Text inside flows is Indonesian, matching the sempro use case;
change the strings below to translate them.
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import (Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle,  # noqa: E402
                                Wedge, Ellipse, Arc)

NAVY, ROYAL, INK, LIGHT, PALE, WHITE = "#151487", "#3533CD", "#0B0A3A", "#8F8DE8", "#E6E6FA", "#FFFFFF"
SKY = "#C9C8F4"
FONT = "DejaVu Sans"
ROOT = Path(__file__).resolve().parent.parent / "assets"
rng = np.random.default_rng(7)


# --------------------------------------------------------------------------- helpers
def canvas(w=6, h=6, bg=True):
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w * 100)
    ax.set_ylim(0, h * 100)
    ax.set_aspect("equal")
    ax.axis("off")
    if bg:
        grad = np.linspace(0, 1, 256).reshape(-1, 1)
        from matplotlib.colors import LinearSegmentedColormap
        cm = LinearSegmentedColormap.from_list("bg", [PALE, "#B7B5F0"])
        ax.imshow(grad, extent=(0, w * 100, 0, h * 100), cmap=cm, aspect="auto", zorder=0, origin="lower")
        for _ in range(9):                                   # soft floating diamonds
            cx, cy, s = rng.uniform(0, w * 100), rng.uniform(0, h * 100), rng.uniform(20, 70)
            ax.add_patch(Polygon([(cx, cy + s), (cx + s, cy), (cx, cy - s), (cx - s, cy)], color=WHITE,
                                 alpha=0.25, zorder=1, lw=0))
    return fig, ax


def save(fig, path: Path, transparent=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200, transparent=transparent)
    plt.close(fig)
    print("  ", path.relative_to(ROOT.parent))


def rbox(ax, x, y, w, h, fc=ROYAL, ec="none", r=14, z=3, lw=0, alpha=1.0):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw,
                                zorder=z, alpha=alpha))


def arrow(ax, p, q, color=NAVY, lw=3, z=4, style="-|>", rad=0.0, ms=22):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=ms, color=color, lw=lw, zorder=z,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0))


def txt(ax, x, y, s, size=14, color=WHITE, weight="bold", ha="center", va="center", z=6, **kw):
    ax.text(x, y, s, fontsize=size, color=color, fontweight=weight, ha=ha, va=va, zorder=z, family=FONT,
            linespacing=1.25, **kw)


def node(ax, x, y, w, h, title, body="", fc=ROYAL, tsize=15, bsize=11.5, head=None):
    """A flow box: gradient-like head band plus body text."""
    rbox(ax, x + 5, y - 6, w, h, fc="#00000022", z=2)                     # soft shadow
    rbox(ax, x, y, w, h, fc=WHITE, ec=fc, lw=2.4, z=3)
    hh = head or (46 if body else h)
    rbox(ax, x, y + h - hh, w, hh, fc=fc, z=4)
    if body:
        ax.add_patch(Rectangle((x, y + h - hh), w, 14, fc=fc, ec="none", zorder=4))
        txt(ax, x + w / 2, y + h - hh / 2, title, tsize)
        txt(ax, x + w / 2, y + (h - hh) / 2, body, bsize, color=INK, weight="normal")
    else:
        txt(ax, x + w / 2, y + h / 2, title, tsize)


def diamond(ax, cx, cy, s, fc, z=3, alpha=1.0):
    ax.add_patch(Polygon([(cx, cy + s), (cx + s, cy), (cx, cy - s), (cx - s, cy)], fc=fc, ec="none", zorder=z,
                         alpha=alpha))


def tree(ax, x, y, s=1.0, fc=NAVY, z=5):
    ax.add_patch(Rectangle((x - 6 * s, y), 12 * s, 40 * s, fc="#4B3B8F", zorder=z))
    for k, (dy, w) in enumerate([(30, 70), (62, 56), (92, 40)]):
        ax.add_patch(Polygon([(x - w * s, y + dy * s), (x + w * s, y + dy * s), (x, y + (dy + 55) * s)],
                             fc=[fc, ROYAL, LIGHT][k], zorder=z + 1))


# --------------------------------------------------------------------------- illustrations
def il_water(ax):
    for i, c in enumerate([LIGHT, ROYAL, NAVY]):
        xs = np.linspace(0, 600, 300)
        ys = 150 - i * 45 + 18 * np.sin(xs / 45 + i)
        ax.fill_between(xs, 0, ys, color=c, zorder=3 + i)
    ax.add_patch(Polygon([(300, 520), (215, 340), (385, 340)], fc=ROYAL, zorder=6, lw=0))
    ax.add_patch(Circle((300, 300), 88, fc=ROYAL, zorder=6))
    ax.add_patch(Ellipse((265, 320), 26, 52, angle=25, fc=WHITE, alpha=0.6, zorder=7))
    txt(ax, 300, 290, "H₂O", 30)


def il_sensor(ax):
    ax.add_patch(Circle((300, 320), 190, fc=WHITE, ec=NAVY, lw=10, zorder=3))
    for k in range(11):
        a = math.radians(210 - k * 24)
        r1, r2 = 150, 175
        ax.plot([300 + r1 * math.cos(a), 300 + r2 * math.cos(a)], [320 + r1 * math.sin(a), 320 + r2 * math.sin(a)],
                color=NAVY, lw=5, zorder=4)
    ax.add_patch(Wedge((300, 320), 140, -30, 60, width=22, fc=ROYAL, zorder=4))
    ax.add_patch(Wedge((300, 320), 140, 60, 210, width=22, fc=SKY, zorder=4))
    a = math.radians(35)
    ax.plot([300, 300 + 125 * math.cos(a)], [320, 320 + 125 * math.sin(a)], color=INK, lw=9, zorder=5,
            solid_capstyle="round")
    ax.add_patch(Circle((300, 320), 20, fc=INK, zorder=6))
    rbox(ax, 215, 170, 170, 60, fc=NAVY, z=5)
    txt(ax, 300, 200, "DATA", 20)


def il_forest(ax):
    ax.add_patch(Ellipse((300, 120), 560, 120, fc=SKY, zorder=2))
    for x, y, s in [(130, 140, 1.1), (470, 140, 1.1), (300, 120, 1.5), (210, 200, 0.8), (390, 200, 0.8)]:
        tree(ax, x, y, s, z=4 if s < 1 else 6)


def il_network(ax):
    pts = rng.uniform(90, 510, (14, 2))
    for i in range(len(pts)):
        d = np.linalg.norm(pts - pts[i], axis=1)
        for j in np.argsort(d)[1:4]:
            ax.plot(*zip(pts[i], pts[j]), color=NAVY, lw=2.5, alpha=0.6, zorder=3)
    for k, (x, y) in enumerate(pts):
        ax.add_patch(Circle((x, y), 22 if k % 3 else 32, fc=[ROYAL, NAVY, LIGHT][k % 3], ec=WHITE, lw=4, zorder=4))


def il_dataset(ax):
    for k in range(3):
        y = 150 + k * 95
        ax.add_patch(Rectangle((110, y), 200, 95, fc=[NAVY, ROYAL, LIGHT][k], zorder=3))
        ax.add_patch(Ellipse((210, y + 95), 200, 60, fc=[ROYAL, LIGHT, SKY][k], ec=WHITE, lw=3, zorder=4))
    ax.add_patch(Ellipse((210, 150), 200, 60, fc=NAVY, zorder=2))
    rbox(ax, 340, 160, 190, 280, fc=WHITE, ec=NAVY, lw=4, z=3, r=10)
    for r in range(7):
        for c in range(3):
            ax.add_patch(Rectangle((358 + c * 56, 395 - r * 34), 46, 22, fc=NAVY if r == 0 else SKY, zorder=4))


def il_chart(ax):
    rbox(ax, 90, 110, 420, 360, fc=WHITE, z=3, r=18)
    for i, h in enumerate([90, 150, 120, 210, 260]):
        ax.add_patch(Rectangle((130 + i * 74, 150), 50, h, fc=[SKY, LIGHT, LIGHT, ROYAL, NAVY][i], zorder=4))
    xs = [155 + i * 74 for i in range(5)]
    ys = [280, 330, 310, 390, 440]
    ax.plot(xs, ys, color=INK, lw=4, marker="o", ms=11, zorder=5)
    arrow(ax, (440, 440), (500, 490), INK, 4, 5)


def il_magnifier(ax):
    rbox(ax, 110, 140, 300, 340, fc=WHITE, z=3)
    for k in range(6):
        ax.add_patch(Rectangle((140, 430 - k * 45), [220, 180, 240, 160, 200, 120][k], 16, fc=SKY, zorder=4))
    ax.add_patch(Circle((370, 280), 110, fc="#FFFFFF66", ec=NAVY, lw=22, zorder=5))
    ax.plot([450, 540], [200, 110], color=NAVY, lw=34, solid_capstyle="round", zorder=5)


def il_gear(ax):
    for (cx, cy, r, n, c) in [(250, 330, 140, 10, NAVY), (430, 190, 90, 8, ROYAL)]:
        pts = []
        for k in range(n * 2):
            a = math.pi * k / n
            rr = r if k % 2 == 0 else r * 0.8
            for da in (-0.13, 0.13):
                pts.append((cx + rr * math.cos(a + da), cy + rr * math.sin(a + da)))
        ax.add_patch(Polygon(pts, fc=c, zorder=4))
        ax.add_patch(Circle((cx, cy), r * 0.33, fc=PALE, zorder=5))


def il_books(ax):
    for k, (w, c) in enumerate([(320, NAVY), (300, ROYAL), (340, LIGHT)]):
        rbox(ax, 300 - w / 2, 130 + k * 70, w, 62, fc=c, z=3 + k, r=6)
        ax.add_patch(Rectangle((300 + w / 2 - 40, 140 + k * 70), 30, 42, fc=WHITE, alpha=0.7, zorder=4 + k))
    ax.add_patch(Polygon([(230, 380), (300, 470), (300, 380)], fc=NAVY, zorder=7))
    ax.add_patch(Polygon([(370, 380), (300, 470), (300, 380)], fc=ROYAL, zorder=7))


def il_target(ax):
    for r, c in [(200, NAVY), (150, WHITE), (105, ROYAL), (60, WHITE), (25, NAVY)]:
        ax.add_patch(Circle((290, 300), r, fc=c, zorder=3))
    arrow(ax, (520, 520), (300, 310), INK, 8, 6, ms=40)


def il_bulb(ax):
    ax.add_patch(Circle((300, 360), 140, fc="#FFFFFF", ec=NAVY, lw=8, zorder=3))
    ax.add_patch(Circle((300, 360), 105, fc=SKY, zorder=4))
    rbox(ax, 240, 140, 120, 90, fc=NAVY, z=4, r=12)
    for k in range(3):
        ax.add_patch(Rectangle((240, 160 + k * 24), 120, 8, fc=WHITE, zorder=5))
    for k in range(8):
        a = math.radians(k * 45)
        ax.plot([300 + 175 * math.cos(a), 300 + 215 * math.cos(a)], [360 + 175 * math.sin(a), 360 + 215 * math.sin(a)],
                color=ROYAL, lw=9, solid_capstyle="round", zorder=3)
    tree(ax, 300, 300, 0.6, z=6)


def il_laptop(ax):
    rbox(ax, 110, 220, 380, 250, fc=NAVY, z=3, r=16)
    rbox(ax, 130, 240, 340, 210, fc=WHITE, z=4, r=6)
    ax.add_patch(Polygon([(70, 200), (530, 200), (500, 170), (100, 170)], fc=ROYAL, zorder=4))
    for k, t in enumerate(["Data", "Model", "Prediksi", "Fitur"]):
        ax.add_patch(Rectangle((140 + k * 82, 420), 76, 20, fc=ROYAL if k == 2 else SKY, zorder=5))
    xs = np.linspace(150, 450, 30)
    ax.plot(xs, 320 + 40 * np.sin(xs / 35), color=ROYAL, lw=3, zorder=5)
    ax.plot(xs, 310 + 34 * np.sin(xs / 35 + 0.3), color=NAVY, lw=2, ls="--", zorder=5)


def il_flask(ax):
    ax.add_patch(Polygon([(260, 470), (340, 470), (340, 360), (450, 140), (150, 140), (260, 360)], fc=WHITE,
                         ec=NAVY, lw=8, zorder=3))
    ax.add_patch(Polygon([(205, 250), (395, 250), (450, 140), (150, 140)], fc=ROYAL, zorder=4))
    for x, y, r in [(260, 200, 14), (330, 220, 10), (300, 290, 12), (285, 340, 8)]:
        ax.add_patch(Circle((x, y), r, fc=WHITE, alpha=0.8, zorder=5))
    rbox(ax, 245, 465, 110, 26, fc=NAVY, z=5, r=6)


def il_plant(ax):
    """Water treatment plant: tanks, pipes and a flow."""
    ax.add_patch(Rectangle((0, 0), 600, 120, fc=SKY, zorder=2))
    for k, (x, h) in enumerate([(70, 160), (230, 200), (390, 150)]):
        rbox(ax, x, 120, 130, h, fc=[NAVY, ROYAL, LIGHT][k], z=4, r=10)
        ax.add_patch(Ellipse((x + 65, 120 + h), 130, 30, fc=[ROYAL, LIGHT, SKY][k], zorder=5))
    for x in (200, 360):
        ax.add_patch(Rectangle((x, 180), 30, 18, fc=INK, zorder=5))
    xs = np.linspace(20, 580, 200)
    ax.fill_between(xs, 40, 70 + 8 * np.sin(xs / 25), color=ROYAL, zorder=3)
    ax.add_patch(Polygon([(480, 430), (455, 380), (505, 380)], fc=ROYAL, zorder=5))
    ax.add_patch(Circle((480, 370), 26, fc=ROYAL, zorder=5))


def il_thermo(ax):
    rbox(ax, 255, 200, 90, 290, fc=WHITE, ec=NAVY, lw=8, z=3, r=45)
    ax.add_patch(Circle((300, 170), 75, fc=ROYAL, ec=NAVY, lw=8, zorder=4))
    ax.add_patch(Rectangle((282, 170), 36, 230, fc=ROYAL, zorder=5))
    for k in range(6):
        ax.plot([355, 385], [250 + k * 40, 250 + k * 40], color=NAVY, lw=5, zorder=4)
    txt(ax, 460, 400, "°C", 44, color=NAVY)


def il_cap(ax):
    diamond(ax, 300, 360, 220, NAVY, z=4)
    ax.add_patch(Polygon([(80, 360), (300, 300), (520, 360), (300, 420)], fc=NAVY, zorder=4))
    ax.add_patch(Polygon([(170, 330), (430, 330), (430, 220), (300, 180), (170, 220)], fc=ROYAL, zorder=3))
    ax.plot([470, 470], [350, 220], color=LIGHT, lw=7, zorder=5)
    ax.add_patch(Circle((470, 210), 18, fc=LIGHT, zorder=5))


def il_calendar(ax):
    rbox(ax, 110, 120, 380, 340, fc=WHITE, ec=NAVY, lw=6, z=3)
    rbox(ax, 110, 390, 380, 70, fc=NAVY, z=4)
    for r in range(4):
        for c in range(5):
            on = (r, c) in [(1, 2), (2, 4), (3, 1)]
            ax.add_patch(Rectangle((140 + c * 68, 320 - r * 62), 48, 40, fc=ROYAL if on else SKY, zorder=4))
    for x in (190, 410):
        rbox(ax, x - 10, 440, 20, 60, fc=ROYAL, z=5, r=8)


def il_presenter(ax):
    rbox(ax, 210, 230, 340, 240, fc=WHITE, ec=NAVY, lw=6, z=3)
    for i, h in enumerate([60, 100, 80, 140]):
        ax.add_patch(Rectangle((250 + i * 70, 270), 44, h, fc=[SKY, LIGHT, ROYAL, NAVY][i], zorder=4))
    ax.add_patch(Circle((130, 360), 45, fc=NAVY, zorder=4))
    ax.add_patch(Polygon([(70, 120), (190, 120), (180, 300), (80, 300)], fc=ROYAL, zorder=4))
    ax.plot([180, 260], [270, 330], color=NAVY, lw=8, solid_capstyle="round", zorder=5)


def il_question(ax):
    rbox(ax, 90, 200, 300, 220, fc=NAVY, z=3, r=40)
    ax.add_patch(Polygon([(140, 210), (130, 140), (210, 205)], fc=NAVY, zorder=3))
    txt(ax, 240, 315, "?", 90)
    rbox(ax, 300, 120, 220, 160, fc=ROYAL, z=4, r=34)
    ax.add_patch(Polygon([(470, 130), (500, 70), (420, 128)], fc=ROYAL, zorder=4))
    txt(ax, 410, 200, "!", 66)


def il_shield(ax):
    ax.add_patch(Polygon([(300, 500), (480, 430), (460, 230), (300, 100), (140, 230), (120, 430)], fc=NAVY, zorder=3))
    ax.add_patch(Polygon([(300, 460), (440, 405), (425, 245), (300, 140)], fc=ROYAL, zorder=4))
    ax.plot([215, 280, 400], [300, 240, 370], color=WHITE, lw=22, solid_capstyle="round",
            solid_joinstyle="round", zorder=5)


ILLUS = {k[3:]: v for k, v in globals().items() if k.startswith("il_")}


# --------------------------------------------------------------------------- flows
def fl_research_flow():
    fig, ax = canvas(13, 4.6, bg=False)
    steps = [("Identifikasi\nMasalah", "studi pustaka,\nresearch gap"), ("Pengumpulan\nData", "dataset publik\natau primer"),
             ("Pra-\npemrosesan", "cleaning,\nsplit data"), ("Pemodelan", "model ML\n+ tuning"),
             ("Evaluasi", "metrik dan\nanalisis"), ("Implementasi", "aplikasi atau\ndashboard")]
    w, gap = 180, 32
    x0 = (1300 - (len(steps) * w + (len(steps) - 1) * gap)) / 2
    for i, (t, b) in enumerate(steps):
        x = x0 + i * (w + gap)
        node(ax, x, 90, w, 300, t, b, fc=[NAVY, ROYAL][i % 2], tsize=14, bsize=12, head=96)
        diamond(ax, x + w / 2, 400, 26, INK, z=7)
        txt(ax, x + w / 2, 400, str(i + 1), 14, z=8)
        if i < len(steps) - 1:
            arrow(ax, (x + w + 4, 240), (x + w + gap - 4, 240))
    return fig


def fl_crisp_dm():
    fig, ax = canvas(9, 7, bg=False)
    cx, cy, R = 450, 350, 250
    names = ["Pemahaman\nMasalah", "Pemahaman\nData", "Persiapan\nData", "Pemodelan", "Evaluasi", "Deployment"]
    for k, n in enumerate(names):
        a = math.radians(90 - k * 60)
        x, y = cx + R * math.cos(a), cy + R * math.sin(a)
        ax.add_patch(Circle((x, y), 82, fc=[NAVY, ROYAL][k % 2], ec=WHITE, lw=5, zorder=4))
        txt(ax, x, y, n, 12.5)
        a2 = math.radians(90 - (k + 1) * 60)
        p = (cx + R * math.cos(a - 0.36), cy + R * math.sin(a - 0.36))
        q = (cx + R * math.cos(a2 + 0.36), cy + R * math.sin(a2 + 0.36))
        arrow(ax, p, q, LIGHT, 4, 3, rad=-0.25)
    ax.add_patch(Circle((cx, cy), 95, fc=PALE, ec=NAVY, lw=3, zorder=3))
    txt(ax, cx, cy, "DATA", 22, color=NAVY)
    return fig


def fl_preprocessing():
    fig, ax = canvas(13, 4.2, bg=False)
    steps = [("Data Mentah", "n × p\nada missing\n& outlier"), ("Imputasi", "median atau\nmodus"),
             ("Clipping IQR", "Q1 − 1,5·IQR\nQ3 + 1,5·IQR"), ("Split Data", "80% latih\n20% uji"),
             ("Data Siap", "X_train, X_test\ny_train, y_test")]
    w, gap = 210, 50
    x0 = (1300 - (5 * w + 4 * gap)) / 2
    for i, (t, b) in enumerate(steps):
        x = x0 + i * (w + gap)
        node(ax, x, 70, w, 280, t, b, fc=INK if i in (0, 4) else ROYAL, tsize=15, bsize=13, head=60)
        if i < 4:
            arrow(ax, (x + w + 6, 210), (x + w + gap - 6, 210))
    return fig


def fl_rf_bagging():
    fig, ax = canvas(13, 6, bg=False)
    rbox(ax, 40, 230, 190, 140, fc=INK)
    txt(ax, 135, 300, "Data latih\nN baris", 15)
    ys = [470, 330, 190, 50]
    labels = ["Sampel bootstrap 1", "Sampel bootstrap 2", "Sampel bootstrap 3", "Sampel bootstrap B"]
    for k, y in enumerate(ys):
        rbox(ax, 330, y + 10, 200, 70, fc=LIGHT if k < 3 else SKY)
        txt(ax, 430, y + 45, labels[k], 12.5, color=INK)
        arrow(ax, (232, 300), (326, y + 45), NAVY, 2.5)
        tx = 640
        ax.plot([tx, tx - 45], [y + 75, y + 30], color=NAVY, lw=3, zorder=4)
        ax.plot([tx, tx + 45], [y + 75, y + 30], color=NAVY, lw=3, zorder=4)
        ax.plot([tx - 45, tx - 70], [y + 30, y - 5], color=NAVY, lw=3, zorder=4)
        ax.plot([tx - 45, tx - 20], [y + 30, y - 5], color=NAVY, lw=3, zorder=4)
        for (px, py, c) in [(tx, y + 75, NAVY), (tx - 45, y + 30, ROYAL), (tx + 45, y + 30, LIGHT),
                            (tx - 70, y - 5, LIGHT), (tx - 20, y - 5, LIGHT)]:
            ax.add_patch(Circle((px, py), 14, fc=c, ec=WHITE, lw=2, zorder=5))
        txt(ax, tx + 105, y + 40, f"Pohon {k + 1 if k < 3 else 'B'}\nŷ{k + 1 if k < 3 else 'B'}(x)", 12.5,
            color=NAVY, ha="left")
        arrow(ax, (535, y + 45), (590, y + 45), NAVY, 2.5)
        arrow(ax, (850, y + 40), (950, 300), NAVY, 2.5)
    txt(ax, 640, 145, "⋮", 26, color=NAVY)
    rbox(ax, 955, 220, 300, 160, fc=ROYAL)
    txt(ax, 1105, 330, "Rata-rata", 17)
    txt(ax, 1105, 270, r"$\hat{y}(x)=\frac{1}{B}\sum_b \hat{y}_b(x)$", 17)
    txt(ax, 640, 575, "Tiap split hanya melihat subset fitur acak (max_features)", 13, color=INK, weight="normal")
    return fig


def fl_decision_tree():
    fig, ax = canvas(11, 6, bg=False)

    def nd(x, y, t, leaf=False):
        rbox(ax, x - 105, y - 34, 210, 68, fc=LIGHT if leaf else ROYAL, r=18)
        txt(ax, x, y, t, 13, color=INK if leaf else WHITE)

    nd(550, 520, "Fitur A ≤ 4,2 ?")
    nd(300, 360, "Fitur B ≤ 1,5 ?")
    nd(800, 360, "Fitur C ≤ 7,0 ?")
    for x, t in [(160, "ŷ ≈ 12"), (420, "ŷ ≈ 18"), (680, "ŷ ≈ 25"), (940, "ŷ ≈ 31")]:
        nd(x, 170, t, leaf=True)
    for (a, b, lab) in [((550, 486), (300, 394), "ya"), ((550, 486), (800, 394), "tidak"),
                        ((300, 326), (160, 204), "ya"), ((300, 326), (420, 204), "tidak"),
                        ((800, 326), (680, 204), "ya"), ((800, 326), (940, 204), "tidak")]:
        arrow(ax, a, b, NAVY, 2.5)
        txt(ax, (a[0] + b[0]) / 2 + (-22 if b[0] < a[0] else 22), (a[1] + b[1]) / 2, lab, 11.5, color=NAVY)
    txt(ax, 550, 60, "Contoh ilustratif satu pohon regresi (angka karangan)", 12, color=INK,
        weight="normal")
    return fig


def fl_gridsearch_cv():
    fig, ax = canvas(13, 6, bg=False)
    txt(ax, 250, 560, "Grid hiperparameter (24 kombinasi)", 15, color=NAVY)
    ne, md = ["100", "200", "300"], ["None", "10", "20", "30"]
    for i, a in enumerate(ne):
        txt(ax, 70, 470 - i * 100, f"n_est\n{a}", 11.5, color=NAVY)
        for j, b in enumerate(md):
            best = (i, j) == (1, 2)
            rbox(ax, 120 + j * 92, 430 - i * 100, 82, 80, fc=ROYAL if best else SKY, r=10)
            txt(ax, 161 + j * 92, 470 - i * 100, "★" if best else "", 20)
    for j, b in enumerate(md):
        txt(ax, 161 + j * 92, 140, f"depth\n{b}", 11.5, color=NAVY)
    txt(ax, 250, 70, "× min_samples_split {2, 5}", 13, color=INK, weight="normal")
    arrow(ax, (520, 330), (610, 330), NAVY, 3)
    txt(ax, 930, 560, "Validasi silang 5-fold per kombinasi", 15, color=NAVY)
    for f in range(5):
        y = 460 - f * 78
        for k in range(5):
            rbox(ax, 650 + k * 110, y, 100, 56, fc=ROYAL if k == f else LIGHT, r=8)
            txt(ax, 700 + k * 110, y + 28, "uji" if k == f else "latih", 12, color=WHITE if k == f else INK)
        txt(ax, 1225, y + 28, f"RMSE{f + 1}", 12, color=NAVY)
    txt(ax, 930, 50, "skor = rata-rata RMSE 5 fold → pilih kombinasi terkecil", 13, color=INK, weight="normal")
    return fig


def fl_kfold():
    fig, ax = canvas(12, 4.4, bg=False)
    for f in range(5):
        y = 350 - f * 66
        txt(ax, 80, y + 24, f"Fold {f + 1}", 13, color=NAVY)
        for k in range(5):
            rbox(ax, 150 + k * 190, y, 180, 50, fc=ROYAL if k == f else SKY, r=8)
            txt(ax, 240 + k * 190, y + 25, "validasi" if k == f else "latih", 12.5, color=WHITE if k == f else INK)
    return fig


def fl_train_test_split():
    fig, ax = canvas(12, 3.2, bg=False)
    rbox(ax, 60, 140, 864, 100, fc=ROYAL)
    rbox(ax, 940, 140, 216, 100, fc=INK)
    txt(ax, 492, 190, "Data latih  80%", 17)
    txt(ax, 1048, 190, "Uji 20%", 16)
    txt(ax, 600, 60, "random_state = 42, uji tidak pernah dipakai saat tuning", 13, color=INK, weight="normal")
    return fig


def fl_model_io():
    fig, ax = canvas(13, 5.4, bg=False)
    feats = ["Fitur 1", "Fitur 2", "Fitur 3", "Fitur 4", "Fitur 5", "Fitur 6"]
    for k, f in enumerate(feats):
        y = 460 - k * 78
        rbox(ax, 60, y, 190, 58, fc=[NAVY, ROYAL][k % 2], r=12)
        txt(ax, 155, y + 29, f, 14)
        arrow(ax, (254, y + 29), (470, 270), LIGHT, 2.2)
    diamond(ax, 600, 270, 140, NAVY, z=4)
    diamond(ax, 600, 270, 112, ROYAL, z=5)
    txt(ax, 600, 285, "Model\nML", 17)
    arrow(ax, (744, 270), (880, 270), NAVY, 4)
    rbox(ax, 885, 190, 340, 160, fc=INK)
    txt(ax, 1055, 300, "Prediksi target", 15)
    txt(ax, 1055, 240, "regresi atau kelas", 14, weight="normal")
    txt(ax, 640, 40, "Model memetakan fitur masukan ke nilai target", 13, color=INK, weight="normal")
    return fig


def fl_data_collection():
    fig, ax = canvas(13, 5, bg=False)
    node(ax, 40, 120, 300, 300, "Sumber Data", "dataset publik,\nsurvei, sensor,\natau log sistem", INK,
         15, 13, 70)
    node(ax, 450, 120, 360, 300, "Integrasi", "gabungkan sumber\nseragamkan format\nberi label",
         ROYAL, 15, 13, 70)
    node(ax, 920, 120, 340, 300, "Dataset Final", "n baris\np fitur\n1 target", NAVY, 15, 13, 70)
    arrow(ax, (345, 270), (445, 270))
    arrow(ax, (815, 270), (915, 270))
    return fig


def fl_evaluation():
    fig, ax = canvas(13, 4.4, bg=False)
    items = [("RMSE", "akar rata-rata\nkuadrat galat"), ("MAE", "rata-rata\ngalat absolut"),
             ("R²", "porsi variasi\nyang dijelaskan\nmodel"), ("Feature\nImportance", "MDI dan\npermutation\nimportance")]
    w, gap = 270, 40
    x0 = (1300 - (4 * w + 3 * gap)) / 2
    for i, (t, b) in enumerate(items):
        x = x0 + i * (w + gap)
        diamond(ax, x + w / 2, 330, 70, [NAVY, ROYAL][i % 2], z=5)
        txt(ax, x + w / 2, 330, t, 15 if "\n" not in t else 12)
        rbox(ax, x, 40, w, 210, fc=PALE, ec=ROYAL, lw=2)
        txt(ax, x + w / 2, 145, b, 13.5, color=INK, weight="normal")
    return fig


def fl_prototype_arch():
    fig, ax = canvas(13, 5.6, bg=False)
    rbox(ax, 40, 200, 230, 160, fc=INK)
    txt(ax, 155, 280, "model.joblib\n+ scaler", 15)
    arrow(ax, (275, 280), (375, 280))
    rbox(ax, 380, 60, 860, 440, fc=PALE, ec=NAVY, lw=3, r=20)
    txt(ax, 810, 465, "Aplikasi Web", 17, color=NAVY)
    tabs = [("Prediksi", "input fitur\n→ hasil"), ("Batch", "unggah CSV\n→ unduh hasil"),
            ("Evaluasi", "RMSE, MAE, R²\nplot aktual vs prediksi"), ("Fitur", "grafik\nfeature importance")]
    for k, (t, b) in enumerate(tabs):
        x = 410 + k * 205
        node(ax, x, 110, 190, 300, t, b, [NAVY, ROYAL][k % 2], 15, 12, 64)
    return fig


def fl_research_gap():
    fig, ax = canvas(11, 6, bg=False)
    ax.add_patch(Circle((400, 330), 210, fc=ROYAL, alpha=0.55, zorder=3))
    ax.add_patch(Circle((700, 330), 210, fc=NAVY, alpha=0.55, zorder=3))
    txt(ax, 330, 330, "Metode X\nsudah banyak\ndipakai", 13.5)
    txt(ax, 770, 330, "Objek Y\nbelum banyak\nditeliti", 13.5)
    diamond(ax, 550, 330, 62, WHITE, z=5)
    txt(ax, 550, 330, "GAP", 15, color=NAVY)
    txt(ax, 550, 70, "Celah: metode X belum diterapkan pada objek Y (ganti sesuai topik)", 13, color=INK,
        weight="normal")
    return fig


def fl_feature_importance():
    fig, ax = plt.subplots(figsize=(11, 4.6))
    names = ["Fitur A", "Fitur B", "Fitur C", "Fitur D", "Fitur E", "Fitur F"]
    vals = [0.62, 0.21, 0.07, 0.05, 0.03, 0.02]
    ax.barh(names, vals, color=[ROYAL] + [LIGHT] * 5)
    ax.invert_yaxis()
    for i, v in enumerate(vals):
        ax.text(v, i, f"  {v:.2f}", va="center", color=NAVY, fontweight="bold", fontsize=12)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.set_xlabel("importance (contoh ilustratif)", color=INK)
    ax.tick_params(labelsize=12)
    fig.tight_layout()
    return fig


def fl_pred_vs_actual():
    fig, ax = plt.subplots(figsize=(7, 5))
    y = rng.normal(50, 12, 400)
    p = y + rng.normal(0, 3, 400)
    ax.scatter(y, p, s=12, color=ROYAL, alpha=0.5, edgecolors="none")
    ax.plot([10, 90], [10, 90], color=NAVY, ls="--", lw=1.8)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.set_xlabel("nilai aktual")
    ax.set_ylabel("nilai prediksi")
    ax.set_title("contoh ilustratif, data acak", fontsize=11, color=INK)
    fig.tight_layout()
    return fig


def fl_learning_curve():
    fig, ax = plt.subplots(figsize=(11, 4.6))
    n = np.linspace(100, 5000, 30)
    tr = 2 + 6 / np.sqrt(n / 100)
    va = 3.2 + 22 / np.sqrt(n / 100)
    ax.plot(n, tr, color=LIGHT, lw=2.8)
    ax.plot(n, va, color=NAVY, lw=2.8)
    ax.text(5050, tr[-1], "  galat latih", color=ROYAL, va="center", fontweight="bold")
    ax.text(5050, va[-1], "  galat validasi", color=NAVY, va="center", fontweight="bold")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.set_xlabel("jumlah data latih")
    ax.set_ylabel("galat")
    ax.set_xlim(0, 6200)
    ax.set_title("learning curve, kurva ilustratif", fontsize=11, color=INK)
    fig.tight_layout()
    return fig


FLOWS = {k[3:]: v for k, v in globals().items() if k.startswith("fl_")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["illus", "flows"])
    a = ap.parse_args()
    if a.only in (None, "illus"):
        print("illustrations:")
        for name, fn in ILLUS.items():
            fig, ax = canvas()
            fn(ax)
            save(fig, ROOT / "illus" / f"{name}.png")
    if a.only in (None, "flows"):
        print("flows:")
        for name, fn in FLOWS.items():
            save(fn(), ROOT / "flows" / f"{name}.png", transparent=True)


if __name__ == "__main__":
    main()
