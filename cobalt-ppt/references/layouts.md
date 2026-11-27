# Layout reference

Every layout is a method on `cobalt_kit.Deck` and a `"layout"` value in a JSON spec. Keys below are the JSON keys.
Common keys on every slide: `title`, `notes` (speaker notes), `source_note` (small italic line above the footer).

Image values: a path relative to the spec, `"asset:illus/<name>"`, `"asset:flows/<name>"`, or a chart object.
Illustrations are cropped into a white-bordered diamond automatically; flows are placed as they are.

Spec-level keys: `institution` (banner text, top-left), `deck_title` (footer text), `font`, `page_numbers`,
`theme` (any `Theme` field, for example `{"navy": "#0B3D91", "royal": "#1E88E5"}` for another blue).

## cover
`kicker` (small spaced word above the title, for example "Skripsi"), `title` (auto-sized, up to about 15 words),
`subtitle` (pill, for example "Seminar Proposal"), `meta` (lines: name first, then NIM, prodi, pembimbing), `image`.

## agenda
`title` (default "Daftar Isi"), `items` (one column up to 5 items, two columns above), `image`.

## text_image
`bullets` (list, diamond bullets) or `paragraphs` (string, `\n` between paragraphs), `image`.

## numbered
`items` (up to about 6), optional `image`. Numbers sit in gradient circles.

## cards
`cards`: list of `{"title", "body"}`, 2 to 6. `cols` defaults to 2 for four cards, otherwise `min(n, 3)`.
`caption` adds one line below; `image` adds a diamond illustration on the right and narrows the grid.

## flow
`steps`: list of `{"title", "body"}`. Up to 4 steps sit in one row; more wrap into a second row that runs right
to left (snake), joined by a down arrow. `caption` adds one line below. All boxes and arrows are editable shapes.

## timeline
`items`: list of `{"when", "what"}`, 3 to 6 work best. Labels alternate above and below the line.

## equation
`equations`: list of `{"latex", "caption", "size"}`, at most 2. LaTeX uses matplotlib mathtext (no `align`;
put two formulas on one line with `\qquad`). `paragraph` adds a sentence below.

## table
`header`, `rows` (list of lists of strings), `widths` (relative), `size` (pt, default 14), `caption`.
Numeric cells are centred; rows alternate white and tint.

## figure
`image` (flow PNG, chart object or screenshot), `caption`, `paragraph`.

Chart objects:

```json
{"chart": "bars", "labels": ["A", "B"], "values": [4, 7], "ylabel": "unit", "highlight": 1, "horizontal": false}
{"chart": "lines", "series": {"latih": [1, 2, 3], "uji": [2, 2, 2]}, "xlabel": "epoch", "ylabel": "RMSE"}
{"chart": "scatter", "x": [1, 2, 3], "y": [1.1, 1.9, 3.2], "xlabel": "aktual", "ylabel": "prediksi"}
```

## closing
`title` (default "Terima Kasih"), `lines` (diamond bullets), `meta` (joined into the bottom banner), `image`.

## Python equivalents

```python
from cobalt_kit import Deck, Theme
from pptx.enum.shapes import MSO_SHAPE
d = Deck(Theme(font="Poppins"), institution="Universitas Contoh", deck_title="Seminar Proposal")
s = d.cards("Manfaat", [{"title": "Teoretis", "body": "..."}, {"title": "Praktis", "body": "..."}])
d.shape(s, MSO_SHAPE.DIAMOND, 11, 6, 0.5, 0.5, grad=("#000000", "#3533CD"))   # add your own shapes
d.save("out.pptx")
```

Geometry is in inches on a 13.333 x 7.5 slide. Content area: x from 0.75 to 12.6, y from 2.5 to 6.8.
