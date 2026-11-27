"""cobalt_kit: build "cobalt" PowerPoint decks with python-pptx.

The look: white slides, navy-to-royal-blue gradient banners and bars, layered diamond shapes in the
corners, a diamond-framed illustration on the right, heavy uppercase titles in deep navy, and rounded
gradient cards with white text. It is made for Indonesian thesis defences (seminar proposal, seminar
hasil, sidang skripsi) but works for any academic talk that wants a clean, confident corporate look.

Typical use:

    from cobalt_kit import Deck
    d = Deck(institution="Universitas Contoh")
    d.cover("Judul Skripsi", "Seminar Proposal", meta=["Nama", "NIM"], image="assets/illus/water.png")
    d.cards("Metodologi", [{"title": "Data", "body": "..."}, ...])
    d.save("out.pptx")

Every layout method returns the python-pptx slide, so callers can add shapes of their own.
Geometry is in inches on a 13.333 x 7.5 slide.
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from lxml import etree
from PIL import Image, ImageDraw, ImageFilter
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

IN = 914400
ALIGN = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT, "justify": PP_ALIGN.JUSTIFY}


@dataclass
class Theme:
    navy: str = "#151487"      # titles, solid accents
    royal: str = "#3533CD"     # gradient end, highlights
    ink: str = "#000000"       # gradient start (deep end)
    text: str = "#1E1E1E"      # body text on white
    muted: str = "#5A5A72"     # captions, footer
    paper: str = "#FFFFFF"
    tint: str = "#ECECFB"      # light fills, table stripes
    font: str = "Inter"        # body font; Poppins or Montserrat also fit
    title_font: str = ""       # empty = same as font
    width_in: float = 13.333
    height_in: float = 7.5
    min_font: float = 12.0

    @property
    def tfont(self) -> str:
        return self.title_font or self.font


def _rgb(h: str) -> RGBColor:
    return RGBColor.from_string(h.lstrip("#"))


def _hex_to_tuple(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def estimate_height(text: str, width_in: float, size: float, line: float = 1.25, em: float = 0.55) -> float:
    """Rough height in inches of `text` wrapped into `width_in`; `em` is the average glyph width in em
    (about 0.55 for sans body text, 0.72 for bold capitals)."""
    cpl = max(1, int(width_in * 72 / (em * size)))
    lines = sum(max(1, math.ceil(len(p) / cpl)) for p in text.split("\n"))
    return lines * size * line * 1.2 / 72


def fit_size(text: str, width_in: float, height_in: float, size: float, line: float, min_size: float,
             em: float = 0.55) -> float:
    while size > min_size and estimate_height(text, width_in, size, line, em) > height_in:
        size -= 0.5
    return size


def diamond_crop(src: Path, out: Path, size: int = 900, border: int = 22, border_color: str = "#FFFFFF") -> Path:
    """Crop an image into a diamond with a white border, transparent outside. Cached by `out`."""
    if out.exists() and out.stat().st_mtime >= Path(src).stat().st_mtime:
        return out
    im = Image.open(src).convert("RGB")
    w, h = im.size
    s = min(w, h)
    im = im.crop(((w - s) // 2, (h - s) // 2, (w + s) // 2, (h + s) // 2)).resize((size, size), Image.LANCZOS)
    full = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    outer = [(size / 2, 0), (size, size / 2), (size / 2, size), (0, size / 2)]
    b = border * 1.414
    inner = [(size / 2, b), (size - b, size / 2), (size / 2, size - b), (b, size / 2)]
    ImageDraw.Draw(full).polygon(outer, fill=_hex_to_tuple(border_color) + (255,))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).polygon(inner, fill=255)
    full.paste(im, (0, 0), mask)
    out.parent.mkdir(parents=True, exist_ok=True)
    full.save(out)
    return out


class Deck:
    def __init__(self, theme: Theme | None = None, institution: str = "", deck_title: str = "",
                 cache_dir: str | Path | None = None, page_numbers: bool = True, warn=print):
        self.t = theme or Theme()
        self.institution = institution
        self.deck_title = deck_title
        self.page_numbers = page_numbers
        self.warn = warn
        self.cache = Path(cache_dir or Path.cwd() / ".cobalt_cache")
        self.cache.mkdir(parents=True, exist_ok=True)
        self.prs = Presentation()
        self.prs.slide_width = Emu(int(self.t.width_in * IN))
        self.prs.slide_height = Emu(int(self.t.height_in * IN))
        self.W, self.H = self.t.width_in, self.t.height_in

    # ------------------------------------------------------------------ primitives
    @staticmethod
    def _e(v: float) -> Emu:
        return Emu(int(v * IN))

    def text(self, s, x, y, w, h, t, size=18, bold=False, italic=False, color=None, align="left",
             anchor=MSO_ANCHOR.TOP, line=1.25, fit=False, font=None, caps=False, spacing=0, bullets=False):
        color = color or self.t.text
        if fit:
            em = 0.72 if (caps and bold) else (0.62 if bold else 0.55)
            new = fit_size(t, w, h, size, line, self.t.min_font, em)
            if estimate_height(t, w, new, line, em) > h:
                self.warn(f"[cobalt_kit] text may overflow its box ({w:.1f}x{h:.1f} in): {t[:50]!r}")
            size = new
        tb = s.shapes.add_textbox(self._e(x), self._e(y), self._e(w), self._e(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = anchor
        for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
            setattr(tf, m, 0)
        for i, para in enumerate(t.split("\n")):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = ALIGN[align] if isinstance(align, str) else align
            p.line_spacing = line
            if bullets and para.strip():
                pPr = p._p.get_or_add_pPr()
                pPr.set("marL", str(int(0.28 * IN)))
                pPr.set("indent", str(int(-0.28 * IN)))
                bu = etree.SubElement(pPr, qn("a:buChar"))
                bu.set("char", "◆")
                p.space_after = Pt(size * 0.45)
            r = p.add_run()
            r.text = para.upper() if caps else para
            f = r.font
            f.name, f.size, f.bold, f.italic = font or self.t.font, Pt(size), bold, italic
            f.color.rgb = _rgb(color)
            if spacing:
                r._r.get_or_add_rPr().set("spc", str(spacing))
        return tb

    def gradient(self, shp, c1=None, c2=None, angle=0.0):
        """Two-stop linear gradient; angle 0 runs left to right, 90 runs top to bottom."""
        f = shp.fill
        f.gradient()
        f.gradient_angle = angle
        st = f.gradient_stops
        st[0].color.rgb = _rgb(c1 or self.t.ink)
        st[0].position = 0
        st[1].color.rgb = _rgb(c2 or self.t.royal)
        st[1].position = 1.0

    @staticmethod
    def alpha(shp, value: float):
        """Make every colour of the shape fill `value` opaque (0..1)."""
        for clr in shp._element.spPr.iter(qn("a:srgbClr")):
            for a in clr.findall(qn("a:alpha")):
                clr.remove(a)
            etree.SubElement(clr, qn("a:alpha")).set("val", str(int(value * 100000)))

    def shape(self, s, kind, x, y, w, h, fill=None, grad=None, angle=0.0, line=None, lw=0, rot=0.0, adj=None):
        shp = s.shapes.add_shape(kind, self._e(x), self._e(y), self._e(w), self._e(h))
        shp.shadow.inherit = False
        if grad:
            self.gradient(shp, grad[0], grad[1], angle)
        elif fill:
            shp.fill.solid()
            shp.fill.fore_color.rgb = _rgb(fill)
        else:
            shp.fill.background()
        if line:
            shp.line.color.rgb = _rgb(line)
            shp.line.width = Pt(lw or 1)
        else:
            shp.line.fill.background()
        if rot:
            shp.rotation = rot
        if adj:
            for i, v in enumerate(adj):
                shp.adjustments[i] = v
        if shp.has_text_frame:
            shp.text_frame.text = ""
        return shp

    def label_in(self, shp, t, size=16, bold=True, color="#FFFFFF", align="center", caps=False, pad=0.12,
                 wrap=True):
        tf = shp.text_frame
        tf.word_wrap = wrap
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        for m in ("margin_left", "margin_right"):
            setattr(tf, m, self._e(pad))
        p = tf.paragraphs[0]
        p.alignment = ALIGN[align]
        r = p.add_run()
        r.text = t.upper() if caps else t
        r.font.name, r.font.size, r.font.bold = self.t.font, Pt(size), bold
        r.font.color.rgb = _rgb(color)

    def pic(self, s, path, x, y, w=None, h=None, center=True):
        """Place an image scaled to fit inside (w, h); returns the drawn (w, h)."""
        path = Path(path)
        if not path.exists():
            self.warn(f"[cobalt_kit] image not found, skipped: {path}")
            return 0, 0
        iw, ih = Image.open(path).size
        if w and h:
            sc = min(w / iw, h / ih)
            pw, ph = iw * sc, ih * sc
            if center:
                x, y = x + (w - pw) / 2, y + (h - ph) / 2
            w, h = pw, ph
        elif w:
            h = w * ih / iw
        else:
            w = h * iw / ih
        s.shapes.add_picture(str(path), self._e(x), self._e(y), self._e(w), self._e(h))
        return w, h

    def diamond_pic(self, s, path, cx, cy, size, halo=True):
        """Illustration cropped into a white-bordered diamond centred on (cx, cy), with a gradient halo."""
        if halo:
            hs = size * 1.13
            self.shape(s, MSO_SHAPE.DIAMOND, cx - hs / 2, cy - hs / 2, hs, hs,
                       grad=(self.t.ink, self.t.royal), angle=0)
        if path:
            key = hashlib.sha1(str(Path(path).resolve()).encode()).hexdigest()[:12]
            out = diamond_crop(Path(path), self.cache / f"diamond_{key}.png")
            self.pic(s, out, cx - size / 2, cy - size / 2, size, size)
        else:
            self.shape(s, MSO_SHAPE.DIAMOND, cx - size / 2, cy - size / 2, size, size, fill=self.t.tint,
                       line="#FFFFFF", lw=10)

    def equation_image(self, latex: str, size: float = 26, color: str | None = None) -> Path:
        """Render LaTeX (matplotlib mathtext) to a transparent PNG; lines split on \\n."""
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        color = color or self.t.navy
        key = hashlib.sha1(f"{latex}|{size}|{color}".encode()).hexdigest()[:16]
        out = self.cache / f"eq_{key}.png"
        if out.exists():
            return out
        rows = latex.split("\n")
        fig = plt.figure(figsize=(10, 0.8 * len(rows)))
        for i, row in enumerate(rows):
            fig.text(0.5, 1 - (i + 0.5) / len(rows), f"${row}$", ha="center", va="center", fontsize=size,
                     color=color, math_fontfamily="dejavusans")
        fig.savefig(out, dpi=300, transparent=True, bbox_inches="tight", pad_inches=0.08)
        plt.close(fig)
        return out

    # ------------------------------------------------------------------ decoration
    def _cap_icon(self, s, x, y, color="#FFFFFF"):
        """A small mortarboard drawn from native shapes."""
        self.shape(s, MSO_SHAPE.DIAMOND, x, y, 0.46, 0.2, fill=color)
        self.shape(s, MSO_SHAPE.FLOWCHART_DELAY, x + 0.1, y + 0.13, 0.26, 0.16, fill=color, rot=90)
        self.shape(s, MSO_SHAPE.RECTANGLE, x + 0.39, y + 0.1, 0.025, 0.2, fill=color)

    def _banner(self, s, width=5.1, y=0.4, h=0.66):
        self.shape(s, MSO_SHAPE.PENTAGON, -0.05, y, width, h, grad=(self.t.ink, self.t.royal), adj=[0.5])
        if self.institution:
            self._cap_icon(s, 0.55, y + h / 2 - 0.16)
            self.text(s, 1.15, y, width - 1.6, h, self.institution, 12, bold=True, color="#FFFFFF",
                      anchor=MSO_ANCHOR.MIDDLE, caps=True, fit=True)

    def _footer(self, s, n):
        self.shape(s, MSO_SHAPE.RECTANGLE, -0.1, self.H - 0.42, self.W + 0.2, 0.52,
                   grad=(self.t.ink, self.t.royal), angle=0)
        if self.deck_title:
            self.text(s, 0.6, self.H - 0.38, self.W - 3, 0.34, self.deck_title, 11, color="#FFFFFF",
                      anchor=MSO_ANCHOR.MIDDLE)
        if self.page_numbers:
            self.text(s, self.W - 1.6, self.H - 0.38, 1.0, 0.34, f"{n:02d}", 12, bold=True, color="#FFFFFF",
                      align="right", anchor=MSO_ANCHOR.MIDDLE)

    def _corner_diamonds(self, s, side="right"):
        """Layered diamonds and diagonal stripes in the top corner."""
        x = self.W - 2.3 if side == "right" else -1.2
        self.shape(s, MSO_SHAPE.DIAMOND, x, -1.4, 3.2, 3.2, grad=(self.t.royal, self.t.ink), angle=90)
        st = self.shape(s, MSO_SHAPE.RECTANGLE, x + 1.5, -1.0, 0.55, 3.6, grad=(self.t.ink, self.t.royal),
                        angle=90, rot=45)
        st2 = self.shape(s, MSO_SHAPE.RECTANGLE, x + 2.4, -0.4, 0.35, 3.2, fill=self.t.royal, rot=45)
        self.alpha(st2, 0.55)
        return st

    def _chevrons(self, s, x, y, n=4, size=0.32, color=None):
        for i in range(n):
            self.shape(s, MSO_SHAPE.CHEVRON, x + i * size * 0.95, y, size, size * 0.9, fill=color or self.t.navy)

    def _steps_bg(self, s):
        """Stepped pyramids bottom-left, as in many sempro templates."""
        base = self.H - 0.42
        for i, (w, h) in enumerate([(2.6, 0.55), (1.8, 1.0), (1.0, 1.4)]):
            self.shape(s, MSO_SHAPE.ISOSCELES_TRIANGLE, -0.6 + i * 0.7, base - h, w, h,
                       grad=(self.t.navy, self.t.royal), angle=90)

    def slide(self, title=None, notes=None, source_note=None, banner=True, corner=True, steps=False,
              title_box=None, title_size=40, title_align="left"):
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = _rgb(self.t.paper)
        n = len(self.prs.slides)
        if corner:
            self._corner_diamonds(s)
        if steps:
            self._steps_bg(s)
        if banner:
            self._banner(s)
        self._footer(s, n)
        if title:
            x, y, w, h = title_box or (0.75, 1.3, 7.6, 1.0)
            self.text(s, x, y, w, h, title, title_size, bold=True, color=self.t.navy, caps=True,
                      font=self.t.tfont, line=1.0, fit=True, align=title_align, anchor=MSO_ANCHOR.BOTTOM)
        if source_note:
            self.text(s, 0.75, self.H - 0.8, 8, 0.3, source_note, 11, italic=True, color=self.t.muted)
        if notes:
            s.notes_slide.notes_text_frame.text = notes
        return s

    # ------------------------------------------------------------------ layouts
    def cover(self, title, subtitle="", kicker="", meta: Sequence[str] = (), image=None, notes=None,
              source_note=None):
        s = self.slide(None, notes, source_note, corner=False)
        self.shape(s, MSO_SHAPE.DIAMOND, self.W - 4.1, -1.8, 4.6, 4.6, grad=(self.t.royal, self.t.ink), angle=90)
        self.shape(s, MSO_SHAPE.RECTANGLE, self.W - 1.2, 2.2, 0.5, 4.5, grad=(self.t.ink, self.t.royal), rot=-45)
        self.diamond_pic(s, image, self.W - 3.4, 3.7, 4.2)
        if kicker:
            self.text(s, 0.75, 1.45, 7.5, 0.6, kicker, 28, bold=True, color=self.t.royal, caps=True,
                      font=self.t.tfont, spacing=200)
        self.text(s, 0.75, 2.0, 7.2, 1.75, title, 30, bold=True, color=self.t.navy, caps=True,
                  font=self.t.tfont, line=1.05, fit=True)
        if subtitle:
            box = self.shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 0.75, 3.85, 3.6, 0.55,
                             grad=(self.t.royal, self.t.ink), angle=0, adj=[0.5])
            self.label_in(box, subtitle, 16, caps=True)
        self._chevrons(s, 4.6, 3.97, 4, 0.32)
        if meta:
            y = 4.75
            for i, m in enumerate(meta):
                self.text(s, 0.75, y, 7.5, 0.4, m, 17 if i == 0 else 15, bold=(i == 0),
                          color=self.t.text if i else self.t.navy)
                y += 0.42
        return s

    def agenda(self, title="Daftar Isi", items: Sequence[str] = (), image=None, notes=None, source_note=None):
        s = self.slide(None, notes, source_note, corner=False)
        self.diamond_pic(s, image, 2.7, 4.45, 3.3)
        self.text(s, 0.75, 1.25, 5, 0.9, title, 40, bold=True, color=self.t.navy, caps=True, font=self.t.tfont)
        n = len(items)
        cols = 2 if n > 5 else 1
        per = math.ceil(n / cols)
        x0, y0 = 5.3, 1.45
        cw = (self.W - x0 - 0.6) / cols
        rh = min(0.95, 4.9 / per)
        isz = min(fit_size(it, cw - 1.0, 0.62, 17, 1.25, self.t.min_font, 0.62) for it in items) if items else 17
        for i, it in enumerate(items):
            c, r = divmod(i, per)
            x, y = x0 + c * cw, y0 + r * rh
            num = self.shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, 0.62, 0.62,
                             grad=(self.t.royal, self.t.ink), angle=45, adj=[0.25])
            self.label_in(num, f"{i + 1:02d}", 15, pad=0, wrap=False)
            self.text(s, x + 0.8, y, cw - 1.0, 0.62, it, isz, bold=True, color=self.t.navy,
                      anchor=MSO_ANCHOR.MIDDLE)
        return s

    def text_image(self, title, paragraphs="", bullets: Sequence[str] = (), image=None, notes=None,
                   source_note=None):
        s = self.slide(title, notes, source_note, title_box=(0.75, 1.3, 7.6, 1.15))
        self.diamond_pic(s, image, self.W - 3.2, 3.6, 3.9)
        body = "\n".join(bullets) if bullets else paragraphs
        self.text(s, 0.75, 2.75, 7.5, 3.6, body, 18, fit=True, bullets=bool(bullets), line=1.3)
        self._chevrons(s, 6.3, 6.35, 4, 0.3)
        return s

    def cards(self, title, cards: Sequence[dict], cols=None, caption="", image=None, notes=None,
              source_note=None):
        """2 to 6 gradient cards with a heading and short body; optional diamond illustration on the right."""
        s = self.slide(title, notes, source_note, title_box=(0.75, 1.3, 11.8 if not image else 7.6, 1.0),
                       title_align="left")
        n = len(cards)
        cols = cols or (2 if n == 4 else min(n, 3))
        rows = math.ceil(n / cols)
        right = self.W - (4.6 if image else 0.75)
        if image:
            self.diamond_pic(s, image, self.W - 2.6, 3.0, 3.0)
        gx, gy, gap = 0.75, 2.55, 0.28
        cw = (right - gx - gap * (cols - 1)) / cols
        bottom = self.H - (1.05 if caption else 0.7)
        ch = (bottom - gy - gap * (rows - 1)) / rows
        for i, c in enumerate(cards):
            r, k = divmod(i, cols)
            x, y = gx + k * (cw + gap), gy + r * (ch + gap)
            self.shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, cw, ch, grad=(self.t.royal, self.t.ink),
                       angle=90, adj=[0.08])
            self.text(s, x + 0.25, y + 0.2, cw - 0.5, 0.45, c.get("title", ""), 18, bold=True, color="#FFFFFF",
                      caps=True, fit=True)
            self.text(s, x + 0.25, y + 0.72, cw - 0.5, ch - 0.9, c.get("body", ""), 15, color="#FFFFFF",
                      fit=True, line=1.3)
        if caption:
            self.text(s, 0.75, self.H - 0.95, self.W - 1.5, 0.35, caption, 12, italic=True, color=self.t.muted)
        return s

    def numbered(self, title, items: Sequence[str], image=None, notes=None, source_note=None):
        s = self.slide(title, notes, source_note, title_box=(0.75, 1.3, 7.6 if image else 11.8, 1.0))
        if image:
            self.diamond_pic(s, image, self.W - 2.7, 3.9, 3.4)
        right = self.W - (5.0 if image else 0.75)
        n = len(items)
        y0 = 2.6
        rh = min(1.0, (self.H - 0.8 - y0) / max(n, 1))
        for i, it in enumerate(items):
            y = y0 + i * rh
            num = self.shape(s, MSO_SHAPE.OVAL, 0.75, y + (rh - 0.6) / 2, 0.6, 0.6,
                             grad=(self.t.royal, self.t.ink), angle=45)
            self.label_in(num, str(i + 1), 18, pad=0, wrap=False)
            self.text(s, 1.6, y, right - 1.6, rh, it, 17, anchor=MSO_ANCHOR.MIDDLE, fit=True)
        return s

    def flow(self, title, steps: Sequence[dict], caption="", notes=None, source_note=None):
        """Editable process flow: numbered gradient boxes joined by arrows, wrapped in rows of up to 4."""
        s = self.slide(title, notes, source_note, corner=False, title_box=(0.75, 1.25, 11.8, 0.9))
        n = len(steps)
        per = n if n <= 4 else math.ceil(n / 2)
        rows = math.ceil(n / per)
        gx, gy = 0.75, 2.45
        aw = 0.45
        bw = (self.W - 1.5 - aw * (per - 1)) / per
        bottom = self.H - (1.0 if caption else 0.7)
        rg = 0.45
        bh = (bottom - gy - rg * (rows - 1)) / rows
        for i, st in enumerate(steps):
            r, k = divmod(i, per)
            if r % 2 == 1:                       # snake: second row runs right to left
                k = per - 1 - k
            x, y = gx + k * (bw + aw), gy + r * (bh + rg)
            card = self.shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, bw, bh, fill="#FFFFFF", line=self.t.royal,
                              lw=1.75, adj=[0.1])
            head = self.shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, bw, 0.62, grad=(self.t.royal, self.t.ink),
                              adj=[0.3])
            self.label_in(head, f"{i + 1}. {st.get('title', '')}", 15, caps=True)
            self.text(s, x + 0.18, y + 0.78, bw - 0.36, bh - 0.9, st.get("body", ""), 14, fit=True, line=1.25)
            del card
            last = i == n - 1
            if not last:
                if (i + 1) % per == 0:           # turn down to the next row
                    self.shape(s, MSO_SHAPE.DOWN_ARROW, x + bw / 2 - 0.2, y + bh + 0.04, 0.4, rg - 0.08,
                               fill=self.t.navy)
                elif r % 2 == 0:
                    self.shape(s, MSO_SHAPE.RIGHT_ARROW, x + bw + 0.06, y + bh / 2 - 0.18, aw - 0.12, 0.36,
                               fill=self.t.navy)
                else:
                    self.shape(s, MSO_SHAPE.LEFT_ARROW, x - aw + 0.06, y + bh / 2 - 0.18, aw - 0.12, 0.36,
                               fill=self.t.navy)
        if caption:
            self.text(s, 0.75, self.H - 0.95, self.W - 1.5, 0.35, caption, 12, italic=True, color=self.t.muted)
        return s

    def timeline(self, title, items: Sequence[dict], notes=None, source_note=None):
        """Horizontal timeline: items [{"when": "Bulan 1", "what": "..."}]."""
        s = self.slide(title, notes, source_note, corner=False, title_box=(0.75, 1.25, 11.8, 0.9))
        n = len(items)
        y = 4.0
        self.shape(s, MSO_SHAPE.RECTANGLE, 0.75, y - 0.04, self.W - 1.5, 0.08, grad=(self.t.ink, self.t.royal))
        step = (self.W - 1.5) / n
        for i, it in enumerate(items):
            cx = 0.75 + step * (i + 0.5)
            dot = self.shape(s, MSO_SHAPE.DIAMOND, cx - 0.28, y - 0.28, 0.56, 0.56,
                             grad=(self.t.royal, self.t.ink), line="#FFFFFF", lw=2.5)
            del dot
            up = i % 2 == 0
            box = self.shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, cx - step / 2 + 0.08, (2.35 if up else 4.55),
                             step - 0.16, 0.5, grad=(self.t.royal, self.t.ink), adj=[0.5])
            self.label_in(box, it.get("when", ""), 13, caps=True)
            self.text(s, cx - step / 2 + 0.1, (2.95 if up else 5.15), step - 0.2, 0.95, it.get("what", ""), 13,
                      align="center", fit=True)
        return s

    def equation(self, title, equations: Sequence[dict], paragraph="", notes=None, source_note=None):
        s = self.slide(title, notes, source_note, title_box=(0.75, 1.3, 9.5, 1.0))
        n = len(equations)
        y = 2.55
        avail = (self.H - 0.8 - y - (0.9 if paragraph else 0)) / max(n, 1)
        for e in equations:
            self.shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 0.75, y, self.W - 1.5, avail - 0.2, fill=self.t.tint,
                       adj=[0.08])
            self.shape(s, MSO_SHAPE.RECTANGLE, 0.75, y, 0.12, avail - 0.2, grad=(self.t.royal, self.t.ink), angle=90)
            img = self.equation_image(e["latex"], e.get("size", 26))
            cap_h = 0.4 if e.get("caption") else 0
            self.pic(s, img, 1.2, y + 0.12, self.W - 2.4, avail - 0.45 - cap_h)
            if e.get("caption"):
                self.text(s, 1.2, y + avail - 0.2 - cap_h - 0.08, self.W - 2.4, cap_h, e["caption"], 13,
                          italic=True, color=self.t.muted, align="center", fit=True)
            y += avail
        if paragraph:
            self.text(s, 0.75, y + 0.05, self.W - 1.5, 0.75, paragraph, 16, fit=True)
        return s

    def table(self, title, header: Sequence[str], rows: Sequence[Sequence[str]], widths=None, size=14,
              caption="", notes=None, source_note=None):
        s = self.slide(title, notes, source_note, title_box=(0.75, 1.3, 9.5, 1.0))
        nr, nc = len(rows) + 1, len(header)
        x, y, w = 0.75, 2.6, self.W - 1.5
        maxh = self.H - (1.15 if caption else 0.85) - y
        rh = min(0.55, maxh / nr)
        tbl = s.shapes.add_table(nr, nc, self._e(x), self._e(y), self._e(w), self._e(rh * nr)).table
        widths = widths or [1] * nc
        tot = sum(widths)
        for j, wj in enumerate(widths):
            tbl.columns[j].width = self._e(w * wj / tot)
        for i in range(nr):
            tbl.rows[i].height = self._e(rh)
            for j in range(nc):
                cell = tbl.cell(i, j)
                cell.fill.solid()
                cell.fill.fore_color.rgb = _rgb(self.t.navy if i == 0 else (self.t.tint if i % 2 == 0 else "#FFFFFF"))
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                tf = cell.text_frame
                tf.text = ""
                val = header[j] if i == 0 else str(rows[i - 1][j])
                p = tf.paragraphs[0]
                num = i > 0 and val.replace(".", "").replace(",", "").replace("%", "").replace("-", "").strip().isdigit()
                p.alignment = PP_ALIGN.CENTER if (i == 0 or num) else PP_ALIGN.LEFT
                r = p.add_run()
                r.text = val
                r.font.name, r.font.size, r.font.bold = self.t.font, Pt(size), i == 0
                r.font.color.rgb = _rgb("#FFFFFF" if i == 0 else self.t.text)
        if caption:
            self.text(s, 0.75, self.H - 1.0, self.W - 1.5, 0.35, caption, 12, italic=True, color=self.t.muted)
        return s

    def figure(self, title, image, caption="", paragraph="", notes=None, source_note=None):
        s = self.slide(title, notes, source_note, corner=False, title_box=(0.75, 1.25, 11.8, 0.9))
        top, bottom = 2.35, self.H - 0.7 - (0.4 if caption else 0) - (0.75 if paragraph else 0)
        self.pic(s, image, 0.75, top, self.W - 1.5, bottom - top)
        y = bottom + 0.05
        if caption:
            self.text(s, 0.75, y, self.W - 1.5, 0.35, caption, 13, italic=True, color=self.t.muted, align="center")
            y += 0.4
        if paragraph:
            self.text(s, 0.75, y, self.W - 1.5, 0.7, paragraph, 15, align="center", fit=True)
        return s

    def closing(self, title="Terima Kasih", lines: Sequence[str] = (), meta: Sequence[str] = (), image=None,
                notes=None, source_note=None):
        s = self.slide(None, notes, source_note, corner=True)
        self.diamond_pic(s, image, self.W - 3.3, 3.6, 3.9)
        self.text(s, 0.75, 1.5, 7.8, 1.3, title, 60, bold=True, color=self.t.navy, caps=True, font=self.t.tfont,
                  fit=True, anchor=MSO_ANCHOR.BOTTOM)
        y = 3.05
        for ln in lines:
            self.shape(s, MSO_SHAPE.DIAMOND, 0.8, y + 0.08, 0.26, 0.26, grad=(self.t.royal, self.t.ink))
            self.text(s, 1.25, y, 6.8, 0.45, ln, 19, anchor=MSO_ANCHOR.MIDDLE)
            y += 0.55
        if meta:
            bar = self.shape(s, MSO_SHAPE.PENTAGON, -0.05, 5.55, 7.6, 0.8, grad=(self.t.ink, self.t.royal), adj=[0.4])
            self.label_in(bar, "   ".join(meta), 17, align="left", caps=True, pad=0.75)
        return s

    def save(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.prs.save(path)
        return path


# ---------------------------------------------------------------------- charts (no colour beyond the theme)
def _mpl():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def _style(ax, theme: Theme):
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color(theme.muted)
    ax.tick_params(colors=theme.text, labelsize=12)
    ax.grid(axis="y", color="#DDDDEE", lw=0.8)
    ax.set_axisbelow(True)


def _shades(theme: Theme, n: int):
    import numpy as np
    a, b = np.array(_hex_to_tuple(theme.navy)) / 255, np.array(_hex_to_tuple(theme.royal)) / 255
    c = np.array([0.62, 0.62, 0.92])
    pts = [a, b, c]
    out = []
    for i in range(n):
        t = i / max(n - 1, 1) * 2
        k = min(int(t), 1)
        f = t - k
        out.append(tuple(pts[k] * (1 - f) + pts[k + 1] * f))
    return out


def chart_bars(out: Path, labels, values, theme: Theme, ylabel="", highlight=None, horizontal=False):
    plt = _mpl()
    fig, ax = plt.subplots(figsize=(11, 4.6))
    cols = [theme.royal if (highlight is None or i == highlight) else "#B9B8EC" for i in range(len(values))]
    if horizontal:
        ax.barh(labels, values, color=cols)
        ax.invert_yaxis()
        ax.grid(axis="x", color="#DDDDEE", lw=0.8)
        for i, v in enumerate(values):
            ax.text(v, i, f"  {v:g}", va="center", fontsize=12, color=theme.navy, fontweight="bold")
    else:
        ax.bar(labels, values, color=cols, width=0.6)
        for i, v in enumerate(values):
            ax.text(i, v, f"{v:g}", ha="center", va="bottom", fontsize=12, color=theme.navy, fontweight="bold")
    _style(ax, theme)
    if horizontal:
        ax.grid(axis="y", visible=False)
    ax.set_ylabel(ylabel, color=theme.text, fontsize=12)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=200, transparent=True)
    plt.close(fig)
    return out


def chart_lines(out: Path, series: dict, theme: Theme, xlabel="", ylabel="", x=None):
    plt = _mpl()
    fig, ax = plt.subplots(figsize=(11, 4.6))
    for (name, ys), c in zip(series.items(), _shades(theme, len(series))):
        xs = x or list(range(1, len(ys) + 1))
        ax.plot(xs, ys, color=c, lw=2.6, marker="o", ms=5)
        ax.text(xs[-1], ys[-1], f"  {name}", color=c, fontsize=12, va="center", fontweight="bold")
    _style(ax, theme)
    ax.set_xlabel(xlabel, color=theme.text, fontsize=12)
    ax.set_ylabel(ylabel, color=theme.text, fontsize=12)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=200, transparent=True)
    plt.close(fig)
    return out


def chart_scatter(out: Path, xs, ys, theme: Theme, xlabel="", ylabel="", identity=True):
    """Predicted-vs-actual style scatter with an optional y = x reference line."""
    plt = _mpl()
    fig, ax = plt.subplots(figsize=(7, 4.6))
    ax.scatter(xs, ys, s=14, color=theme.royal, alpha=0.55, edgecolors="none")
    if identity:
        lo, hi = min(min(xs), min(ys)), max(max(xs), max(ys))
        ax.plot([lo, hi], [lo, hi], color=theme.navy, lw=1.6, ls="--")
    _style(ax, theme)
    ax.set_xlabel(xlabel, color=theme.text, fontsize=12)
    ax.set_ylabel(ylabel, color=theme.text, fontsize=12)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=200, transparent=True)
    plt.close(fig)
    return out
