#!/usr/bin/env python3
"""Build a cobalt .pptx from a JSON spec.

    python scripts/build_deck.py examples/demo_spec.json -o demo.pptx

Spec shape (see references/layouts.md for every layout and its keys):

    {
      "institution": "Universitas Contoh",
      "deck_title": "footer text",
      "font": "Inter",
      "slides": [
        {"layout": "cover", "title": "...", "subtitle": "Seminar Proposal", "image": "assets/illus/water.png"},
        {"layout": "cards", "title": "...", "cards": [{"title": "...", "body": "..."}]}
      ]
    }

Image values may be: a path relative to the spec file, "asset:<name>" (a file in this skill's assets/ folder,
for example "asset:illus/water" or "asset:flows/rf_bagging"), or a chart object
{"chart": "bars" | "lines" | "scatter", ...}.
"""
from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from cobalt_kit import Deck, Theme, chart_bars, chart_lines, chart_scatter  # noqa: E402

LAYOUTS = ("cover", "agenda", "text_image", "cards", "numbered", "flow", "timeline", "equation", "table",
           "figure", "closing")
ASSETS = HERE.parent / "assets"


def resolve_image(value, base: Path, cache: Path, theme: Theme):
    if value is None:
        return None
    if isinstance(value, dict):
        key = hashlib.sha1(json.dumps(value, sort_keys=True).encode()).hexdigest()[:12]
        out = cache / f"chart_{key}.png"
        kind = value["chart"]
        if kind == "bars":
            return chart_bars(out, value["labels"], value["values"], theme, value.get("ylabel", ""),
                              value.get("highlight"), value.get("horizontal", False))
        if kind == "lines":
            return chart_lines(out, value["series"], theme, value.get("xlabel", ""), value.get("ylabel", ""),
                               value.get("x"))
        if kind == "scatter":
            return chart_scatter(out, value["x"], value["y"], theme, value.get("xlabel", ""),
                                 value.get("ylabel", ""), value.get("identity", True))
        raise ValueError(f"unknown chart kind: {kind}")
    if isinstance(value, str) and value.startswith("asset:"):
        name = value.split(":", 1)[1]
        p = ASSETS / name
        if not p.suffix:
            p = p.with_suffix(".png")
        if not p.exists():
            raise SystemExit(f"asset not found: {value} (run scripts/make_assets.py, or see assets/README.md)")
        return p
    p = Path(value)
    return p if p.is_absolute() else base / p


def build(spec_path: Path, out: Path) -> Path:
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    base = spec_path.parent
    theme = Theme(**spec.get("theme", {}))
    if "font" in spec:
        theme.font = spec["font"]
    cache = Path(spec.get("cache_dir", base / ".cobalt_cache"))
    deck = Deck(theme, spec.get("institution", ""), spec.get("deck_title", ""), cache,
                page_numbers=spec.get("page_numbers", True))
    for i, sl in enumerate(spec["slides"], 1):
        sl = dict(sl)
        layout = sl.pop("layout")
        if layout not in LAYOUTS:
            raise SystemExit(f"slide {i}: unknown layout {layout!r}; choose from {', '.join(LAYOUTS)}")
        if "image" in sl:
            sl["image"] = resolve_image(sl["image"], base, cache, theme)
        fn = getattr(deck, layout)
        allowed = set(inspect.signature(fn).parameters)
        extra = set(sl) - allowed
        if extra:
            raise SystemExit(f"slide {i} ({layout}): unexpected keys {sorted(extra)}")
        fn(**sl)
    deck.save(out)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", type=Path)
    ap.add_argument("-o", "--out", type=Path, default=Path("deck.pptx"))
    a = ap.parse_args()
    print(f"saved {build(a.spec, a.out)}")


if __name__ == "__main__":
    main()
