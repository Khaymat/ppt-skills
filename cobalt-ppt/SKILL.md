---
name: cobalt-ppt
description: Build PowerPoint decks in a bold "cobalt" style (white slides, navy-to-blue gradient banners and cards, layered diamond shapes, diamond-framed flat illustrations, heavy uppercase titles). Use when the user asks for slides for a thesis defence (seminar proposal, seminar hasil, sidang skripsi), a campus presentation, or a clean blue corporate-academic deck. Produces a .pptx from a JSON spec with python-pptx, ships 20 illustrations and 16 flow diagrams, and checks the result by rendering it.
---

# cobalt-ppt

Turns a slide outline into a `.pptx` with one visual language, inspired by popular Indonesian "sempro"
templates: a university banner top-left, a gradient bar along the bottom, diamonds in the corners, and a
diamond-framed illustration next to the text. Everything is drawn with native shapes, so it stays editable.

## When to use

- Seminar proposal, seminar hasil or sidang skripsi/tesis slides, especially in Indonesian.
- Any academic or campus talk that wants a confident blue look rather than a quiet one.

Do not use it for a calm, book-like talk (use `etching-ppt`) or for dense data dashboards.

## Workflow

1. **Outline from the source.** Read the user's proposal or paper first. A typical sempro runs:
   cover, daftar isi, latar belakang, rumusan masalah, tujuan, manfaat & batasan, landasan teori,
   penelitian terdahulu, metodologi (alur, data, model, evaluasi), jadwal, penutup. One idea per slide,
   at most 4 to 5 short lines. Put extra detail in `"notes"`.
2. **Pick a layout per slide** from the table below. Avoid more than two identical layouts in a row.
3. **Pick visuals.** Use `"asset:illus/<name>"` for the diamond frames and `"asset:flows/<name>"` for
   diagrams (catalogue: `assets/README.md`). Prefer the `flow` layout for the research pipeline, since it
   stays editable. Draw new diagrams by adding a function to `scripts/make_assets.py`.
4. **Write the spec** (see `examples/demo_spec.json`) and build:
   ```bash
   pip install -r requirements.txt
   python scripts/build_deck.py my_spec.json -o my_deck.pptx
   ```
5. **Look at every slide** before delivering:
   ```bash
   python scripts/render_check.py my_deck.pptx -o preview/
   ```
   Open `preview/contact_sheet.png`, then any slide that looks crowded. Fix overflow by cutting words.
   Watch the console for `text may overflow` warnings.
6. **Report honestly**: what was built, which values are placeholders (name, NIM), which flow diagrams
   contain illustrative numbers, and which font must be installed.

## Layouts

| Layout | Use for | Key fields |
|---|---|---|
| `cover` | first slide | `kicker`, `title`, `subtitle` (pill), `meta` (name, NIM, prodi), `image` |
| `agenda` | daftar isi | `items` (1 column up to 5, 2 columns above), `image` |
| `text_image` | latar belakang, one argument | `bullets` or `paragraphs`, `image` |
| `numbered` | rumusan masalah, tujuan | `items`, optional `image` |
| `cards` | manfaat/batasan, 2 to 6 parallel ideas | `cards` [{`title`, `body`}], `cols`, `caption`, optional `image` |
| `flow` | alur penelitian, editable | `steps` [{`title`, `body`}] (wraps into a snake after 4), `caption` |
| `timeline` | jadwal | `items` [{`when`, `what`}] |
| `equation` | landasan teori formulas | `equations` [{`latex`, `caption`}], `paragraph` |
| `table` | penelitian terdahulu, results | `header`, `rows`, `widths`, `caption` |
| `figure` | a flow PNG, chart or screenshot | `image`, `caption`, `paragraph` |
| `closing` | terima kasih | `title`, `lines`, `meta`, `image` |

Every slide also accepts `title`, `notes` and `source_note`. Full details: `references/layouts.md`.

Charts need no file: `image: {"chart": "bars"|"lines"|"scatter", ...}`, drawn in theme colours only.

## Style rules (full spec in `references/design.md`)

- Palette: navy `#151487`, royal `#3533CD`, ink `#000000` for the dark end of gradients, white paper,
  tint `#ECECFB`. Gradients always run ink to royal or royal to ink.
- One sans family (Inter by default; Poppins or Montserrat also fit). Titles are bold capitals in navy.
- Text on gradients is white; body text on white is near-black, at least 13 pt.
- Diamonds are the only decorative motif: corner diamonds, diamond photo frames, diamond bullets.
- Content must match the source. Never invent numbers; the bundled flows marked "contoh ilustratif"
  must be replaced or labelled as examples.

## Fonts

The deck stores the font name only. Install Inter (free, Google Fonts) on the presenting machine, set
`"font"` in the spec to an installed font, or export to PDF.

## Extending

`scripts/cobalt_kit.py` is a plain library. For a one-off slide, call `deck.slide(title)` and add shapes with
`deck.text`, `deck.shape`, `deck.gradient`, `deck.pic` and `deck.diamond_pic`. A generally useful layout
becomes a `Deck` method and an entry in `LAYOUTS` in `build_deck.py`.
