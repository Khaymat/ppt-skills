# Cobalt style: design specification

## 1. Character

Confident and tidy, like a well-made campus template: white space in the middle, strong blue geometry at the
edges, one illustration per slide in a diamond frame. Corporate-academic, never playful. No stock photos, no
emoji, no drop shadows on text, no colours outside the blue family.

## 2. Palette

| Role | Colour |
|---|---|
| Titles, solid accents, table header | navy `#151487` |
| Highlights, gradient light end | royal `#3533CD` |
| Gradient dark end | ink `#000000` |
| Body text on white | `#1E1E1E` |
| Captions | `#5A5A72` |
| Light fills, table stripes, equation boxes | tint `#ECECFB` |
| Paper | `#FFFFFF` |

Gradients are always two stops: ink to royal (banners, footer, horizontal) or royal to ink (cards, vertical).
To swap the brand colour, change `navy` and `royal` together in `theme`; keep the dark end near black.

## 3. Typography

- One sans family: Inter (default), Poppins or Montserrat.
- **Title**: bold capitals, navy, 32 to 44 pt, left-aligned, sitting just under the banner.
- **Kicker** (cover only): bold spaced capitals in royal.
- **Card heading**: bold capitals, white, 16 to 18 pt.
- **Body**: 15 to 18 pt, at most 4 to 5 short lines; never below 13 pt.
- **Footer**: deck title left, two-digit page number right, both white on the gradient bar.

## 4. Fixed chrome

- Banner: a pentagon arrow top-left with a mortarboard and the institution name in white capitals.
- Footer: a full-width gradient bar 0.42 in high.
- Corner: layered diamonds and diagonal stripes top-right (switched off on wide layouts: flow, figure, timeline).

## 5. Layout principles

- Left column for text (about 7.6 in), right side for one diamond illustration.
- Cards and flows use the full width when there is no illustration.
- One idea per slide. Split a slide rather than shrink text.
- Avoid repeating the same layout more than twice in a row.

## 6. Illustrations and diagrams

- Flat vector style, theme colours only, on a pale lavender gradient with soft white diamonds.
- Diagrams use white boxes with a coloured head band, navy arrows, Indonesian labels, and no more than about
  six nodes per row.
- Diagrams that show example numbers must say so on the image ("contoh ilustratif").

## 7. Tone of text

Formal Indonesian (or the user's language), short noun phrases for titles, full sentences for rumusan masalah and
tujuan. Every number, citation and claim comes from the user's source.

## 8. Accessibility and delivery

- White text only on gradients darker than royal; navy on white has a contrast above 12:1.
- Install the font on the presenting machine, or present from the exported PDF.
